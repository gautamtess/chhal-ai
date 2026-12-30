"""Disposable HTTP tests of the real resumable protocol and background worker."""
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from contextlib import closing

import server
import uploads
from test_server import Client, PROFILE, SOURCE, NOTES


def push(client,pid,job,offset,block,expected=200):
    with closing(HTTPConnection('127.0.0.1',client.port,timeout=45)) as conn:
        conn.request('POST','/api/uploadChunk',block,{'Cookie':client.cookie,
            'Content-Type':'application/octet-stream','X-Profile':str(pid),
            'X-Job':job,'X-Offset':str(offset)})
        resp=conn.getresponse()
        result=json.loads(resp.read())
        assert resp.status==expected,(resp.status,result)
        return result.get('ingestion')


def wait_for(client,pid,status,timeout=30):
    deadline=time.monotonic()+timeout
    while True:
        info=client('ingestionStatus',id=pid)['ingestion']
        if info and info['status']==status:
            return info
        if time.monotonic()>deadline or (info and info['status'] in ('indexed','failed')):
            raise AssertionError((status,info))
        time.sleep(.08)


class Transfers(unittest.TestCase):
    def setUp(self):
        temp=self.enterContext(tempfile.TemporaryDirectory())
        self.root=Path(temp).resolve()
        self.enterContext(patch.multiple(server,DATA=self.root,SAMPLES=self.root/'none'))
        server.init()
        self.http=self.enterContext(server.LocalServer(('127.0.0.1',0),server.Handler))
        threading.Thread(target=self.http.serve_forever,args=(.05,),daemon=True).start()
        self.addCleanup(self.http.shutdown)
        self.c=Client(self.http.server_port,'owner')
        self.c('signup',**self.c.credentials)
        self.pid=self.c('save',**PROFILE)['profiles'][0]['id']
        self.params=dict(id=self.pid,name='Material',provenance='Synthetic',permission=True)

    def start(self,size,file='notes.txt',status=200,**params):
        return self.c('startUpload',status,**dict(self.params,fileName=file,size=size,lastModified=42,**params)).get('ingestion')

    def test_pause_resume_restart_and_exact_bytes(self):
        # The first chunk ends in a partial Unicode sequence.
        block=b' '*(uploads.CHUNK-1)+b'\xc3'
        tail=b'\xa9 '+NOTES.encode()
        job=self.start(len(block)+len(tail))['job']
        ref=dict(id=self.pid,job=job)
        push(self.c,self.pid,job,0,tail,400)
        self.c('finishUpload',409,**ref)
        self.assertEqual(push(self.c,self.pid,job,0,block)['offset'],len(block))
        push(self.c,self.pid,job,0,block,409)
        server.init()
        state=self.c('resumeUpload',**ref)
        self.assertEqual(state['hashes'],[hashlib.sha256(block).hexdigest()])
        self.assertEqual(state['ingestion']['offset'],len(block))
        push(self.c,self.pid,job,len(block),tail)
        self.c('finishUpload',**ref)
        wait_for(self.c,self.pid,'indexed')
        original=next(server.upload_folder(self.pid).iterdir())
        self.assertEqual(original.read_bytes(),block+tail)
        p=self.c('state')['profiles'][0]
        self.assertTrue(p['ready'])
        source=p['sources'][0]['id']
        whole=self.c('readSource',id=self.pid,source=source)['text']
        for offset in (0,1,len(whole)):
            page=self.c('readSource',id=self.pid,source=source,offset=offset,limit=13)
            self.assertEqual((page['text'],page['total']),(whole[offset:offset+13],len(whole)))
        self.c('readSource',400,id=self.pid,source=source,offset=-1,limit=32768)
        self.c('readSource',400,id=self.pid,source=source,limit=32769)
        self.assertIn(NOTES,self.c('readSource',id=self.pid,source=p['sources'][0]['id'])['text'])

    def test_private_limits_cancel_and_expiry(self):
        other=Client(self.http.server_port,'visitor')
        other('signup',**other.credentials)
        for ext,limit in [('md',25),('pdf',100),('docx',50),('mp3',500),('mp4',2048)]:
            self.start(limit*1024**2+1,'test.'+ext,413)
        self.start(1,'unknown.exe',400)
        job=self.start(1)['job']
        ref=dict(id=self.pid,job=job)
        self.start(1,status=409)
        for action in ('resumeUpload','cancelUpload','ingestionStatus','finishUpload'):
            other(action,403,**ref)
        push(other,self.pid,job,0,b'a',403)
        self.c('cancelUpload',**ref)
        push(self.c,self.pid,job,0,b'a',409)
        self.assertFalse(list((self.root/'staging').iterdir()))
        self.start(10)
        with patch.object(server,'now',return_value=server.now()+uploads.TTL+1):
            server.init()
        self.assertFalse(list((self.root/'staging').iterdir()))

    def test_failed_replacement_and_duplicate_preserve_original(self):
        self.c('startUpload',id=self.pid,**SOURCE)
        wait_for(self.c,self.pid,'indexed')
        sid=self.c('state')['profiles'][0]['sources'][0]['id']
        self.c('startUpload',id=self.pid,**SOURCE)
        self.assertIn('already',wait_for(self.c,self.pid,'failed')['error'])
        job=self.start(7,replace=sid)['job']
        push(self.c,self.pid,job,0,b'broken!')
        next((self.root/'staging').iterdir()).write_bytes(b'mutated')
        self.c('finishUpload',id=self.pid,job=job)
        self.assertIn('damaged',wait_for(self.c,self.pid,'failed')['error'])
        self.assertEqual(self.c('readSource',id=self.pid,source=sid)['text'],NOTES)

    def test_queue_and_cancellation_during_extraction(self):
        self.c('addSource',id=self.pid,**SOURCE)
        cid=self.c('newChat',id=self.pid)['chats'][0]['id']
        pid2=self.c('save',name='second',display='Second')['profiles'][-1]['id']
        arrived,release=threading.Event(),threading.Event()
        def slow(**kwargs):
            kwargs['progress'](30,60)
            arrived.set()
            release.wait(15)
            return NOTES+' New facts.','Simulated slow extraction'
        with patch.object(server.video_ingest,'ingest',side_effect=slow):
            job=self.start(1,'test.wav')['job']
            push(self.c,self.pid,job,0,b'x')
            self.c('finishUpload',id=self.pid,job=job)
            try:
                self.assertTrue(arrived.wait(10))
                progress=self.c('ingestionStatus',id=self.pid)['ingestion']
                self.assertEqual((progress['done'],progress['total']),(30,60))
                self.c('startUpload',id=pid2,**SOURCE)
                self.assertEqual(self.c('ingestionStatus',id=pid2)['ingestion']['status'],'queued')
                chat=self.c('send',id=cid,content='What is your personal email password?')['chats'][0]
                self.assertEqual(chat['messages'][-1]['mode'],'unknown')
                self.c('cancelUpload',id=self.pid,job=job)
            finally:
                release.set()
            wait_for(self.c,pid2,'indexed')
        self.assertEqual(len(self.c('state')['profiles'][0]['sources']),1)
        self.assertFalse(list((self.root/'staging').iterdir()))

    def test_recover_queued_job_after_restart(self):
        job=self.start(len(NOTES.encode()))['job']
        push(self.c,self.pid,job,0,NOTES.encode())
        with closing(server.connect()) as db, db:
            db.execute("update ingestion set status='processing' where job=?",(job,))
        server.init()
        self.assertEqual(self.c('ingestionStatus',id=self.pid)['ingestion']['status'],'queued')
        wait_for(self.c,self.pid,'indexed')
        self.assertEqual(len(self.c('state')['profiles'][0]['sources']),1)
