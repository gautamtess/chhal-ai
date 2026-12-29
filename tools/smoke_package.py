"""Exercise an extracted application across two real process launches, with disposable data."""
import base64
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
                        subprocess.run(['pwsh.exe','-NoProfile','-NonInteractive','-Command',"""
                            $ErrorActionPreference='Stop'
                            Add-Type -AssemblyName System.Speech
                            $speaker=[System.Speech.Synthesis.SpeechSynthesizer]::new()
                            try {
                                $voice=$speaker.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'en-*' } | Select-Object -First 1
                                if (!$voice) { throw 'Install an English Windows voice for the optional speech test.' }
                                $speaker.SelectVoice($voice.VoiceInfo.Name)
                                $speaker.SetOutputToWaveFile((Join-Path (Get-Location) 'sample.wav'))
                                $speaker.Speak('The orchard opens every Tuesday morning. Our volunteers collect fresh apples and pears in wooden baskets. Families can visit the farm and meet our friendly gardeners.')
                            } finally { $speaker.Dispose() }
                        """],cwd=data,check=True,timeout=45)
                        encoded=base64.b64encode((Path(data)/'sample.wav').read_bytes()).decode()
                        result=api('addSource',id=pid,name='Speech',permission=True,provenance='Synthetic',
                                   fileName='sample.wav',data='data:audio/wav;base64,'+encoded)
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
