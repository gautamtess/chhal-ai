"""Exercise actual social inference through the HTTP and SQLite stack."""
import sys, json, tempfile, threading, time, re
from pathlib import Path
from unittest.mock import patch
import server
sys.path.insert(0,str(Path(__file__).parent/'tests'))
from test_server import Client

def check_turn(q,mode,msg,previous):
    if msg['mode']!=mode or msg['citations'] or not msg['content'].strip():
        return False
    text=msg['content'].casefold()
    if mode=='unknown':
        return not re.search(r'\d',text)
    words=re.findall(r'\w+',q.casefold())
    if len(words)>1 and re.findall(r'\w+',text)==words:
        return False
    if text==previous.casefold() or re.search(r'\b(evidence|insufficient|unknown|biography)\b',text):
        return False
    if q=='Thank you!':
        return bool(re.search(r'welcome|pleasure|anytime|of course|glad|happy|nothing|mention|problem|honor|kind|gratitude|thank',text))
    return True

def run(out):
    failed=0
    with tempfile.TemporaryDirectory() as tmp, patch.object(server,'DATA',Path(tmp)), server.LocalServer(('127.0.0.1',0),server.Handler) as http:
        server.init()
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            user=Client(http.server_port,'casual')
            user.timeout=660
            profiles=user('signup',**user.credentials)['profiles']
            chats={p['display']:user('newChat',id=p['id'])['chats'][-1]['id'] for p in profiles}
            assert len(chats)==3 and len(set(chats.values()))==3
            prior={}
            for q,mode in [('Hi How are you?','social'),('Thank you!','social'),('Hi, what is the price of Bitcoin today?','unknown')]:
                for name,cid in chats.items():
                    if '--twain' in sys.argv and (name!='Mark Twain' or q!='Hi How are you?'):
                        continue
                    start=time.monotonic()
                    try:
                        state=user('send',id=cid,content=q)
                        msg=next(c for c in state['chats'] if c['id']==cid)['messages'][-1]
                        ok=check_turn(q,mode,msg,prior.get(cid,''))
                        prior[cid]=msg['content']
                    except Exception as exc:
                        ok=False
                        msg={'error':str(exc)}
                    failed+=int(not ok)
                    print(json.dumps(dict(profile=name,question=q,expected=mode,actual=msg,passed=ok,seconds=round(time.monotonic()-start,1))),file=out,flush=True)
        finally:
            http.shutdown()
    return failed

if __name__=='__main__':
    with open(sys.argv[1],'w',encoding='utf-8') as out:
        sys.exit(run(out))

