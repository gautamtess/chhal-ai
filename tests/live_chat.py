"""Optional real-model integration test. Uses only an ephemeral database."""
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
            finally:
                http.shutdown()
