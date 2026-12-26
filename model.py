"""Single local worker. JSON lines over private pipes, fresh context for each turn."""
import atexit
import json
from pathlib import Path
from queue import Queue, Empty
import subprocess
from threading import Thread, Lock

_worker = None
_mutex = Lock()

def _reader(proc, output):
    for line in proc.stdout:
        if line.startswith("RESULT "):
            output.put(json.loads(line[7:]))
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
    with _mutex:
        if not _worker or _worker.poll() is not None:
            _output = Queue()
            _worker = subprocess.Popen(["node", "inference.mjs"],cwd=Path(__file__).parent,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,encoding="utf-8",
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            Thread(target=_reader,args=(_worker,_output),daemon=True).start()
        try:
            _worker.stdin.write(json.dumps(dict(system=system,prompt=prompt,tokens=tokens))+"\n")
            _worker.stdin.flush()
            result = _output.get(timeout=300)
        except (Empty, OSError):
            close()
            result = None
        if not result or not result.get('answer'):
            raise RuntimeError('Local inference failed. Check Node, model and runtime setup.')
        return result['answer'].strip()
