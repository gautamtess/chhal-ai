"""Live prototype comparison. Only fixed public samples and prompts, never user input."""
import json, sys, time, threading, tempfile
from pathlib import Path
from configure_groq import benchmark_key
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import server,model,engine

sys.path.insert(0,str(Path(__file__).parent/'tests'))
from test_server import Client

roster=['jobs','rick','kishimoto','gandhi']
social=['Hi How are you?', "You're funny!", 'Thank you!']
original=model._groq
drafts={key:[] for key in model.GROQ_MODELS}

def capture(*args):
    key=model._request.get()['provider']
    result=original(*args)
    drafts[key].append(result)
    return result

def run(key,port,folder,credential):
    client=Client(port,key.lower())
    client.timeout=150
    state=client('signup',**client.credentials)
    client('saveGroqKey',apiKey=credential)
    profiles={p['name']:p for p in state['profiles']}
    assert set(profiles)==set(roster)
    chats={k:client('newChat',id=profiles[k]['id'])['chats'][-1]['id'] for k in roster}
    with (folder/(key+'.jsonl')).open('x',encoding='utf8') as out:
        for i in range(7):
            for name in roster:
                prompts=social+profiles[name]['questions']+['What is the price of Bitcoin today?']
                question=prompts[i]
                drafts[key].clear()
                start=time.perf_counter()
                try:
                    state=client('send',id=chats[name],content=question,provider=key,cloudConsent=True)
                    answer=next(c for c in state['chats'] if c['id']==chats[name])['messages'][-1]
                except Exception as err:
                    answer={'mode':'error','content':str(err),'calls':len(drafts[key])}
                elapsed=round(time.perf_counter()-start,3)
                print(json.dumps(dict(profile=name,model=model.GROQ_MODELS[key],index=i,
                    question=question,elapsed=elapsed,drafts=drafts[key],answer=answer)),file=out,flush=True)
                if i<6:
                    time.sleep(6.3*max(1,len(drafts[key])))

def main(folder):
    credential=benchmark_key()
    folder.mkdir()
    with tempfile.TemporaryDirectory() as tmp,patch.object(server,'DATA',Path(tmp)),patch.object(model,'_groq',capture),server.LocalServer(('127.0.0.1',0),server.Handler) as http:
        server.init()
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            with ThreadPoolExecutor(4) as pool:
                jobs=[pool.submit(run,key,http.server_port,folder,credential) for key in model.GROQ_MODELS]
                for job in jobs: job.result()
        finally:
            http.shutdown()

if __name__=='__main__':main(Path(sys.argv[1]))
