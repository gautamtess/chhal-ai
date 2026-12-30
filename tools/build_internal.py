"""Build a deterministic internal source package from a strict file allowlist."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FILES = """LICENSE README.md Setup.cmd Start-Chhal.cmd requirements.txt
bundles.py engine.py fetch_model.py hybrid.py inference.mjs intents.py key_store.py
knowledge.py model.py server.py settings.py storage.py video_ingest.py uploads.py validation.py search_index.py
migrations/001.sql migrations/002.sql migrations/003.sql migrations/004.sql tools/setup_speech.py
dependencies/package.json dependencies/package-lock.json
public/guide/index.html public/guide/Shift-notes.txt public/guide/Delivery-update.txt
public/app.js public/index.html public/mark.svg public/style.css public/view.js public/portraits/credits.html
docs/backend.md docs/Walkthrough.md docs/KNOWLEDGE.md docs/Verification.md
research/catalog.md docs/Release.md""".split()


def build():
    files = FILES.copy()
    for name in ('jobs','gandhi','rick','kishimoto'):
        files.append(f'public/portraits/{name}.svg')
        for part in ('profile','knowledge','catalog','behaviour'):
            files.append(f'personalities/{name}/{part}.json')
    dest = ROOT/'runtime'/'Chhal-AI-1.0-Windows-internal.zip'
    dest.parent.mkdir(exist_ok=True)
    temp = dest.with_suffix('.tmp')
    with ZipFile(temp,'w') as archive:
        for name in sorted(files):
            path = ROOT/name
            if path.resolve() != path:
                raise ValueError('Unexpected link in release inputs')
            content = path.read_bytes()
            if name == 'README.md':
                content = (b'# Chhal AI 1.0 (Windows x64)\n\n'
                           b'Install Python 3.11+ and Node.js 22.9+ x64. Extract all files to a private folder. '
                           b'Double-click Setup.cmd once with internet access. Run Start-Chhal.cmd and open '
                           b'http://127.0.0.1:8765/. Create your own local account. Stop with Ctrl+C.\n\n'
                           b'See [setup and recovery](docs/Release.md), [walkthrough](docs/Walkthrough.md), '
                           b'[verification and limitations](docs/Verification.md) and [catalog license](research/catalog.md).\n')
            elif name == 'docs/KNOWLEDGE.md':
                guide=content.decode('utf8')
                content=('# Knowledge and sample provenance\n\n'+
                         guide[guide.index('Starting the server seeds'):guide.index('## Historical fixtures')]+
                         guide[guide.index('## Original document retention'):]).encode('utf8')
            elif name == 'docs/Walkthrough.md':
                content=content.split(b'## Interface checks')[0]
            archive.writestr(ZipInfo(name),content,compress_type=ZIP_DEFLATED)
    temp.replace(dest)
    print(dest,sha256(dest.read_bytes()).hexdigest())


if __name__=='__main__':
    build()
