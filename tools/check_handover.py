"""Run the reviewer journey over real HTTP on an isolated local database."""
import base64
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'tests')]
import server
from test_server import Client

QUESTION = 'When does the courier collect parcels?'


def run():
    with tempfile.TemporaryDirectory() as temp, patch.object(server,'DATA',Path(temp)), server.LocalServer(('127.0.0.1',0),server.Handler) as http:
        server.init()
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            user=Client(http.server_port,'handover')
            user.timeout=680
            user('signup',**user.credentials)
            state=user('save',name='mira.library',display='Mira',style='Warm and practical. Use short sentences.')
            profile=next(p for p in state['profiles'] if p['owner'])
            pid=profile['id']
            assert not profile['ready'] and profile['visibility']=='hidden'
            user('newChat',400,id=pid)
            def upload(title):
                path=ROOT/'public'/'guide'/(title+'.txt')
                return user('addSource',id=pid,name=title,fileName=path.name,
                    permission=True,provenance='Fictional library exercise',
                    data='data:text/plain;base64,'+base64.b64encode(path.read_bytes()).decode())
            upload('Shift-notes')
            cid=user('newChat',id=pid)['chats'][0]['id']
            def ask():
                result=user('send',id=cid,content=QUESTION)['chats'][0]['messages'][-1]
                print(result,flush=True)
                return result
            first=ask()
            assert first['mode']=='unknown' and not first['citations']
            upload('Delivery-update')
            second=ask()
            assert 'thursday' in second['content'].lower() and second['calls']>0
            assert 'Delivery-update' in str(second['citations'])
            user('logout')
            server.init()
            assert len(user('login',**user.credentials)['chats'][0]['messages'])==4
            print('PASS: hidden profile, readiness, abstention, live inference, citation and saved conversation.')
        finally:
            http.shutdown()


if __name__=='__main__':
    run()
