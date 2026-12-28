"""Optional real-model integration test. Uses only an ephemeral database."""
import base64
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import server
from test_server import Client, PROFILE, SOURCE


class LiveTest(unittest.TestCase):
    def test_live_chat(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server,'DATA',Path(tmp)), server.LocalServer(('127.0.0.1',0),server.Handler) as http:
            server.init()
            threading.Thread(target=http.serve_forever,daemon=True).start()
            try:
                user=Client(http.server_port,'live')
                user.timeout=350
                user('signup',**user.credentials)
                state=user('save',**PROFILE)
                pid=next(p['id'] for p in state['profiles'] if p['owner'])
                user('addSource',id=pid,**SOURCE)
                cid=user('newChat',id=pid)['chats'][0]['id']
                user('send',id=cid,content='Where were you raised?')
                user('logout')
                msg=user('login',**user.credentials)['chats'][0]['messages'][-1]
                print(msg)
                self.assertIn('farm',msg['content'].lower())
                self.assertTrue(msg['citations'])
                self.assertEqual(msg['mode'],'grounded')
                # Add a file to a profile after an existing conversation has begun.
                note = b'The orchard festival takes place in September. We celebrate the harvest with our neighbours.'
                user('addSource',id=pid,name='Festival calendar',fileName='festival.txt',
                     provenance='Original test note',permission=True,
                     data='data:text/plain;base64,'+base64.b64encode(note).decode())
                state=user('send',id=cid,content='When does the orchard festival take place?')
                reply=state['chats'][0]['messages'][-1]
                print(reply)
                self.assertIn('september',reply['content'].lower())
                self.assertIn('Festival calendar',str(reply['citations']))
                self.assertGreater(reply['calls'],0)
            finally:
                http.shutdown()
