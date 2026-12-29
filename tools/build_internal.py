"""Build a deterministic internal source package from a strict file allowlist."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FILES = """LICENSE README.md Setup.cmd Start-Chhal.cmd requirements.txt
bundles.py engine.py fetch_model.py hybrid.py inference.mjs intents.py key_store.py
knowledge.py model.py server.py settings.py storage.py video_ingest.py
migrations/001.sql migrations/002.sql tools/setup_speech.py
dependencies/package.json dependencies/package-lock.json
public/app.js public/index.html public/mark.svg public/style.css public/view.js public/portraits/credits.html
docs/backend.md docs/Walkthrough.md docs/KNOWLEDGE.md docs/Production.md docs/V1-quality.md
docs/V1-quality-results.md docs/Production-goals.txt docs/Release.md""".split()


def build():
    files = FILES.copy()
    for name in ('jobs','gandhi','rick','kishimoto'):
        files.append(f'public/portraits/{name}.svg')
        for part in ('profile','knowledge','catalog','behaviour'):
            files.append(f'personalities/{name}/{part}.json')
    dest = ROOT/'runtime'/'Chhal-V1-internal-candidate.zip'
    dest.parent.mkdir(exist_ok=True)
    temp = dest.with_suffix('.tmp')
    with ZipFile(temp,'w') as archive:
        for name in sorted(files):
            path = ROOT/name
            if path.resolve() != path:
                raise ValueError('Unexpected link in release inputs')
            content = path.read_bytes()
            if name == 'README.md':
                content = b'# Chhal AI V1 internal candidate\n\nOpen [installation and rollback instructions](docs/Release.md) before setup.\n'
            archive.writestr(ZipInfo(name),content,compress_type=ZIP_DEFLATED)
    temp.replace(dest)
    print(dest,sha256(dest.read_bytes()).hexdigest())


if __name__=='__main__':
    build()
