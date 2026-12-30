"""Run the Edge journey on a fresh, loopback-only instance with a disposable DB."""
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server


def run():
    with tempfile.TemporaryDirectory() as data, patch.object(server,'DATA',Path(data)), server.LocalServer(('127.0.0.1',0),server.Handler) as http:
        server.init()
        thread = threading.Thread(target=http.serve_forever,daemon=True)
        thread.start()
        try:
            # Hold the real extractor until a second tab polls the job.
            observed = threading.Event()
            process, payload = server.process_source, server.Handler.payload
            def delayed(*args):
                if not observed.wait(30):
                    raise TimeoutError('No upload status poll')
                return process(*args)
            def monitor(request):
                result = payload(request)
                if request.path=='/api/ingestionStatus' and request.headers.get('X-QA-Reopened')=='yes':
                    observed.set()
                return result
            def offline_validation(key):
                if not key.startswith('invalid-demo-'):
                    raise RuntimeError('Invalid test credential')
            with (patch.object(http.worker,'process',delayed), patch.object(server.Handler,'payload',monitor),
                  patch.object(server.model,'validate_key',offline_validation),
                  patch.object(server.model,'_groq',side_effect=AssertionError('Cloud calls disabled')) as cloud):
                subprocess.run(['node','tests/browser.mjs',f'http://127.0.0.1:{http.server_port}'],cwd=ROOT,check=True,timeout=240)
                cloud.assert_not_called()
        finally:
            http.shutdown()
            thread.join()


if __name__=='__main__':
    run()
