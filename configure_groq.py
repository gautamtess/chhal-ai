"""Interactive setup. No secret in shell history, process arguments or logs."""
from getpass import getpass
from pathlib import Path

def configure():
    path=Path(__file__).with_name('.env')
    if path.exists():
        raise SystemExit('An .env file exists. Edit its GROQ_API_KEY setting manually to avoid overwriting other settings.')
    print('Use a Groq Free plan key only. It will be saved in the Git-ignored local .env file.')
    key=getpass('Paste key (hidden) and press Enter: ').strip()
    if not key.startswith('gsk_') or not key.isascii() or not key.isprintable() or ' ' in key:
        raise SystemExit('Unexpected key format. No file created.')
    with path.open('x',encoding='utf-8') as out:
        out.write('GROQ_API_KEY='+key+'\n')
    print('Saved. Refresh Chhal AI and open a new sample chat.')

if __name__=='__main__':
    configure()
