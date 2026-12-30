"""Exercise an extracted application across two real process launches, with disposable data."""
from speech_fixture import make_speech
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time
import urllib.request
import http.cookiejar

root = Path(sys.argv[1]).resolve()
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def api(action, **fields):
    req = urllib.request.Request(url+'/api/'+action,json.dumps(fields).encode(),{'Content-Type':'application/json'})
    with client.open(req,timeout=360 if action in ('addSource','send') else 15) as response:
        return json.load(response)


with tempfile.TemporaryDirectory() as data:
    port='0'
    for attempt in range(2):
        start=time.perf_counter()
        with subprocess.Popen([sys.executable,'-X','utf8','server.py'],cwd=root,
                env=dict(os.environ,CHHAL_PORT=port,CHHAL_DATA=data),stdout=subprocess.PIPE,
                text=True,encoding='utf8') as proc:
            try:
                url=proc.stdout.readline().strip().split()[-1]
                assert url.startswith('http://127.0.0.1:')
                # Session cookie names include the local port.
                port=url.rsplit(':',1)[1]
                print('startup ms',round(1000*(time.perf_counter()-start),2))
                timings=[]
                for _ in range(10):
                    begin=time.perf_counter()
                    for path in ('/','/app.js','/style.css','/view.js'):
                        with client.open(url+path,timeout=10) as page:
                            assert page.status==200 and page.read()
                    timings.append(1000*(time.perf_counter()-begin))
                print('HTML and modules median ms',round(median(timings),2))
                if attempt:
                    state=api('state')
                    assert state['email']=='trial@example.org', 'Login lost after process restart'
                else:
                    state=api('signup',email='trial@example.org',password='temporary-user')
                assert len([p for p in state['profiles'] if p['sample'] and p['ready']])==4
                if not attempt:
                    state=api('save',name='orchard',display='Test orchard')
                    pid=next(p['id'] for p in state['profiles'] if p['owner'])
                    begin=time.perf_counter()
                    api('addSource',id=pid,name='Farm',permission=True,provenance='Synthetic',
                        text='I grew apples in a valley between two mountains. The orchard was beside a winding river. Each autumn the village children helped me collect ripe fruit and pack wooden crates for the market.')
                    print('ingestion ms',round(1000*(time.perf_counter()-begin),2))
                    if '--speech' in sys.argv[2:]:
                        # Use a local synthetic voice and never record a microphone.
                        make_speech(data)
                        audio=(Path(data)/'sample.wav').read_bytes()
                        task=api('startUpload',id=pid,name='Speech',permission=True,provenance='Synthetic',
                                 fileName='sample.wav',size=len(audio))['ingestion']
                        request=urllib.request.Request(url+'/api/uploadChunk',audio,
                            {'Content-Type':'application/octet-stream','X-Profile':str(pid),
                             'X-Job':task['job'],'X-Offset':'0'})
                        with client.open(request,timeout=30) as response:
                            assert json.load(response)['ingestion']['offset']==len(audio)
                        api('finishUpload',id=pid,job=task['job'])
                        deadline=time.monotonic()+360
                        while True:
                            info=api('ingestionStatus',id=pid)['ingestion']
                            if info['status']=='indexed':
                                break
                            assert info['status'] in ('processing','queued') and time.monotonic()<deadline,info
                            time.sleep(.25)
                        result=api('state')
                        owner=next(p for p in result['profiles'] if p['owner'])
                        sid=next(s['id'] for s in owner['sources'] if s['name']=='Speech')
                        transcript=api('readSource',id=pid,source=sid)['text'].lower()
                        assert 'tuesday' in transcript and 'apples' in transcript, transcript
                        print('Recorded audio extraction and indexed transcript passed')
                    cid=api('newChat',id=pid)['chats'][0]['id']
                    api('send',id=cid,content='What is your personal email password?')
                else:
                    assert state['chats'][0]['profile']==pid
                    assert state['chats'][0]['messages'][-1]['mode']=='unknown'
                    assert next(p for p in state['profiles'] if p['owner'])['ready']
                    if '--chat' in sys.argv[2:]:
                        questions={
                            'jobs':('Who started Apple with you?', 'wozniak'),
                            'gandhi':('Where were you born?', 'porbandar'),
                            'rick':('What is your original dimension?', '137'),
                            'kishimoto':('When did Naruto debut?', '1999')
                        }
                        for profile in state['profiles']:
                            if not profile['sample']:
                                continue
                            name=profile['name']
                            question,expected=questions[name]
                            chat=api('newChat',id=profile['id'])['chats'][-1]
                            reply=api('send',id=chat['id'],content=question,provider='local')['chats'][-1]['messages'][-1]
                            assert reply['calls'] and reply['citations'] and expected in reply['content'].lower(),reply
                            print(name,reply['mode'],reply['seconds'],reply['content'],flush=True)
                    api('logout')
                    assert api('state')['email'] is None
                    assert api('login',email='trial@example.org',password='temporary-user')['email']=='trial@example.org'
                    print('Restart and persistence passed')
            finally:
                proc.terminate()
                proc.wait(timeout=10)
