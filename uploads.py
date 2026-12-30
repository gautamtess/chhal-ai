"""Durable, owner-scoped transfers. Only the server generates staging paths."""
from contextlib import closing
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import threading

from validation import Problem, check, field, ident

LOG = logging.getLogger('chhal')
CHUNK = 4 * 1024 * 1024
TTL = 7 * 86400
SPARE = 128 * 1024 * 1024
ACTIVE = ('uploading','queued','processing')
ACTIONS = {'startUpload','resumeUpload','uploadChunk','finishUpload','cancelUpload'}
COLUMNS = 'i.profile,i.job,i.started,i.status,i.offset,i.size,i.fileName,i.lastModified,i.error,i.done,i.total,i.touched,i.metadata is not null as active'
CLEAR = "metadata=null,hashes='[]',fileName='',lastModified=0,size=0,offset=0,done=0,total=0"
INCOMING = threading.BoundedSemaphore(4)


def status(row):
    if not row:
        return None
    if not row['active']:
        result=dict(status=row['status'],started=row['started'])
        if row['touched']:
            result['job']=row['job']
        if row['error']:
            result['error']=row['error']
        return result
    return {k:row[k] for k in row.keys() if k not in ('profile','active','touched')}


def current(db,pid):
    return status(db.execute(f'select {COLUMNS} from ingestion i where profile=?',(pid,)).fetchone())


def stage(data,job,suffix):
    folder=data/'staging'
    if not re.fullmatch('[a-f0-9]{32}',job) or not re.fullmatch(r'\.[a-z0-9]{2,5}',suffix):
        raise OSError('Invalid stage name')
    path=folder/(job+suffix)
    if folder.resolve()!=folder or path.resolve()!=path:
        raise OSError('Invalid staging path')
    folder.mkdir(exist_ok=True)
    return path


def free_space(data,required):
    check(shutil.disk_usage(data).free >= required+SPARE,
          'Not enough free disk space. Free some space before continuing.',507)


def start(db,pid,d,data,now):
    import knowledge
    current_job=current(db,pid)
    check(not current_job or current_job['status'] not in ACTIVE,'This profile already has a pending source.',409)
    check(d.get('permission') is True,'Confirm permission to use this material.')
    check('data' not in d and sum(bool(d.get(k)) for k in ('fileName','text','url'))==1,
          'Choose one knowledge source.')
    meta=dict(name=field(d,'name',255),provenance=field(d,'provenance',2048,not d.get('url')),permission=True)
    if d.get('replace'):
        sid=ident(d,'replace')
        check(db.execute('select 1 from sources where profile=? and id=?',(pid,sid)).fetchone(),
              'Source unavailable.',404)
        meta['replace']=sid
    job=secrets.token_hex(16)
    size=modified=0
    filename=field(d,'fileName',255,False)
    if filename:
        suffix=Path(filename).suffix.lower()
        limit=knowledge.FILE_LIMITS.get(suffix)
        check(limit,'Unsupported file format.')
        size=ident(d,'size')
        check(size<=limit,f'Use a file up to {limit//(1024*1024)} MiB.',413)
        modified=d.get('lastModified',0)
        check(type(modified) is int and abs(modified)<2**53,'Invalid file timestamp.')
        reserved=db.execute("select coalesce(sum(size-offset),0) from ingestion where status='uploading'").fetchone()[0]
        free_space(data,size+reserved)
        stage(data,job,suffix).touch(exist_ok=False)
    elif d.get('text'):
        meta['text']=field(d,'text',1000000)
    else:
        meta['url']=field(d,'url',2048)
    db.execute("""insert or replace into ingestion(profile,job,started,status,touched,size,fileName,lastModified,metadata)
                  values(?,?,?,?,?,?,?,?,?)""",
               (pid,job,now,'uploading' if filename else 'queued',now,size,filename,modified,json.dumps(meta,ensure_ascii=False)))


def handle(db,action,pid,d,data,now):
    if action=='startUpload':
        start(db,pid,d,data,now)
        return dict(ingestion=current(db,pid))
    job=field(d,'job',32)
    row=db.execute('select * from ingestion where profile=? and job=? and metadata is not null',(pid,job)).fetchone()
    check(row,'Upload no longer active. Refresh Knowledge.',409)
    if action=='cancelUpload':
        db.execute('delete from ingestion where job=?',(job,))
        return dict(ingestion=None)
    check(row['status']=='uploading','Transfer already closed. Refresh Knowledge.',409)
    offset=row['offset']
    hashes=json.loads(row['hashes'])
    if action=='resumeUpload':
        return dict(ingestion=current(db,pid),hashes=hashes)
    if action=='finishUpload':
        check(offset==row['size'],'Complete the transfer before indexing.',409)
        db.execute("update ingestion set status='queued',touched=? where job=?",(now,job))
    else:
        block=d['block']
        check(offset==d['offset'],'Upload offset changed. Resume from Knowledge.',409)
        check(len(block)==min(row['size']-offset,CHUNK),'Incomplete or oversized chunk.')
        free_space(data,len(block))
        path=stage(data,job,Path(row['fileName']).suffix.lower())
        with path.open('r+b') as dest:
            check(dest.seek(0,2)>=offset,'Partial file missing. Cancel and start again.',409)
            dest.seek(offset)
            dest.write(block)
            dest.truncate()
            dest.flush()
            os.fsync(dest.fileno())
        hashes.append(hashlib.sha256(block).hexdigest())
        db.execute('update ingestion set offset=?,hashes=?,touched=? where job=?',
                   (offset+len(block),json.dumps(hashes),now,job))
    return dict(ingestion=current(db,pid))


def verify_file(path,row,cancelled):
    whole=hashlib.sha256()
    check(path.stat().st_size==row['size'],'Upload size changed. Please upload again.')
    with path.open('rb') as stream:
        for expected in json.loads(row['hashes']):
            check(not cancelled(),'Upload stopped.')
            block=stream.read(CHUNK)
            check(block and hashlib.sha256(block).hexdigest()==expected,'Upload damaged. Please upload again.')
            whole.update(block)
        check(stream.tell()==row['size'],'Incomplete upload. Please upload again.')
    return whole.digest()


def recover(db):
    # Legacy synchronous requests cannot be replayed. Background jobs can.
    db.execute("""update ingestion set status=case when metadata is null then 'interrupted' else 'queued' end,
                  done=0,total=0 where status='processing'""")


def clean(db,data,now):
    db.execute(f"""update ingestion set status='interrupted',{CLEAR}
                   where status='uploading' and touched<=?""",(now-TTL,))
    folder=data/'staging'
    if not folder.is_dir() or folder.resolve()!=folder:
        return
    live={r[0] for r in db.execute('select job from ingestion where metadata is not null')}
    for path in folder.iterdir():
        if path.stem not in live and re.fullmatch(r'[a-f0-9]{32}\.[a-z0-9]{2,5}',path.name):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                LOG.warning('Staging cleanup deferred.')


class Worker:
    """One local consumer. The SQLite queue, not the thread, owns the jobs."""
    def __init__(self,connect,process,cleanup):
        self.connect=connect
        self.process=process
        self.cleanup=cleanup
        self.stop=threading.Event()
        self.wake=threading.Event()
        self.thread=threading.Thread(target=self.run,name='knowledge-worker',daemon=True)

    def close(self):
        self.stop.set()
        self.wake.set()
        if self.thread.is_alive():
            self.thread.join(timeout=3)

    def run(self):
        while not self.stop.is_set():
            self.wake.wait()
            self.wake.clear()
            while not self.stop.is_set():
                try:
                    with closing(self.connect()) as db, db:
                        db.execute('begin immediate')
                        row=db.execute("""select i.*,p.owner from ingestion i join profiles p on p.id=i.profile
                             where i.status='queued' and p.deleted is null order by i.touched,i.rowid limit 1""").fetchone()
                        if not row:
                            break
                        db.execute("update ingestion set status='processing' where job=?",(row['job'],))
                    self.execute(row)
                    if not self.stop.is_set():
                        self.cleanup()
                except (OSError,sqlite3.Error):
                    LOG.warning('Background queue temporarily unavailable.')
                    self.stop.wait(2)
                    self.wake.set()
                    break

    def execute(self,row):
        job=row['job']
        while not self.stop.is_set():
            try:
                with closing(self.connect()) as db:
                    if db.execute("select 1 from ingestion where job=? and status='processing'",(job,)).fetchone():
                        self.process_claim(db,row)
                return
            except (OSError,sqlite3.Error):
                LOG.warning('Retrying background job after storage error.')
                self.stop.wait(2)

    def process_claim(self,db,row):
        job=row['job']
        def cancelled():
            return self.stop.is_set() or not db.execute(
                "select 1 from ingestion where job=? and status='processing'",(job,)).fetchone()
        def progress(done,total):
            with db:
                db.execute("update ingestion set done=?,total=? where job=? and status='processing'",
                           (int(done),int(total),job))
        try:
            self.process(db,row,cancelled,progress)
            return
        except Problem as exc:
            message=str(exc)[:300]
        except OSError:
            message='Could not read or store the upload. Check available disk space and retry.'
        except Exception as exc:
            LOG.error('Background upload failed (%s)',type(exc).__name__)
            message='Processing failed. Check the file and try again.'
        finally:
            db.rollback()
        if not self.stop.is_set():
            with db:
                db.execute(f"""update ingestion set status='failed',error=?,{CLEAR}
                         where job=? and status='processing'""",(message,job))
