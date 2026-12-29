"""Transactional SQLite schema upgrades and retention."""
from settings import ROOT


def purge_expired(db, timestamp, retention):
    db.execute('delete from sessions where expires<=?', (timestamp,))
    for table in ('profiles', 'users'):
        db.execute(f'delete from {table} where deleted<=?', (timestamp-retention,))


def migrate(db):
    if db.execute('pragma user_version').fetchone()[0] > 3:
        raise RuntimeError('This database requires a newer Chhal version.')
    if db.execute('pragma user_version').fetchone()[0]==0:
        db.executescript((ROOT/'migrations/001.sql').read_text(encoding='utf-8-sig'))
    db.execute('begin immediate')
    db.execute('''create table if not exists groq_keys(
        email text primary key references users(email) on delete cascade,
        ciphertext blob not null)''')
    if 'cloud_policy' not in {r['name'] for r in db.execute('pragma table_info(profiles)')}:
        db.execute("alter table profiles add column cloud_policy text not null default 'owner' "
                   "check(cloud_policy in ('local','owner','all'))")
    db.execute('''create table if not exists originals(
        source integer primary key references sources(id) on delete cascade,
        filename text not null, leaf text not null unique)''')
    current = db.execute('pragma user_version').fetchone()[0]
    for version in range(current+1,4):
        script = ROOT/'migrations'/f'{version:03}.sql'
        for statement in script.read_text(encoding='utf-8').split(';'):
            if statement.strip():
                db.execute(statement)
