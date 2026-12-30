"""Chhal AI local-only HTTP and SQLite service."""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
import model
import key_store
import video_ingest
import bundles
import uploads
import search_index
from validation import Problem, check, field, ident
from contextlib import closing
from http.cookies import SimpleCookie, CookieError
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from settings import ROOT, PUBLIC, DATA, PORT, MONTH, SESSION, MAX_REQUEST
from storage import migrate, purge_expired
import logging

LOG = logging.getLogger('chhal')
SAMPLES = bundles.ROOT


def handle(d):
    name = field(d,'name',40)
    check(re.fullmatch(r'[a-zA-Z0-9_.-]{3,40}',name),
          'Use 3–40 letters, numbers, dots, dashes or underscores.')
    return name


def email_value(d):
    email = field(d,'email',254).casefold()
    check(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email), 'Enter a valid email address.')
    return email


def digest(password, salt=None):
    salt = salt or secrets.token_hex(16)
    derived = hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=2**15,r=8,p=3,maxmem=64*1024*1024)
    return salt+':'+derived.hex()


def verify(user, password, status=401):
    stored = user['digest'] if user else '0'*32+':'
    actual = digest(password,stored.split(':')[0])
    check(user and hmac.compare_digest(stored,actual), 'Incorrect email or password.',status)


def decode_data(data, limit):
    check(isinstance(data,str) and data.startswith('data:') and ';base64,' in data,'Invalid file.')
    try:
        raw = base64.b64decode(data.split(';base64,',1)[1], validate=True)
    except ValueError:
        raise Problem('Invalid file encoding.') from None
    check(0 < len(raw) <= limit*1024*1024, f'Use a non-empty file up to {limit} MiB.')
    return raw


def picture(d):
    data = field(d,'picture',2900000,False)
    if data:
        raw = decode_data(data,2)
        formats = {'data:image/png':b'\x89PNG\r\n\x1a\n','data:image/jpeg':b'\xff\xd8\xff','data:image/webp':b'RIFF'}
        kind = data.split(';base64,',1)[0]
        check(kind in formats and raw.startswith(formats[kind]) and
              (kind!='data:image/webp' or raw[8:12]==b'WEBP'),'Choose a PNG, JPEG or WebP picture.')
    return data


def now():
    return int(time.time())


def connect():
    db = sqlite3.connect(DATA/'chhal.sqlite3',timeout=30)
    db.row_factory = sqlite3.Row
    db.execute('pragma foreign_keys=on')
    db.execute('pragma secure_delete=on')
    return db


def purge(db):
    purge_expired(db, now(), MONTH)


def sources(db, pid):
    return [dict(id=r['id'],name=r['name'],text=r['body'],provenance=r['provenance'],
                 chunks=json.loads(r['chunks']))
            for r in db.execute('select * from sources where profile=? order by id',(pid,))]


def refresh(db, pid):
    db.execute('update profiles set ready=?,updated=?,revision=revision+1 where id=?',
               (int(search_index.ready(db,pid)),now(),pid))


def upload_folder(pid):
    folder = DATA/'uploads'/str(pid)
    if folder.parent.resolve() != folder.parent or folder.resolve() != folder:
        raise OSError('Invalid upload directory')
    return folder


def save_original(db,pid,sid,filename,raw):
    # Keep user input out of directory names. The random ID distinguishes retries.
    folder = upload_folder(pid)
    folder.mkdir(parents=True,exist_ok=True)
    label = re.sub(r'[^a-zA-Z0-9_-]', '_', Path(filename).stem)[:48]
    leaf = f'{sid}-{secrets.token_hex(16)}-{label}{Path(filename).suffix.lower()}'
    db.execute('insert into originals(source,filename,leaf) values(?,?,?)',(sid,filename,leaf))
    if isinstance(raw,Path):
        # Both directories live on the data volume. Prefer a hard link so
        # rolling back the transaction never loses the staged file.
        try:
            os.link(raw,folder/leaf)
        except OSError:
            raw.rename(folder/leaf)
        return
    with (folder/leaf).open('xb') as out:
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())


def cleanup_originals():
    """Run after commit or rollback. Serialize against uploads and retry on restart."""
    root = DATA/'uploads'
    if not root.is_dir():
        return
    try:
        if root.resolve()!=root:
            return
        with closing(connect()) as db, db:
            db.execute('begin immediate')
            live = set(map(tuple,db.execute(
                'select profile,leaf from originals join sources on sources.id=originals.source')))
            for directory in root.iterdir():
                if not re.fullmatch(r'[1-9][0-9]{0,18}',directory.name):
                    continue
                pid = int(directory.name)
                if not directory.is_dir() or directory.resolve()!=directory:
                    continue
                for path in directory.iterdir():
                    if (re.fullmatch(r'[0-9]+-[a-f0-9]{32}-[A-Za-z0-9_-]{0,48}\.(txt|md|docx|pdf|mp4|mov|webm|mkv|wav|mp3|m4a)',path.name)
                            and (pid,path.name) not in live):
                        try:
                            path.unlink(missing_ok=True)
                        except OSError:
                            LOG.warning('Original file cleanup deferred.')
    except (OSError,sqlite3.Error):
        LOG.warning('Upload cleanup deferred.')


def insert(db,pid,name,provenance,body,chunks,prepared=None,encoded=None):
    sid=db.execute('insert into sources(profile,name,provenance,permission,body,chunks,added) values(?,?,?,1,?,?,?)',
               (pid,name,provenance,body,encoded or json.dumps(chunks,ensure_ascii=False),now())).lastrowid
    search_index.add(db,pid,sid,chunks,prepared)
    return sid


def init():
    import knowledge
    if DATA == PUBLIC.resolve() or PUBLIC.resolve() in DATA.parents:
        raise RuntimeError('CHHAL_DATA must be outside public/.')
    DATA.mkdir(parents=True,exist_ok=True)
    with closing(connect()) as db, db:
        migrate(db)
        search_index.install(db)
        uploads.recover(db)
        purge(db)
        uploads.clean(db,DATA,now())
        for row in db.execute('select id,ready from profiles where owner is not null'):
            if row['ready'] != search_index.ready(db,row['id']):
                refresh(db,row['id'])
        # Retire bundled fixtures only. ON DELETE SET NULL keeps private transcripts readable.
        if all((SAMPLES/key/'profile.json').is_file() for key in ('jobs','gandhi','rick','kishimoto')):
            db.execute("delete from profiles where owner is null and name in ('curie','lincoln','twain')")
        for p in bundles.profiles(SAMPLES):
            row = db.execute('select * from profiles where name=?',(p['name'],)).fetchone()
            fields = (p['display'],p['description'],p['style'],p['picture'],json.dumps(p.get('questions',[])))
            material = []
            for source in p['sources']:
                credit = source.get('license') or source['kind']+' · Original summary'
                material.append((source['title'],source['url']+' · '+credit,source['text']))
            if row:
                if row['owner'] is not None:
                    raise RuntimeError('A user profile conflicts with a sample name.')
                pid = row['id']
                existing = [(s['name'],s['provenance'],s['text']) for s in sources(db,pid)]
                if fields == tuple(row[k] for k in ('display','description','style','picture','questions')) and existing == material:
                    continue
                db.execute('update profiles set display=?,description=?,style=?,picture=?,questions=? where id=?',
                           (*fields,pid))
                db.execute('delete from sources where profile=?',(pid,))
            else:
                pid = db.execute("""insert into profiles
                    (name,display,description,style,picture,questions,visibility,share,created,updated)
                    values(?,?,?,?,?,?,'public',1,?,?)""",(p['name'],*fields,now(),now())).lastrowid
            for title,provenance,body in material:
                insert(db,pid,title,provenance,body,knowledge.chunks(body))
            refresh(db,pid)
    cleanup_originals()


def extract(d,**options):
    import knowledge
    name = field(d,'name',255)
    url = field(d,'url',2048,False)
    provenance = field(d,'provenance',2048,not url)
    check(d.get('permission') is True, 'Confirm permission to use this material.')
    check(sum(bool(d.get(k)) for k in ['data','url','text'])==1, 'Choose one knowledge source.')
    original = None
    try:
        if url:
            code = video_ingest.youtube_id(url)
            provenance = url if not provenance or provenance==url else url+' · '+provenance
            if code:
                text,method = video_ingest.ingest(code=code,**options)
                provenance += ' · '+method
            else:
                text = knowledge.extract_url(url)
        elif d.get('data'):
            filename = field(d,'fileName',255,False) or name
            raw = decode_data(d['data'],10)
            suffix=Path(filename).suffix.lower()
            if suffix in video_ingest.FORMATS:
                text,method=video_ingest.ingest(raw=raw,suffix=suffix)
                provenance += ' · '+method
            else:
                text = knowledge.extract_file(filename,raw)
            original = (filename,raw)
        else:
            text = field(d,'text',1000000)
        check(0 < len(text) <= 1000000,'Use a source containing 1 to 1,000,000 extracted characters.')
        chunks = knowledge.chunks(text)
        check(chunks, 'No usable passages found.')
    except ValueError as exc:
        raise Problem(str(exc)[:300]) from None
    except OSError:
        raise Problem('Could not read this source.') from None
    return (name,provenance,text,chunks),original


def process_source(db,row,cancelled,progress):
    """Prepare from durable input, publish only if the job still owns its slot."""
    import knowledge
    pid=row['profile']
    meta=json.loads(row['metadata'])
    path=fingerprint=None
    if row['fileName']:
        suffix=Path(row['fileName']).suffix.lower()
        path=uploads.stage(DATA,row['job'],suffix)
        fingerprint=uploads.verify_file(path,row,cancelled)
        duplicate=db.execute('select id from sources where profile=? and fingerprint=?',(pid,fingerprint)).fetchone()
        check(not duplicate or duplicate[0]==meta.get('replace'),'This file is already in the profile.',409)
        name,credit=meta['name'],meta['provenance']
        try:
            if suffix in video_ingest.FORMATS:
                text,method=video_ingest.ingest(path=path,progress=progress,cancelled=cancelled)
                credit+=' · '+method
            else:
                text=knowledge.extract_path(path,cancelled=cancelled)
            chunks=knowledge.chunks(text)
            check(chunks,'No usable passages found.')
        except ValueError as exc:
            raise Problem(str(exc)[:300]) from None
    else:
        (name,credit,text,chunks),_=extract(meta,progress=progress,cancelled=cancelled)
    check(not cancelled(),'Upload stopped.')
    prepared=search_index.prepare(chunks)
    encoded=json.dumps(chunks,ensure_ascii=False)
    with db:
        db.execute('begin immediate')
        check(not cancelled(),'Upload stopped.')
        check(db.execute('select 1 from profiles where id=? and owner=? and deleted is null',
                         (pid,row['owner'])).fetchone(),'Profile unavailable.',403)
        if meta.get('replace'):
            check(db.execute('delete from sources where id=? and profile=?',
                             (meta['replace'],pid)).rowcount,'Source unavailable.',404)
        if not fingerprint:
            check(not db.execute('select 1 from sources where profile=? and body=?',(pid,text)).fetchone(),
                  'This knowledge already exists in the profile.',409)
        sid=insert(db,pid,name,credit,text,chunks,prepared,encoded)
        if path:
            db.execute('update sources set fingerprint=? where id=?',(fingerprint,sid))
            save_original(db,pid,sid,row['fileName'],path)
        refresh(db,pid)
        db.execute(f"update ingestion set status='indexed',{uploads.CLEAR} where job=?",(row['job'],))


def clean_transfers():
    with closing(connect()) as db, db:
        db.execute('begin immediate')
        uploads.clean(db,DATA,now())
    cleanup_originals()


class Request:
    def __init__(self, db, token):
        self.db = db
        self.sql = db.execute
        self.cookie = None
        self.token = hashlib.sha256(token.encode()).digest()

    def one(self, statement, *args):
        return self.sql(statement,args).fetchone()

    def authenticate(self):
        row = self.one('select email from sessions where token=? and expires>?',self.token,now())
        self.email = row['email'] if row else None

    def revoke_session(self):
        self.sql('delete from sessions where token=?',(self.token,))
        self.cookie = ''
        self.email = None

    def sign_in(self, action, d):
        email = email_value(d)
        password = field(d,'password',256)
        user = self.one('select * from users where email=?',email)
        if action=='signup':
            check(len(password)>=8,'Choose a password with at least 8 characters.')
            check(not user,'Email already registered.',409)
            self.sql('insert into users(email,digest) values(?,?)',(email,digest(password)))
        else:
            verify(user,password)
            if action=='recover':
                check(user['deleted'],'This account is active. Sign in instead.')
                self.sql('update users set deleted=null where email=?',(email,))
            elif user['deleted']:
                raise Problem('Restore this account to sign in.',403,deleted=True)
        self.revoke_session()
        self.email = email
        self.cookie = secrets.token_hex(32)
        self.sql('insert into sessions values(?,?,?)',
                 (hashlib.sha256(self.cookie.encode()).digest(),email,now()+SESSION))

    def profile(self,pid,owner=False,deleted=False):
        p = self.one('select * from profiles where id=?',pid)
        check(p and (not p['deleted'] or deleted),'Profile unavailable.',403)
        if owner:
            check(p['owner']==self.email,'Profile unavailable.',403)
        return p

    def allowed(self,p):
        return p['owner']==self.email or p['visibility']=='public' or bool(self.one(
            'select 1 from permissions where profile=? and email=? and approved=1',p['id'],self.email))

    def chat_page(self,cid,before=None):
        row=self.one('select messages from chats where participant=? and id=?',self.email,cid)
        check(row,'Chat unavailable.',403)
        messages=json.loads(row['messages'])
        end=len(messages) if before is None else before
        check(0<=end<=len(messages),'Chat changed. Reopen the conversation.',409)
        start=max(0,end-40)
        return dict(messages=messages[start:end],earlier=start)

    def state(self,active=None):
        out = dict(email=self.email,profiles=[],chats=[])
        if not self.email:
            return out
        out['groqReady']=bool(self.one('select 1 from groq_keys where email=?',self.email))
        mine = {r['profile']:r['approved'] for r in self.sql(
            'select profile,approved from permissions where email=?',(self.email,))}
        pending = {r['profile']:uploads.status(r) for r in self.sql(
            f'select {uploads.COLUMNS} from ingestion i join profiles p on p.id=i.profile where p.owner=?',
            (self.email,))}
        managed = {}
        for r in self.sql('select profile,email,approved from permissions join profiles on profiles.id=profile where owner=?',(self.email,)):
            managed.setdefault(r['profile'],[]).append(r)
        shared = {}
        for r in self.sql('''select s.profile,s.id,s.name,s.provenance from sources s
                join profiles p on s.profile=p.id where p.deleted is null and
                (p.owner=? or (p.share=1 and (p.visibility='public' or exists
                (select 1 from permissions a where a.profile=p.id and a.email=? and a.approved=1))))
                order by s.id''',(self.email,self.email)):
            shared.setdefault(r['profile'],[]).append(dict(id=r['id'],name=r['name'],provenance=r['provenance']))
        for p in self.sql('select * from profiles order by id'):
            pid = p['id']
            owner = p['owner']==self.email
            access = not p['deleted'] and (owner or p['visibility']=='public' or bool(mine.get(pid)))
            if not owner and (p['deleted'] or (p['visibility']=='hidden' and not access)):
                continue
            permissions = managed.get(pid,())
            visible = access and (owner or p['share'])
            out['profiles'].append(dict(
                id=pid,name=p['name'],display=p['display'],description=p['description'],sample=p['owner'] is None,
                picture=p['picture'],style=p['style'] if owner else '',created=p['created'],updated=p['updated'],
                visibility=p['visibility'],deleted=p['deleted'],owner=owner,ready=bool(p['ready']),
                cloudAllowed=access and self.cloud_allowed(p),
                cloudPolicy=p['cloud_policy'] if owner else None,
                access=access,shareSources=bool(p['share']),questions=json.loads(p['questions']),
                ingestion=pending.get(pid) if owner else None,
                pending=mine.get(pid)==0,
                grants=[r['email'] for r in permissions if r['approved']],
                requests=[r['email'] for r in permissions if not r['approved']],
                sources=shared.get(pid,[]) if visible else []))
        if active is None:
            # Compatibility for local scripts that inspect the complete history.
            out['chats'] = [dict(id=c['id'],profile=c['profile'],name=c['name'],messages=json.loads(c['messages']))
                            for c in self.sql('select * from chats where participant=? order by id',(self.email,))]
        else:
            for c in self.sql('''select id,profile,name,substr(json_extract(messages,'$[0].content'),1,160) as title
                                  from chats where participant=? order by id''',(self.email,)):
                page=self.chat_page(active) if c['id']==active else dict(messages=[])
                out['chats'].append(dict(c,**page))
        return out

    def cloud_allowed(self,p):
        return (p['owner'] is None or p['cloud_policy']=='all' or
                (p['cloud_policy']=='owner' and p['owner']==self.email))

    def save(self,d):
        pid = ident(d) if d.get('id') else None
        previous = self.profile(pid,owner=True) if pid else None
        policy = d.get('cloudPolicy', previous['cloud_policy'] if previous else 'owner')
        check(policy in ('owner','local','all'),'Invalid model access setting.')
        name = handle(d)
        existing = self.one('select id from profiles where name=?',name)
        check(not existing or existing['id']==pid,'Profile name unavailable.',409)
        visibility = d.get('visibility','hidden')
        check(visibility in ('public','visible','hidden'),'Invalid visibility.')
        values = (name,field(d,'display',80),field(d,'description',2000,False),field(d,'style',2000,False),
                  picture(d),visibility,int(d.get('shareSources') is True),policy,now())
        if pid:
            self.sql("""update profiles set name=?,display=?,description=?,style=?,picture=?,visibility=?,
                share=?,cloud_policy=?,updated=?,revision=revision+1 where id=?""",values+(pid,))
            if visibility!='visible':
                self.sql('delete from permissions where profile=? and approved=0',(pid,))
        else:
            self.sql("""insert into profiles(name,display,description,style,picture,visibility,share,cloud_policy,updated,
                owner,created) values(?,?,?,?,?,?,?,?,?,?,?)""",values+(self.email,now()))

    def slow(self,p,fn,*args):
        """Release SQLite during model calls and downloads, then confirm the same authorization."""
        email = self.email
        self.db.commit()
        try:
            result = fn(*args)
        except RuntimeError as exc:
            raise Problem(str(exc)[:300],503) from None
        self.sql('begin immediate')
        self.authenticate()
        check(self.email==email,'Sign in again.',401)
        fresh = self.profile(p['id'])
        check(fresh['revision']==p['revision'] and self.allowed(fresh),
              'Profile or permissions changed. Refresh and try again.',409)
        return result

    def account_key(self):
        row=self.one('select ciphertext from groq_keys where email=?',self.email)
        check(row,'Add your own Groq key in Account settings first.')
        try:
            return key_store.unlock(self.email,row['ciphertext'])
        except RuntimeError as exc:
            raise Problem(str(exc),503) from None

    def manage_key(self,action,d):
        email=self.email
        if action=='removeGroqKey':
            self.sql('delete from groq_keys where email=?',(email,))
            return
        saving=action=='saveGroqKey'
        key=field(d,'apiKey',512) if saving else self.account_key()
        before=self.one('select ciphertext from groq_keys where email=?',email)
        self.db.commit()
        try:
            model.validate_key(key)
            if saving:
                encrypted=key_store.protect(email,key)
        except RuntimeError as exc:
            raise Problem(str(exc),400) from None
        self.sql('begin immediate')
        self.authenticate()
        check(self.email==email,'Sign in again.',401)
        check(before==self.one('select ciphertext from groq_keys where email=?',email),
              'Key changed. Refresh and retry.',409)
        if saving:
            self.sql('insert or replace into groq_keys values(?,?)',(email,encrypted))

    def send(self,d):
        import engine
        from intents import social
        cid = ident(d)
        question = field(d,'content',4000)
        c = self.one('select * from chats where participant=? and id=?',self.email,cid)
        check(c,'Chat unavailable.',403)
        p = self.profile(c['profile'])
        check(self.allowed(p),'Access denied.',403)
        check(p['ready'],'Insufficient knowledge for chat.')
        history = json.loads(c['messages'])
        provider=d.get('provider','local')
        request_id=d.get('requestId')
        if request_id is not None:
            check(isinstance(request_id,str) and re.fullmatch(r'[0-9a-f]{32}',request_id),
                  'Invalid message identifier.')
            for index,turn in enumerate(history):
                if turn.get('requestId')==request_id:
                    check(turn.get('content')==question and index+1<len(history)
                          and history[index+1].get('provider','local')==provider,
                          'Message changed. Refresh and try again.',409)
                    return
        check(isinstance(provider,str) and (provider=='local' or provider in model.GROQ_MODELS),'Unknown provider.')
        if history:
            check(provider==history[-1].get('provider','local'),'Start a new chat to change providers.')
        key=None
        if provider in model.GROQ_MODELS:
            check(self.cloud_allowed(p),'Groq is disabled for you on this profile. Start a new local chat.',403)
            check(d.get('cloudConsent') is True,'Confirm sharing this chat and relevant profile excerpts with Groq.')
            key=self.account_key()
        started=time.perf_counter()
        material=[] if social(question,p['display']) else search_index.Profile(self.db,p['id'])
        with model.provider(provider,api_key=key) as stats:
            answer = self.slow(p,engine.reply,p['display'],p['style'],material,history,question,p['owner'] is None)
        msg = dict(role='assistant',content=answer['content'],citations=answer.get('citations',[]),
                   provider=provider,calls=stats['calls'],seconds=round(time.perf_counter()-started,3))
        if answer.get('mode'):
            msg['mode'] = answer['mode']
        sent=dict(role='user',content=question,citations=[])
        if request_id:
            sent['requestId']=request_id
        history.extend([sent,msg])
        changed = self.sql("""update chats set messages=?,revision=revision+1
            where id=? and participant=? and revision=?""",(json.dumps(history),cid,self.email,c['revision']))
        check(changed.rowcount,'Chat changed. Refresh and try again.',409)

    def run(self,action,d):
        self.sql('begin immediate')
        purge(self.db)
        self.authenticate()
        # The first page load has no prior in-memory identity. Only bootstrap
        # reads may use null when a valid browser cookie already exists.
        if 'expectedEmail' in d and not (action=='state' and d['expectedEmail'] is None):
            check(d['expectedEmail']==self.email,'Account changed. Refresh to continue.',401)
        active=d.get('activeChat')
        if active is not None:
            check(type(active) is int and 0<=active<2**63)
        if action=='state':
            return self.state(active)
        if action in ('signup','login','recover'):
            self.sign_in(action,d)
        elif action=='logout':
            self.revoke_session()
        else:
            check(self.email,'Sign in again.',401)
            if action in ('saveGroqKey','testGroqKey','removeGroqKey'):
                self.manage_key(action,d)
            elif action=='deleteAccount':
                verify(self.one('select * from users where email=?',self.email),field(d,'password',256),403)
                check(not self.one('select 1 from profiles where owner=? and deleted is null',self.email),
                      'Delete all active profiles first.')
                self.sql('delete from groq_keys where email=?',(self.email,))
                self.sql('delete from sessions where email=?',(self.email,))
                self.sql('update users set deleted=? where email=?',(now(),self.email))
                self.revoke_session()
            elif action=='available':
                return dict(available=not self.one('select 1 from profiles where name=?',handle(d)))
            elif action=='save':
                self.save(d)
            elif action in uploads.ACTIONS:
                pid=ident(d)
                self.profile(pid,owner=True)
                try:
                    return uploads.handle(self.db,action,pid,d,DATA,now())
                except OSError:
                    raise Problem('Cannot store this upload. Check disk space and permissions.',507) from None
            elif action=='addSource':
                self.index_source(d)
            elif action=='chatPage':
                return self.chat_page(ident(d),ident(d,'before'))
            elif action=='send':
                self.send(d)
            elif action=='deleteChat':
                cursor = self.sql('delete from chats where id=? and participant=?',(ident(d),self.email))
                check(cursor.rowcount,'Chat unavailable.',403)
            else:
                result = self.profile_action(action,d)
                if result is not None:
                    return result
        return self.state(active)

    def index_source(self,d):
        """Persist status across a lost client connection without storing failed input."""
        pid=ident(d)
        self.profile(pid,owner=True)
        check(not self.one("select 1 from ingestion where profile=? and status in ('uploading','queued','processing')",pid),
              'A source is already processing for this profile. Check Knowledge for progress.',409)
        job=secrets.token_hex(16)
        self.sql("insert or replace into ingestion(profile,job,started,status) values(?,?,?,'processing')",(pid,job,now()))
        # slow() commits the marker before extraction. Mark the result in the
        # same transaction as the source so a crash cannot claim false success.
        try:
            self.profile_action('addSource',d)
            updated=self.sql("update ingestion set status='indexed' where profile=? and job=? and status='processing'",
                             (pid,job))
            check(updated.rowcount,'Indexing was interrupted. Please try again.',409)
        except Exception:
            self.db.rollback()
            with self.db:
                self.sql("update ingestion set status='failed' where profile=? and job=? and status='processing'",
                         (pid,job))
            raise

    def profile_action(self,action,d):
        pid = ident(d)
        p = self.profile(pid,owner=action not in ('request','newChat','readSource'),deleted=action=='restore')
        if action=='ingestionStatus':
            return dict(ingestion=uploads.current(self.db,pid))
        if action=='request':
            check(p['visibility']=='visible' and not self.allowed(p),'Profile unavailable.',403)
            self.sql('insert or ignore into permissions values(?,?,0)',(pid,self.email))
        elif action in ('grant','deny'):
            email = email_value(d)
            check(email!=self.email,'Already the owner.')
            if action=='grant':
                check(self.one('select 1 from users where email=? and deleted is null',email),
                      'Enter the email of a registered user.')
                self.sql('insert or replace into permissions values(?,?,1)',(pid,email))
            else:
                self.sql('delete from permissions where profile=? and email=?',(pid,email))
            self.sql('update profiles set revision=revision+1,updated=? where id=?',(now(),pid))
        elif action in ('deleteProfile','restore'):
            check(action!='restore' or p['deleted'],'Profile is already active.')
            if action=='deleteProfile':
                self.sql("delete from ingestion where profile=? and metadata is not null",(pid,))
            self.sql('update profiles set deleted=?,updated=?,revision=revision+1 where id=?',
                     (None if action=='restore' else now(),now(),pid))
        elif action=='newChat':
            check(self.allowed(p),'Access denied.',403)
            check(p['ready'],'Insufficient knowledge for chat.')
            self.sql('insert into chats(participant,profile,name) values(?,?,?)',(self.email,pid,p['display']))
        elif action=='readSource':
            check(self.allowed(p) and (p['owner']==self.email or p['share']),'Access denied.',403)
            if 'limit' in d or 'offset' in d:
                offset,limit=d.get('offset',0),d.get('limit',32768)
                check(type(offset) is int and 0<=offset<=2**31 and type(limit) is int and 1<=limit<=32768,
                      'Invalid source page.')
                row=self.one('select substr(body,?,?) as text,length(body) as total from sources where id=? and profile=?',
                             offset+1,limit,ident(d,'source'),pid)
                check(row,'Source unavailable.',404)
                return dict(row)
            row = self.one('select body from sources where id=? and profile=?',ident(d,'source'),pid)
            check(row,'Source unavailable.',404)
            return dict(text=row['body'])
        elif action in ('addSource','removeSource'):
            if action=='addSource':
                fingerprint = None
                if d.get('data'):
                    fingerprint = hashlib.sha256(decode_data(d['data'],10)).digest()
                    if not d.get('replace'):
                        check(not self.one('select 1 from sources where profile=? and fingerprint=?',pid,fingerprint),
                              'This file is already in the profile.',409)
                material,original = self.slow(p,extract,d)
            if action=='removeSource':
                check(not self.one('select 1 from ingestion where profile=? and metadata is not null',pid),
                      'Finish or cancel the current upload first.',409)
                self.sql("delete from ingestion where profile=? and status!='processing'",(pid,))
            if action=='removeSource' or d.get('replace'):
                sid = ident(d,'source' if action=='removeSource' else 'replace')
                cursor = self.sql('delete from sources where id=? and profile=?',(sid,pid))
                check(cursor.rowcount,'Source unavailable.',404)
            if action=='addSource':
                # A first original may substantiate earlier pasted notes with the same text.
                if fingerprint:
                    duplicate = self.one('select 1 from sources where profile=? and fingerprint=?',pid,fingerprint)
                else:
                    duplicate = self.one('select 1 from sources where profile=? and body=?',pid,material[2])
                check(not duplicate,'This knowledge already exists in the profile.',409)
                new_id = insert(self.db,pid,*material)
                if fingerprint:
                    self.sql('update sources set fingerprint=? where id=?',(fingerprint,new_id))
                if original:
                    try:
                        save_original(self.db,pid,new_id,*original)
                    except OSError:
                        raise Problem('Could not save the original file. Check storage and permissions.',507) from None
            refresh(self.db,pid)
        elif action=='suggest':
            import engine
            check(p['ready'],'Add more knowledge first.')
            return dict(style=self.slow(p,engine.suggest,search_index.Profile(self.db,pid)))
        else:
            raise Problem('Unknown action.',404)


class Handler(SimpleHTTPRequestHandler):
    """Loopback-only API. Never dispatch static requests above public/."""
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      '.js':'text/javascript','.svg':'image/svg+xml','.css':'text/css'}

    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(PUBLIC),**kwargs)

    def log_message(self,*args):
        # No HTTP paths, query strings, headers or chat contents in logs.
        pass

    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',
                         "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                         "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        super().end_headers()

    def host_ok(self):
        port = self.server.server_port
        return self.headers.get('Host') in (f'localhost:{port}',f'127.0.0.1:{port}')

    def translate_path(self,path):
        target=Path(super().translate_path(path))
        if (target.parent==PUBLIC/'portraits' and
                target.name in {'jobs.png','rick.jpg','kishimoto.jpg','gandhi.jpg'} and
                not target.exists()):
            target=target.with_suffix('.svg')
        return str(target)

    def send_head(self):
        try:
            path = Path(self.translate_path(self.path)).resolve()
            if self.host_ok() and (path==PUBLIC.resolve() or
                                  (PUBLIC.resolve() in path.parents and path.is_file())):
                return super().send_head()
        except (ValueError,OSError):
            pass
        self.send_error(404)

    def payload(self):
        check(self.host_ok(),'Invalid host.',403)
        origin = 'http://'+self.headers['Host']
        check(self.headers.get('Origin',origin)==origin,'Invalid origin.',403)
        check(self.headers.get('Sec-Fetch-Site','same-origin') in ('same-origin','none'),'Invalid site.',403)
        size = int(self.headers.get('Content-Length','0'))
        if self.path=='/api/uploadChunk':
            check(self.headers.get_content_type()=='application/octet-stream','Send a binary chunk.',415)
            check(0<size<=uploads.CHUNK,'Invalid chunk size.',413)
            block=self.rfile.read(size)
            check(len(block)==size,'Incomplete transfer.')
            return dict(id=int(self.headers.get('X-Profile','0')),job=self.headers.get('X-Job',''),
                        offset=int(self.headers.get('X-Offset','-1')),block=block)
        check(self.headers.get_content_type()=='application/json','Use JSON.',415)
        check(0 < size <= MAX_REQUEST,'Request too large or empty.',413)
        data = json.loads(self.rfile.read(size).decode('utf-8'))
        check(isinstance(data,dict),'Expected an object.')
        # Reject lone surrogates before passing user-controlled strings to SQLite.
        json.dumps(data,ensure_ascii=False,allow_nan=False).encode('utf-8')
        return data

    def do_POST(self):
        if self.path!='/api/uploadChunk':
            return self.respond()
        with uploads.INCOMING:
            self.respond()

    def respond(self):
        cookie = None
        key = 'chhal_'+str(self.server.server_port)
        try:
            self.connection.settimeout(30)
            check(self.path.startswith('/api/'),'Unknown action.',404)
            try:
                d = self.payload()
                item = SimpleCookie(self.headers.get('Cookie','')).get(key)
            except (ValueError,RecursionError,CookieError):
                raise Problem('Invalid request encoding.') from None
            with closing(connect()) as db, db:
                req = Request(db,item.value if item else '')
                result = req.run(self.path[5:],d)
                code,cookie = 200,req.cookie
            if self.path in ('/api/finishUpload','/api/startUpload','/api/ingestionStatus') and (
                    result.get('ingestion') or {}).get('status')=='queued':
                self.server.worker.wake.set()
        except Problem as exc:
            code,result = exc.code,exc.payload
        except Exception as exc:
            LOG.error('API failure (%s)',type(exc).__name__)
            code,result = 500,dict(error='Unexpected local server error.')
        finally:
            if self.path in ('/api/addSource','/api/removeSource'):
                cleanup_originals()
            if self.path in ('/api/cancelUpload','/api/deleteProfile'):
                try:
                    clean_transfers()
                except (sqlite3.Error,OSError):
                    LOG.warning('Upload cleanup deferred.')
        body = json.dumps(result).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        if cookie is not None:
            age = SESSION if cookie else 0
            self.send_header('Set-Cookie',f'{key}={cookie}; HttpOnly; Path=/api/; SameSite=Strict; Max-Age={age}')
        try:
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            pass


class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = False

    def __init__(self,*args,**kwargs):
        self.worker=uploads.Worker(connect,process_source,clean_transfers)
        super().__init__(*args,**kwargs)
        self.worker.thread.start()

    def server_close(self):
        self.worker.close()
        super().server_close()

    def service_actions(self):
        # Catch retention expiry even when no one uses the UI.
        if time.monotonic() >= getattr(self,'next_cleanup',0):
            self.next_cleanup = time.monotonic()+300
            try:
                with closing(connect()) as db, db:
                    db.execute('pragma busy_timeout=200')
                    purge(db)
                    uploads.clean(db,DATA,now())
                self.worker.wake.set()
                cleanup_originals()
            except (OSError,sqlite3.Error):
                LOG.warning('Retention maintenance deferred. Retrying in 30 seconds.')
                self.next_cleanup = time.monotonic()+30


if __name__=='__main__':
    with LocalServer(('127.0.0.1',PORT),Handler) as server:
        init()
        server.worker.wake.set()
        print(f'Chhal AI at http://127.0.0.1:{server.server_port}',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('Chhal AI stopped.')
