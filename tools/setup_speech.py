"""Install checksum-pinned Windows x64 Whisper tools for local transcription."""
import hashlib
from pathlib import Path
import subprocess
import zipfile

MEDIA=Path(__file__).resolve().parents[1]/'runtime'/'media-tools'


def fetch(name,url,sha):
    path=MEDIA/name
    def verified(file):
        if not file.is_file():
            return False
        with file.open('rb') as stream:
            return hashlib.file_digest(stream,'sha256').hexdigest()==sha
    if not verified(path):
        partial=path.with_suffix('.partial')
        subprocess.run(['curl.exe','-fL','--retry','2','--proto','=https',url,'-o',partial],check=True)
        if not verified(partial):
            raise ValueError('Speech tool checksum failed')
        partial.replace(path)
    return path


if __name__=='__main__':
    MEDIA.mkdir(exist_ok=True,parents=True)
    fetch('en.bin','https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en-q5_1.bin',
          'c77c5766f1cef09b6b7d47f21b546cbddd4157886b3b5d6d4f709e91e66c7c2b')
    archive=fetch('w.zip','https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-bin-x64.zip',
                  'ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b')
    with zipfile.ZipFile(archive) as package:
        for name in package.namelist():
            if name.endswith(('.dll','whisper-cli.exe')):
                package.extract(name,MEDIA/'whisper')
    print('English speech tools verified.')
