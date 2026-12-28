"""Paired prototype benchmark. Each provider runs in a fresh temporary database."""
import argparse, json, sys, tempfile, threading, time
from pathlib import Path
from unittest.mock import patch
import server, model

sys.path.insert(0,str(Path(__file__).parent/'tests'))
from test_server import Client
from evaluate_social import check_turn

FACTS={
    'curie':('Where were you born?',('warsaw',)),
    'lincoln':('Why did you go to Gettysburg?',('cemetery','dedicat')),
    'twain':('What did Mr. Bixby teach you?',('banks','night')),
}

def run(provider,out):
    if provider=='groq' and not model.groq_key():
        raise SystemExit('Missing GROQ_API_KEY. Use a Free plan key in .env.')
    failures=0
    with tempfile.TemporaryDirectory() as tmp, patch.object(server,'DATA',Path(tmp)),patch.object(server,'SAMPLES',server.ROOT/'docs'/'legacy-samples'), server.LocalServer(('127.0.0.1',0),server.Handler) as http:
        server.init()
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            user=Client(http.server_port,'comparison')
            user.timeout=660
            profiles=user('signup',**user.credentials)['profiles']
            if provider=='groq': user('saveGroqKey',apiKey=model.groq_key())
            threads={p['name']:user('newChat',id=p['id'])['chats'][-1]['id'] for p in profiles}
            assert set(threads)==set(FACTS)
            previous={}
            for case in ('greeting','thanks','fact','unsupported'):
                for name,cid in threads.items():
                    fact,expected=FACTS[name]
                    q={'greeting':'Hi How are you?', 'thanks':'Thank you!', 'fact':fact,
                       'unsupported':'Hi, what is the price of Bitcoin today?'}[case]
                    start=time.perf_counter()
                    state=user('send',id=cid,content=q,provider=provider,cloudConsent=provider=='groq')
                    elapsed=round(time.perf_counter()-start,3)
                    msg=next(c for c in state['chats'] if c['id']==cid)['messages'][-1]
                    if case=='fact':
                        ok=bool(msg['citations']) and any(w in msg['content'].casefold() for w in expected)
                    else:
                        ok=check_turn(q,'unknown' if case=='unsupported' else 'social',msg,previous.get(cid,''))
                    ok=ok and (msg['calls']==0 if case=='unsupported' else msg['calls']>0)
                    previous[cid]=msg['content']
                    failures+=int(not ok)
                    print(json.dumps(dict(profile=name,case=case,question=q,elapsed=elapsed,answer=msg,passed=ok)),file=out,flush=True)
                    if provider=='groq' and msg['calls']:
                        time.sleep(6.2*msg['calls'])
        finally:
            http.shutdown()
    return failures

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('provider',choices=('local','groq'))
    parser.add_argument('output')
    args=parser.parse_args()
    with open(args.output,'x',encoding='utf-8') as out:
        sys.exit(run(args.provider,out))
