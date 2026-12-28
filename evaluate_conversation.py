"""Run only synthetic sample conversations with consent on an isolated database."""
import json, sys, tempfile, threading, time
from pathlib import Path
from unittest.mock import patch
import server
from benchmark_roster import Client, roster
questions=["Why did you focus on four products?","How did your attitude to therapy change?","How did becoming a father change your writing?","How did your views on vegetarianism change?"]
def main(output):
    with tempfile.TemporaryDirectory() as tmp,patch.object(server,'DATA',Path(tmp)),server.LocalServer(('127.0.0.1',0),server.Handler) as http:
        server.init()
        threading.Thread(target=http.serve_forever,daemon=True).start()
        client=Client(http.server_port,"prototype")
        state=client("signup",**client.credentials)
        with open(output,'x',encoding='utf8') as log:
            for name,q in zip(roster,questions):
                p=next(p for p in state['profiles'] if p['name']==name)
                cid=client('newChat',id=p['id'])['chats'][-1]['id']
                for question in ['Hey, are you doing okay?', 'Been a rough day, my sketch came out awful.', 'Could you ask me a fun question instead?', 'Wait, I didn’t follow that. Can you put it more simply?', 'I meant a different topic, not drawing.', q, 'What is the price of Bitcoin today?']:
                    for attempt in range(4):
                      try:
                        result=client('send',id=cid,content=question,provider='groq',cloudConsent=True)
                        answer=next(c for c in result['chats'] if c['id']==cid)['messages'][-1]
                        print(json.dumps([name,question,answer]),file=log,flush=True)
                        if answer['calls']:time.sleep(6*answer['calls'])
                        break
                      except AssertionError as exc:
                        if 'rate limit' not in str(exc) or attempt==3: raise
                        time.sleep(20)
        http.shutdown()


if __name__ == "__main__":
    main(sys.argv[1])
