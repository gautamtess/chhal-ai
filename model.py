"""Request-scoped routing. Local by default, no implicit network fallback."""
import os
import http.client
from contextlib import contextmanager
from contextvars import ContextVar
import atexit
import json
from pathlib import Path
from queue import Queue, Empty
import subprocess
from threading import Thread, Lock

_worker = None
_mutex = Lock()
GROQ_MODEL = 'openai/gpt-oss-20b'
GROQ_MODELS = {'groq':GROQ_MODEL,'groq120':'openai/gpt-oss-120b',
               'groqQwen':'qwen/qwen3.8-27b','groqAllam':'allam-2-7b'}
_request = ContextVar('inference', default=None)

def cloud_active():
    state=_request.get()
    return bool(state and state['provider'] in GROQ_MODELS)

_credential = ContextVar('groq_credential',default=None)

@contextmanager
def provider(name, *, api_key=None):
    if name!='local' and name not in GROQ_MODELS:
        raise ValueError('Unknown provider')
    state={'provider':name,'calls':0}
    credential=_credential.set(api_key)
    token=_request.set(state)
    try:
        yield state
    finally:
        _request.reset(token)
        _credential.reset(credential)

def validate_key(key):
    if not key or not key.isascii() or not key.isprintable() or ' ' in key or len(key)>512:
        raise RuntimeError('Enter a valid Groq API key.')
    conn=http.client.HTTPSConnection('api.groq.com',timeout=15)
    try:
        conn.request('GET','/openai/v1/models',headers={'Authorization':'Bearer '+key})
        response=conn.getresponse()
        if response.status in (401,403):
            raise RuntimeError('Groq rejected the key or denied access.')
        if response.status==429:
            raise RuntimeError('Groq rate limit reached. Try again later.')
        if response.status!=200 or not json.loads(response.read(256000))['data']:
            raise RuntimeError('Groq could not validate this key. Try again later.')
    except (OSError,http.client.HTTPException,ValueError,KeyError,TypeError):
        raise RuntimeError('Could not validate the key. Check your connection and try again.') from None
    finally:
        conn.close()


def _groq(system,prompt,tokens):
    key=_credential.get()
    if not key:
        raise RuntimeError('Add your Groq key in Account settings.')
    alias=_request.get()['provider']
    payload=dict(model=GROQ_MODELS[alias],temperature=0,max_completion_tokens=512+tokens,
        messages=[dict(role='system',content=system),dict(role='user',content=prompt)])
    if alias!='groqAllam':
        payload.update(reasoning_effort='low',include_reasoning=False)
    body=json.dumps(payload)
    conn=http.client.HTTPSConnection('api.groq.com',timeout=30)
    try:
        conn.request('POST','/openai/v1/chat/completions',body,
                     {'Authorization':'Bearer '+key,'Content-Type':'application/json'})
        response=conn.getresponse()
        if response.status!=200:
            if response.status==429:
                retry=response.getheader('retry-after','')
                if isinstance(retry,str) and retry.isdecimal() and len(retry)<9:
                    raise RuntimeError(f'Groq rate limit reached. Try again in about {int(retry)} seconds. '
                                       'You can choose a different model in a new chat.')
            problems={401:'Groq rejected the API key.',403:'Groq access denied. Check model permissions.',
                      429:'Groq rate limit reached. Try again later.'}
            raise RuntimeError(problems.get(response.status,f'Groq request failed (HTTP {response.status}).'))
        choice=json.loads(response.read(256000))['choices'][0]
        result=choice['message']['content']
        if choice.get('finish_reason')!='stop' or not isinstance(result,str) or not result.strip():
            raise RuntimeError('Groq returned an incomplete response.')
        return result.strip()
    except (OSError,http.client.HTTPException,ValueError,KeyError,IndexError,TypeError,AttributeError):
        raise RuntimeError('Groq connection or response failed. Check internet access and retry.') from None
    finally:
        conn.close()

def _reader(proc, output):
    try:
        for line in proc.stdout:
            if line.startswith("RESULT "):
                result = json.loads(line[7:])
                if not isinstance(result,dict):
                    break
                output.put(result)
    except (OSError,ValueError):
        pass
    finally:
        output.put(None)

@atexit.register
def close():
    global _worker
    if _worker:
        _worker.terminate()
        _worker.wait()
        _worker = None

def generate(system, prompt, tokens=75):
    global _worker, _output
    state=_request.get()
    if state:
        state['calls']+=1
        if state['provider'] in GROQ_MODELS:
            return _groq(system,prompt,tokens)
    with _mutex:
        if not _worker or _worker.poll() is not None:
            _output = Queue()
            try:
                _worker = subprocess.Popen(["node", "inference.mjs"],cwd=Path(__file__).parent,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding="utf-8",
                env={k:v for k,v in os.environ.items() if k.upper()!='GROQ_API_KEY'},
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            except OSError:
                raise RuntimeError('Local inference unavailable. Check Node installation.') from None
            Thread(target=_reader,args=(_worker,_output),daemon=True).start()
        try:
            _worker.stdin.write(json.dumps(dict(system=system,prompt=prompt,tokens=tokens))+"\n")
            _worker.stdin.flush()
            result = _output.get(timeout=300)
        except (Empty, OSError):
            close()
            result = None
        if result is None:
            close()
        if not result or not isinstance(result.get('answer'),str) or not result['answer'].strip():
            raise RuntimeError('Local inference failed. Check Node, model and runtime setup.')
        if state and result.get('firstTokenMs') is not None:
            state.setdefault('firstTokenMs', result['firstTokenMs'])
        return result['answer'].strip()
