"""Exercise the real HTTP service on an ephemeral port and temporary database.

Inference is isolated with a spy only in these deterministic authorization tests.
The response-quality suite evaluates live inference separately.
"""
import base64
import json
import sys
import tempfile
import threading
import unittest
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import Mock, patch

import server

NOTES = ('I was raised on a farm in the western mountains. My job was to teach children to '
         'grow apples, improve soil quality and raise chickens. Every autumn we walked through '
         'the orchard, collecting our finest harvest in large baskets.')
PROFILE = dict(name='farmer',display='Field Notes',style='Informal')
SOURCE = dict(name='Farm notes',provenance='My own writing',permission=True,text=NOTES)
PASSWORD = 'test-password'


class Client:
    def __init__(self, port, name):
        self.port = port
        self.cookie = ''
        self.credentials = dict(email=name+'@example.org',password=PASSWORD)

    def __call__(self, action, status=200, headers=None, **kwargs):
        with closing(HTTPConnection('127.0.0.1',self.port,timeout=getattr(self,'timeout',30))) as conn:
            conn.request('POST','/api/'+action,json.dumps(kwargs),
                         {'Content-Type':'application/json','Cookie':self.cookie,**(headers or {})})
            resp = conn.getresponse()
            data = json.loads(resp.read())
            assert resp.status==status, (action,resp.status,data)
            if resp.getheader('Set-Cookie'):
                self.cookie = resp.getheader('Set-Cookie').split(';')[0]
            return data


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = server.LocalServer(('127.0.0.1',0),server.Handler)
        cls.port = cls.http.server_port
        cls.http.next_cleanup = float('inf')
        threading.Thread(target=cls.http.serve_forever,daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.multiple(server,DATA=Path(tmp.name),SAMPLES=Path(tmp.name)/'empty'))
        self.spy = Mock()
        self.spy.reply.return_value = dict(content='test marker',citations=['Farm notes'])
        self.enterContext(patch.dict(sys.modules,engine=self.spy))
        server.init()
        self.a,self.b = Client(self.port,'author'),Client(self.port,'reader')
        self.a('signup',**self.a.credentials)

    def create(self, visibility='hidden'):
        pid = self.a('save',**PROFILE,visibility=visibility)['profiles'][0]['id']
        self.a('addSource',id=pid,**SOURCE)
        return pid

    def test_social_turn_does_not_load_material(self):
        pid = self.create()
        cid = self.a('newChat',id=pid)['chats'][0]['id']
        self.spy.reply.return_value = dict(content='Hello!',mode='social',citations=[])
        with patch.object(server,'sources',side_effect=AssertionError('Unnecessary source load')):
            state = self.a('send',id=cid,content='Hi How are you?')
            self.a('send',id=cid,content='What?')
        self.assertEqual(self.spy.reply.call_args.args[2],[])
        self.assertEqual(state['chats'][0]['messages'][-1]['mode'],'social')
        seen=[]
        def inspect(*args):
            seen.extend(s['text'] for s in args[2])
            return dict(content='Grounded')
        self.spy.reply.side_effect=inspect
        self.a('send',id=cid,content='Hello, where were you raised?')
        self.assertEqual(seen,[NOTES])

    def test_authentication(self):
        self.b('save',401,**PROFILE)
        self.a('signup',409,**self.a.credentials)
        self.a('logout')
        self.assertIsNone(self.a('state')['email'])
        self.a('login',401,email='author@example.org',password='incorrect')
        self.a('login',**self.a.credentials)
        self.assertEqual(self.a('state',expectedEmail=None)['email'],'author@example.org')
        self.a('deleteAccount',403,password='wrong-password')
        self.a('save',401,expectedEmail=None,**PROFILE)
        self.a('save',401,expectedEmail='reader@example.org',**PROFILE)
        self.assertTrue(self.a('state')['email'])
        with closing(server.connect()) as db:
            self.assertNotIn(PASSWORD,db.execute('select digest from users').fetchone()[0])

    def test_browser_security(self):
        self.a('state',403,headers={'Origin':'http://unrelated.invalid'})
        self.a('state',403,headers={'Host':'unrelated.invalid'})
        self.a('state',415,headers={'Content-Type':'text/plain'})
        with closing(HTTPConnection('127.0.0.1',self.port)) as conn:
            conn.request('GET','/../server.py')
            self.assertEqual(conn.getresponse().status,404)

    def test_name_and_profile_ownership(self):
        p = self.a('save',**PROFILE)['profiles'][0]
        self.assertEqual(p['visibility'],'hidden')
        self.assertFalse(self.a('available',name='FARMER')['available'])
        self.b('signup',**self.b.credentials)
        self.b('save',409,name='Farmer',display='Another farmer')
        self.b('save',403,id=p['id'],**PROFILE)
        self.b('deleteProfile',403,id=p['id'])
        self.b('addSource',403,id=p['id'],**SOURCE)
        self.b('request',403,id=p['id'])
        self.assertEqual(self.b('state')['profiles'],[])

    def test_two_owners_multiple_profiles_edit_restart_and_logout(self):
        self.b('signup',**self.b.credentials)
        image=('data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwC'
               'AAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        expected={}
        for client,other,prefix in [(self.a,self.b,'author'),(self.b,self.a,'reader')]:
            for suffix in ('one','two'):
                name=prefix+suffix
                profiles=client('save',name=name,display='Draft')['profiles']
                pid=next(p['id'] for p in profiles if p['name']==name)
                self.assertTrue(all(p['visibility']=='hidden' for p in profiles))
                other('save',403,id=pid,name=name,display='Unauthorized')
                fields=dict(name=name,display='Updated '+name,description='Private notes '+name,
                            style='Quiet '+name,picture=image,cloudPolicy='local')
                client('save',id=pid,**fields)
                expected[pid]=fields
            client('deleteAccount',400,password=PASSWORD)
        for _ in range(2):
            server.init()
            for client,prefix in [(self.a,'author'),(self.b,'reader')]:
                state=client('state')
                self.assertEqual(state['email'],client.credentials['email'])
                self.assertEqual(len(state['profiles']),2)
                for p in state['profiles']:
                    self.assertTrue(p['owner'] and p['name'].startswith(prefix))
                    for k,v in expected[p['id']].items():
                        self.assertEqual(p[k],v)
        stale=Client(self.port,'author')
        stale.cookie=self.a.cookie
        self.a('logout')
        server.init()
        self.assertIsNone(stale('state')['email'])
        self.assertEqual(len(self.b('state')['profiles']),2)

    def test_ingestion_replace_and_remove(self):
        pid = self.a('save',**PROFILE)['profiles'][0]['id']
        self.a('newChat',id=pid,status=400)
        self.a('addSource',400,id=pid,**dict(SOURCE,permission=False))
        self.a('addSource',400,id=pid,**dict(SOURCE,text='',url='https://127.0.0.1/'))
        data = 'data:text/plain;base64,'+base64.b64encode(NOTES.encode()).decode()
        p = self.a('addSource',id=pid,**dict(SOURCE,text='',data=data,fileName='farm.txt'))['profiles'][0]
        self.assertTrue(p['ready'])
        sid = p['sources'][0]['id']
        self.a('addSource',400,id=pid,replace=sid,**dict(SOURCE,text=''))
        self.assertEqual(self.a('readSource',id=pid,source=sid)['text'],NOTES)
        p = self.a('addSource',id=pid,replace=sid,**dict(SOURCE,text='Too little.'))['profiles'][0]
        self.assertFalse(p['ready'])
        self.a('readSource',404,id=pid,source=sid)
        self.a('removeSource',id=pid,source=p['sources'][0]['id'])
        self.assertEqual(self.a('state')['profiles'][0]['sources'],[])

    def test_original_isolation_recovery_and_purge(self):
        pid = self.create()
        self.b('signup',**self.b.credentials)
        other = self.b('save',**dict(PROFILE,name='second'))['profiles'][0]['id']
        raw = b'\xef\xbb\xbf'+NOTES.encode()+b'\r\n'
        upload = dict(SOURCE,text='',fileName='../same.txt',
                      data='data:text/plain;base64,'+base64.b64encode(raw).decode())
        self.b('addSource',403,id=pid,**upload)
        for client,key in ((self.a,pid),(self.b,other)):
            client('addSource',id=key,**upload)
            folder = server.DATA/'uploads'/str(key)
            original, = folder.iterdir()
            self.assertEqual(original.read_bytes(),raw)
        self.a('save',id=pid,**dict(PROFILE,name='renamed'))
        self.a('deleteProfile',id=pid)
        server.init()
        first, = server.upload_folder(pid).iterdir()
        self.assertEqual(first.read_bytes(),raw)
        self.a('restore',id=pid)
        self.a('deleteProfile',id=pid)
        self.a('deleteAccount',password=PASSWORD)
        with patch.object(server,'now',return_value=server.now()+server.MONTH+1):
            server.init()
        self.assertFalse(first.exists())
        self.assertEqual(original.read_bytes(),raw)

    def test_original_replacement_and_storage_failure(self):
        pid = self.a('save',**PROFILE)['profiles'][0]['id']
        upload = dict(SOURCE,text='',fileName='book.md',
                      data='data:text/plain;base64,'+base64.b64encode(NOTES.encode()).decode())
        def add(**opts):
            return self.a('addSource',id=pid,**upload,**opts)['profiles'][0]['sources'][0]['id']
        sid = add()
        folder = server.upload_folder(pid)
        old, = folder.iterdir()
        with patch.object(server.os,'fsync',side_effect=OSError('full')):
            self.a('addSource',507,id=pid,replace=sid,**upload)
        self.assertEqual(list(folder.iterdir()),[old])
        self.assertEqual(old.read_bytes(),NOTES.encode())
        sid = add(replace=sid)
        self.assertFalse(old.exists())
        current, = folder.iterdir()
        self.assertEqual(current.read_bytes(),NOTES.encode())
        self.a('removeSource',id=pid,source=sid)
        self.assertFalse(current.exists())

    def test_request_approve_revoke_and_restore(self):
        pid = self.create('visible')
        self.b('signup',**self.b.credentials)
        self.b('newChat',403,id=pid)
        self.assertTrue(self.b('request',id=pid)['profiles'][0]['pending'])
        email = self.b.credentials['email']
        self.assertEqual(self.a('state')['profiles'][0]['requests'],[email])
        self.a('deny',id=pid,email=email)
        self.a('save',id=pid,**PROFILE,visibility='hidden')
        self.assertEqual(self.b('state')['profiles'],[])
        self.a('grant',id=pid,email=email)
        self.b('readSource',403,id=pid,source=1)
        self.a('save',id=pid,**PROFILE,shareSources=True)
        self.assertEqual(self.b('readSource',id=pid,source=1)['text'],NOTES)
        cid = self.b('newChat',id=pid)['chats'][0]['id']
        self.b('send',id=cid,content='Where were you raised?')
        self.assertEqual(self.a('state')['chats'],[])
        self.a('deny',id=pid,email=email)
        self.b('send',403,id=cid,content='Continue')
        self.b('readSource',403,id=pid,source=1)
        self.assertEqual(len(self.b('state')['chats'][0]['messages']),2)
        self.a('save',id=pid,**PROFILE,visibility='public')
        self.b('send',id=cid,content='Continue')
        self.a('save',id=pid,**PROFILE,visibility='hidden')
        self.b('send',403,id=cid,content='Continue')
        self.a('grant',id=pid,email=email)
        self.a('deleteProfile',id=pid)
        self.b('send',403,id=cid,content='Continue')
        self.a('restore',id=pid)
        self.b('send',id=cid,content='Continue')

    def test_chat_isolation_and_persistence(self):
        pid = self.create('public')
        other = self.a('save',name='city',display='A different profile')['profiles'][-1]['id']
        self.a('addSource',id=other,**dict(SOURCE,text=NOTES+' Secret.'))
        self.b('signup',**self.b.credentials)
        first = self.b('newChat',id=pid)['chats'][0]['id']
        second = self.b('newChat',id=pid)['chats'][1]['id']
        self.b('send',id=first,content='Where?')
        self.a('send',403,id=first,content='Continue')
        self.a('deleteChat',403,id=first)
        self.b('logout')
        server.init()
        chats = self.b('login',**self.b.credentials)['chats']
        self.assertEqual([len(c['messages']) for c in chats],[2,0])
        self.spy.reply.side_effect = lambda *args: self.inspect_payload(*args)
        self.b('send',id=second,content='Where were you raised?')
        self.assertEqual(len(self.b('deleteChat',id=first)['chats']),1)

    def inspect_payload(self,display,style,sources,history,question,bundled):
        self.assertFalse(bundled)
        self.assertEqual(history,[])
        self.assertEqual([s['text'] for s in sources],[NOTES])
        return dict(content='test marker')

    def test_revoke_during_inference(self):
        pid = self.create('public')
        self.b('signup',**self.b.credentials)
        cid = self.b('newChat',id=pid)['chats'][0]['id']
        def revoke(*args):
            self.a('save',id=pid,**PROFILE,visibility='hidden')
            return dict(content='must be discarded')
        self.spy.reply.side_effect = revoke
        self.b('send',409,id=cid,content='Who are you?')
        self.assertEqual(self.b('state')['chats'][0]['messages'],[])

    def test_overlapping_chat_writes_preserve_winner_and_allow_retry(self):
        pid=self.create()
        cid=self.a('newChat',id=pid)['chats'][0]['id']
        def overlap(*args):
            # While the first request is generating, issue a second HTTP
            # request against the same starting revision.
            self.spy.reply.side_effect=None
            self.a('send',id=cid,content='Second question')
            return dict(content='Stale answer')
        self.spy.reply.side_effect=overlap
        self.a('send',409,id=cid,content='First question')
        turns=self.a('state')['chats'][0]['messages']
        self.assertEqual([t['content'] for t in turns],['Second question','test marker'])
        self.spy.reply.side_effect=RuntimeError('Inference unavailable')
        self.a('send',503,id=cid,content='First question')
        self.spy.reply.side_effect=None
        turns=self.a('send',id=cid,content='First question')['chats'][0]['messages']
        self.assertEqual([t['content'] for t in turns],
                         ['Second question','test marker','First question','test marker'])

    def test_inference_failure_and_session_termination(self):
        pid = self.create('public')
        self.b('signup',**self.b.credentials)
        cid = self.b('newChat',id=pid)['chats'][0]['id']
        self.spy.reply.side_effect = RuntimeError('Local inference unavailable.')
        self.b('send',503,id=cid,content='Where?')
        self.assertEqual(self.b('state')['chats'][0]['messages'],[])
        def sign_out(*args):
            self.b('logout')
            return dict(content='must be discarded')
        self.spy.reply.side_effect = sign_out
        self.b('send',401,id=cid,content='Where?')
        self.assertEqual(self.b('login',**self.b.credentials)['chats'][0]['messages'],[])

    def test_groq_account_isolation(self):
        pid=self.create('public')
        self.a('save',id=pid,visibility='public',cloudPolicy='all',**PROFILE)
        self.b('signup',**self.b.credentials)
        opts=dict(provider='groq',cloudConsent=True,content='Hi')
        ca=self.a('newChat',id=pid)['chats'][0]['id']
        cb=self.b('newChat',id=pid)['chats'][0]['id']
        seen=[]
        def reply(*args):
            seen.append(server.model._credential.get())
            return dict(content='Hello',mode='social',citations=[])
        self.spy.reply.side_effect=reply
        with patch.dict('os.environ',GROQ_API_KEY='legacy'), \
             patch.object(server.model,'validate_key') as validate:
            state=self.a('saveGroqKey',apiKey='owner-key-secret')
            self.assertTrue(state['groqReady'])
            self.assertNotIn('owner-key-secret',json.dumps(state))
            self.assertFalse(self.b('state')['groqReady'])
            self.b('send',400,id=cb,**opts)
            self.b('testGroqKey',400)
            self.b('saveGroqKey',apiKey='participant-key-secret')
            self.b('testGroqKey')
            validate.assert_called_with('participant-key-secret')
            self.b('send',id=cb,**opts)
            self.a('send',id=ca,**opts)
            self.b('send',403,id=ca,**opts)
            validate.side_effect=RuntimeError('Groq rejected the key.')
            self.b('saveGroqKey',400,apiKey='rejected-key')
            self.b('send',id=cb,**opts)
            validate.side_effect=None
            self.b('saveGroqKey',apiKey='replacement-key')
            self.b('send',id=cb,**opts)
            self.b('removeGroqKey')
            self.b('send',400,id=cb,**opts)
            self.a('send',id=ca,**opts)
        self.assertEqual(seen,['participant-key-secret','owner-key-secret','participant-key-secret',
                               'replacement-key','owner-key-secret'])
        with closing(server.connect()) as db:
            row=db.execute('select * from groq_keys').fetchone()
            self.assertNotIn(b'owner-key-secret',row['ciphertext'])
            with self.assertRaises(RuntimeError):
                server.key_store.unlock(self.b.credentials['email'],row['ciphertext'])
        self.a('deleteProfile',id=pid)
        self.a('deleteAccount',password=PASSWORD)
        self.assertFalse(self.a('recover',**self.a.credentials)['groqReady'])

    def test_custom_profile_cloud_permissions(self):
        pid = self.create('public')
        self.b('signup',**self.b.credentials)
        def access(client):
            return client('state')['profiles'][0]['cloudAllowed']
        self.assertTrue(access(self.a))
        self.assertFalse(access(self.b))
        self.b('save',403,id=pid,cloudPolicy='all',**PROFILE)
        self.a('save',400,id=pid,cloudPolicy='invalid',**PROFILE)
        cid=self.b('newChat',id=pid)['chats'][0]['id']
        opts=dict(id=cid,provider='groq',content='Where were you raised?',cloudConsent=True)
        self.b('send',403,**opts)
        self.a('save',id=pid,visibility='public',cloudPolicy='all',**PROFILE)
        self.assertTrue(access(self.b))
        self.b('send',400,**dict(opts,cloudConsent=False))
        with patch.dict('os.environ',GROQ_API_KEY='legacy'):
            self.b('send',400,**opts)
        self.spy.reply.assert_not_called()
        with patch.object(server.model,'validate_key'):
            self.b('saveGroqKey',apiKey='test')
            self.b('send',**opts)
            self.assertFalse(self.spy.reply.call_args.args[-1])
            self.b('send',400,**dict(opts,provider='local'))
            self.b('send',400,**dict(opts,cloudConsent=False))
            self.a('save',id=pid,visibility='public',cloudPolicy='local',**PROFILE)
            self.a('save',id=pid,visibility='public',**PROFILE)
            self.assertFalse(access(self.a))
            self.b('send',403,**opts)
            self.assertEqual(len(self.b('state')['chats'][0]['messages']),2)
            other=self.a('newChat',id=pid)['chats'][0]['id']
            self.a('send',403,**dict(opts,id=other))
            self.spy.reply.assert_called_once()
            self.a('send',id=other,content='Hello',provider='local')

    def test_custom_owner_model_choice(self):
        pid=self.create()
        with patch.object(server.model,'validate_key'):
            self.a('saveGroqKey',apiKey='test')
            for provider in server.model.GROQ_MODELS:
                cid=self.a('newChat',id=pid)['chats'][-1]['id']
                state=self.a('send',id=cid,content='Hello',provider=provider,cloudConsent=True)
                self.assertEqual(state['chats'][-1]['messages'][-1]['provider'],provider)

    def test_cloud_consent_threads_and_private_profiles(self):
        pid=self.create()
        with patch.object(server,'SAMPLES',server.ROOT/'personalities'):
            server.init()
        sample=next(p for p in self.a('state')['profiles'] if p['sample'])
        private=self.a('newChat',id=pid)['chats'][-1]['id']
        cid=self.a('newChat',id=sample['id'])['chats'][-1]['id']
        opts=dict(provider='groq',content='Hello',cloudConsent=True)
        self.a('send',400,id=private,provider='groq',content='Hello')
        self.a('send',400,id=cid,provider='groq',content='Hello')
        with patch.dict('os.environ',GROQ_API_KEY='legacy'):
            self.a('send',400,id=cid,**opts)
        self.spy.reply.assert_not_called()
        with patch.object(server.model,'validate_key'):
            self.a('saveGroqKey',apiKey='test-token')
            state=self.a('send',id=cid,**opts)
            self.assertNotIn('test-token',json.dumps(state))
            self.assertEqual(state['chats'][-1]['messages'][-1]['provider'],'groq')
            self.a('send',400,id=cid,content='Hello')
            fresh=self.a('newChat',id=sample['id'])['chats'][-1]['id']
            self.a('send',id=fresh,content='Hello')
            self.a('send',400,id=fresh,**opts)

    def test_roster_replacement(self):
        with patch.object(server,'SAMPLES',server.ROOT/'docs'/'legacy-samples'):
            server.init()
        p=self.a('state')['profiles'][0]
        c=self.a('newChat',id=p['id'])['chats'][0]
        self.a('send',id=c['id'],content='Hello')
        with patch.object(server,'SAMPLES',server.ROOT/'personalities'):
            server.init()
        state=self.a('state')
        self.assertEqual({p['name'] for p in state['profiles']},{'jobs','rick','kishimoto','gandhi'})
        self.assertIsNone(state['chats'][0]['profile'])
        self.assertEqual(state['chats'][0]['messages'][0]['content'],'Hello')
        self.a('send',403,id=c['id'],content='Hello')

    def test_sample_update_preserves_chat(self):
        with patch.object(server,'SAMPLES',server.ROOT/'personalities'):
            server.init()
            p=self.a('state')['profiles'][0]
            cid=self.a('newChat',id=p['id'])['chats'][0]['id']
            self.a('send',id=cid,content='Hello')
            with closing(server.connect()) as db, db:
                db.execute("update profiles set picture='old.svg' where id=?",(p['id'],))
                db.execute("delete from sources where profile=?",(p['id'],))
            server.init()
            state=self.a('state')
            new=next(item for item in state['profiles'] if item['id']==p['id'])
            self.assertEqual(new['picture'],p['picture'])
            self.assertEqual(len(new['sources']),len(p['sources']))
            self.assertEqual(state['chats'][0]['profile'],p['id'])
            self.assertEqual(state['chats'][0]['messages'][0]['content'],'Hello')

    def test_read_only_samples(self):
        with patch.object(server,'SAMPLES',server.ROOT/'personalities'):
            server.init()
            server.init()
        profiles = self.a('state')['profiles']
        self.assertEqual(len(profiles),4)
        for p in profiles:
            self.assertTrue(p['ready'] and p['sources'] and p['access'])
            self.assertFalse(p['owner'])
            self.a('save',403,id=p['id'],**PROFILE)
            self.a('deleteProfile',403,id=p['id'])

    def test_account_recovery_and_invalidation(self):
        pid = self.create()
        self.a('deleteAccount',400,password=PASSWORD)
        self.b('login',**self.a.credentials)
        self.a('deleteProfile',id=pid)
        self.a('deleteAccount',password=PASSWORD)
        self.assertIsNone(self.b('state')['email'])
        self.assertTrue(self.a('login',403,**self.a.credentials)['deleted'])
        state = self.a('recover',**self.a.credentials)
        self.assertTrue(state['profiles'][0]['deleted'])
        self.a('restore',id=pid)

    def test_permanent_expiry_and_history(self):
        pid = self.create('public')
        self.b('signup',**self.b.credentials)
        cid = self.b('newChat',id=pid)['chats'][0]['id']
        self.b('send',id=cid,content='Where?')
        self.a('deleteProfile',id=pid)
        self.a('deleteAccount',password=PASSWORD)
        with patch.object(server,'now',return_value=server.now()+server.MONTH+1):
            server.init()
            self.a('recover',401,**self.a.credentials)
            state = self.b('login',**self.b.credentials)
            self.assertIsNone(state['chats'][0]['profile'])
            self.assertEqual(len(state['chats'][0]['messages']),2)
            with closing(server.connect()) as db:
                for table in ('profiles','sources','permissions'):
                    self.assertEqual(db.execute('select count(*) from '+table).fetchone()[0],0)
                self.assertEqual(db.execute('select count(*) from users').fetchone()[0],1)


    def test_retry_after_lost_reply_does_not_generate_twice(self):
        pid=self.create()
        cid=self.a('newChat',id=pid)['chats'][0]['id']
        turn=dict(id=cid,content='Where were you raised?',requestId='a'*32,activeChat=cid)
        self.a('send',**turn)
        server.init()
        saved=self.a('send',**turn)['chats'][0]['messages']
        self.assertEqual(len(saved),2)
        self.assertEqual(saved[0]['requestId'],turn['requestId'])
        self.assertEqual(self.spy.reply.call_count,1)
        self.a('send',409,**dict(turn,content='Another question'))
        self.a('send',400,**dict(turn,requestId='bad'))
        self.b('signup',**self.b.credentials)
        self.b('send',403,**turn)
        state=self.a('send',**dict(turn,requestId='b'*32))
        self.assertEqual(len(state['chats'][0]['messages']),4)
        self.assertEqual(self.spy.reply.call_count,2)

    def test_lazy_history_is_private_and_stable(self):
        pid=self.create('public')
        cid=self.a('newChat',id=pid)['chats'][0]['id']
        rows=[dict(role='user' if i%2==0 else 'assistant',content=str(i)) for i in range(102)]
        with closing(server.connect()) as db,db:
            db.execute('update chats set messages=? where id=?',(json.dumps(rows),cid))
        self.assertEqual(self.a('state',activeChat=0)['chats'][0]['messages'],[])
        page=self.a('state',activeChat=cid)['chats'][0]
        self.assertEqual(page['title'],'0')
        self.assertEqual(page['messages'],rows[-40:])
        self.b('signup',**self.b.credentials)
        self.assertFalse(self.b('state',activeChat=cid)['chats'])
        self.b('chatPage',403,id=cid,before=62)
        self.a('chatPage',409,id=cid,before=103)
        self.a('chatPage',400,id=cid,before=-1)
        self.a('deleteProfile',id=pid)
        result=page['messages']
        while page['earlier']:
            page=self.a('chatPage',id=cid,before=page['earlier'])
            result=page['messages']+result
        self.assertEqual(result,rows)
        self.a('deleteChat',id=cid)
        self.a('chatPage',403,id=cid,before=1)

    def test_indexing_status_is_durable_and_owner_only(self):
        pid=self.create('public')
        self.b('signup',**self.b.credentials)
        self.assertIsNone(self.b('state')['profiles'][0]['ingestion'])
        self.b('ingestionStatus',403,id=pid)
        current=self.a('state')['profiles'][0]
        sid=current['sources'][0]['id']
        self.assertEqual(current['ingestion']['status'],'indexed')
        def interrupted(data):
            state=self.a('ingestionStatus',id=pid)['ingestion']
            self.assertEqual(state['status'],'processing')
            self.assertEqual(set(state),{'started','status'})
            self.a('addSource',409,id=pid,**SOURCE)
            self.assertIsNone(self.b('state')['profiles'][0]['ingestion'])
            raise server.Problem('Invalid document')
        with patch.object(server,'extract',side_effect=interrupted):
            self.a('addSource',400,id=pid,replace=sid,**SOURCE)
        server.init()
        p=self.a('state')['profiles'][0]
        self.assertEqual(p['ingestion']['status'],'failed')
        self.assertEqual(p['sources'],current['sources'])
        with closing(server.connect()) as db,db:
            db.execute("update ingestion set status='processing' where profile=?",(pid,))
        server.init()
        self.assertEqual(self.a('ingestionStatus',id=pid)['ingestion']['status'],'interrupted')
        result=self.a('addSource',id=pid,**dict(SOURCE,text=NOTES+' New text.'))
        self.assertEqual(result['profiles'][0]['ingestion']['status'],'indexed')
        self.a('deleteProfile',id=pid)
        with patch.object(server,'now',return_value=server.now()+server.MONTH+1):
            server.init()
        with closing(server.connect()) as db:
            self.assertEqual(db.execute('select count(*) from ingestion').fetchone()[0],0)

    def test_restart_invalidates_pending_extraction(self):
        pid=self.create()
        original=server.extract
        def restart(data):
            server.init()
            return original(data)
        with patch.object(server,'extract',side_effect=restart):
            self.a('addSource',409,id=pid,**dict(SOURCE,text=NOTES+' New content.'))
        p=self.a('state')['profiles'][0]
        self.assertEqual(p['ingestion']['status'],'interrupted')
        self.assertEqual(len(p['sources']),1)

    def test_duplicate_upload_before_transcription(self):
        pid = self.create()
        self.a('addSource',409,id=pid,**SOURCE)
        upload = dict(SOURCE,text='',fileName='lesson.mp4',data='data:video/mp4;base64,YWJj')
        with patch.object(server.video_ingest,'ingest',return_value=(NOTES+' Another chapter.','speech')) as ingest:
            self.a('addSource',id=pid,**upload)
            server.init()
            self.a('addSource',409,id=pid,**upload)
            self.assertEqual(ingest.call_count,1)
        self.assertEqual(len(self.a('state')['profiles'][0]['sources']),2)

    def test_exact_expiry_offline(self):
        pid = self.create()
        deleted=server.now()
        with patch.object(server,'now',return_value=deleted):
            self.a('deleteProfile',id=pid)
            self.a('deleteAccount',password=PASSWORD)
        with patch.object(server,'now',return_value=deleted+server.MONTH):
            server.init()
            self.a('recover',401,**self.a.credentials)
            with closing(server.connect()) as db:
                self.assertEqual(db.execute('select count(*) from profiles').fetchone()[0],0)

    def test_readiness_upgrade_and_restart(self):
        pid = self.create()
        with closing(server.connect()) as db, db:
            db.execute('update profiles set ready=0 where id=?',(pid,))
        server.init()
        self.assertTrue(self.a('state')['profiles'][0]['ready'])
        with closing(server.connect()) as db:
            rev = db.execute('select revision from profiles').fetchone()[0]
        server.init()
        with closing(server.connect()) as db:
            self.assertEqual(rev,db.execute('select revision from profiles').fetchone()[0])
            self.assertEqual(db.execute('pragma user_version').fetchone()[0],4)
            self.assertFalse(db.execute('pragma foreign_key_check').fetchall())

    def test_recover_maintenance(self):
        with server.LocalServer(('127.0.0.1',0),server.Handler) as http:
            with patch.object(server,'connect',side_effect=server.sqlite3.OperationalError('private fixture')):
                with self.assertLogs('chhal',level='WARNING') as messages:
                    http.service_actions()
                self.assertNotIn('private fixture',str(messages.output))
            self.assertLessEqual(http.next_cleanup-server.time.monotonic(),30)
            http.next_cleanup = 0
            http.service_actions()
            self.assertGreater(http.next_cleanup-server.time.monotonic(),200)


if __name__=='__main__':
    unittest.main()

