"""Exercise an extracted application across two real process launches, with disposable data."""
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
    with client.open(req,timeout=15) as response:
        return json.load(response)


with tempfile.TemporaryDirectory() as data:
    for attempt in range(2):
        start=time.perf_counter()
        with subprocess.Popen([sys.executable,'-X','utf8','server.py'],cwd=root,
                env=dict(os.environ,CHHAL_PORT='0',CHHAL_DATA=data),stdout=subprocess.PIPE,
                text=True,encoding='utf8') as proc:
            try:
                url=proc.stdout.readline().strip().split()[-1]
                assert url.startswith('http://127.0.0.1:')
                print('startup ms',round(1000*(time.perf_counter()-start),2))
                timings=[]
                for _ in range(10):
                    begin=time.perf_counter()
                    for path in ('/','/app.js','/style.css','/view.js'):
                        with client.open(url+path,timeout=10) as page:
                            assert page.status==200 and page.read()
                    timings.append(1000*(time.perf_counter()-begin))
                print('HTML and modules median ms',round(median(timings),2))
                state=api('login' if attempt else 'signup',email='trial@example.org',password='temporary-user')
                assert len([p for p in state['profiles'] if p['sample'] and p['ready']])==4
                if not attempt:
                    state=api('save',name='orchard',display='Test orchard')
                    pid=next(p['id'] for p in state['profiles'] if p['owner'])
                    begin=time.perf_counter()
                    api('addSource',id=pid,name='Farm',permission=True,provenance='Synthetic',
                        text='I grew apples in a valley between two mountains. The orchard was beside a winding river. Each autumn the village children helped me collect ripe fruit and pack wooden crates for the market.')
                    print('ingestion ms',round(1000*(time.perf_counter()-begin),2))
                    api('newChat',id=pid)
                else:
                    assert state['chats'][0]['profile']==pid
                    assert next(p for p in state['profiles'] if p['owner'])['ready']
                    print('Restart and persistence passed')
            finally:
                proc.terminate()
                proc.wait(timeout=10)
