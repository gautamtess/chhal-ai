"""Install the local reference model. Validate before replacing any existing model."""
import hashlib
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent / 'runtime'
url = 'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf'
digest = '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'

def valid(path):
    if not path.exists() or path.stat().st_size != 491400032:
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == digest

if __name__=='__main__':
    root.mkdir(exist_ok=True)
    dest = root/'model.gguf'
    if not valid(dest):
        download = root/'qwen.partial'
        subprocess.run(['curl.exe','-fL','--retry','3','--proto','=https',url,'-o',str(download)],check=True)
        if not valid(download):
            raise ValueError('Model checksum failed')
        download.replace(dest)
    print('Qwen2.5 CPU model verified.')
