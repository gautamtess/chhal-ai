"""SQLite-backed lexical retrieval for a single, already-authorized profile.

Postings preserve the tokenizer, scores and source order used by knowledge.retrieve.
Each term maps to (passage, occurrences, passage length). Small compressed buckets
avoid a SQLite row per word. Bucket collisions are resolved with the actual term.
"""
from collections import Counter, defaultdict
from contextlib import contextmanager
from itertools import groupby
import heapq
import json
import math
import re
import zlib

import knowledge
import video_ingest


VERSION = 1  # Increment for changes to terms, safety filtering or the index format.
PAGE = 64
BATCH = 2048
MEDIA = re.compile(r'(?i)\b(?:video|interview|recording|youtube|transcript)\b')


def install(db):
    """Backfill existing databases once, within the caller's startup transaction."""
    db.execute('''CREATE TABLE IF NOT EXISTS search_sources(
        source INTEGER PRIMARY KEY REFERENCES sources(id) ON DELETE CASCADE,
        profile INTEGER NOT NULL, version INTEGER NOT NULL, plain INTEGER NOT NULL)''')
    db.execute('CREATE INDEX IF NOT EXISTS search_profiles ON search_sources(profile)')
    db.execute('''CREATE TABLE IF NOT EXISTS search_pages(
        source INTEGER REFERENCES search_sources(source) ON DELETE CASCADE,
        page INTEGER, passages BLOB NOT NULL, PRIMARY KEY(source,page)) WITHOUT ROWID''')
    db.execute('''CREATE TABLE IF NOT EXISTS search_postings(
        profile INTEGER, bucket INTEGER,
        source INTEGER REFERENCES search_sources(source) ON DELETE CASCADE,
        batch INTEGER, data BLOB NOT NULL,
        PRIMARY KEY(profile,bucket,source,batch)) WITHOUT ROWID''')
    db.execute('CREATE INDEX IF NOT EXISTS search_post_source ON search_postings(source)')
    db.execute('''CREATE TABLE IF NOT EXISTS search_speech(
        profile INTEGER, body TEXT, source INTEGER REFERENCES search_sources(source) ON DELETE CASCADE,
        part INTEGER, stamp TEXT NOT NULL, canonical INTEGER NOT NULL,
        PRIMARY KEY(source,part)) WITHOUT ROWID''')
    db.execute('CREATE INDEX IF NOT EXISTS search_speech_body ON search_speech(profile,body)')
    db.execute('CREATE INDEX IF NOT EXISTS search_speech_status ON search_speech(profile,canonical)')
    # Keep the earliest surviving reference as the one scored passage.
    db.execute('''CREATE TRIGGER IF NOT EXISTS search_promote AFTER DELETE ON search_speech
        WHEN OLD.canonical=1 BEGIN
        UPDATE search_speech SET canonical=1 WHERE (source,part)=(
            SELECT source,part FROM search_speech WHERE profile=OLD.profile AND body=OLD.body
            ORDER BY source,part LIMIT 1);
        END''')
    db.execute('DELETE FROM search_sources WHERE version<>?',(VERSION,))
    missing=db.execute('''SELECT s.id,s.profile FROM sources s LEFT JOIN search_sources i
                          ON i.source=s.id WHERE i.source IS NULL ORDER BY s.id''').fetchall()
    for source,pid in missing:
        chunks=json.loads(db.execute('SELECT chunks FROM sources WHERE id=?',(source,)).fetchone()[0])
        add(db,pid,source,chunks)


def _bucket(word):
    return zlib.crc32(word.encode('utf8')) % 256


def _pack(value):
    return zlib.compress(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode('utf8'),1)


def prepare(chunks):
    """Tokenize before the upload's write transaction, one batch at a time."""
    pages,postings,speech=[],[],[]
    plain=0
    for base in range(0,len(chunks),BATCH):
        buckets=defaultdict(dict)
        for start in range(base,min(base+BATCH,len(chunks)),PAGE):
            rows=[]
            for part,chunk in enumerate(chunks[start:start+PAGE],start+1):
                if knowledge.unsafe(chunk):
                    continue
                rows.append((part,chunk))
                stamp=video_ingest.TIMECODE.match(chunk)
                if stamp:
                    chunk=chunk[stamp.end():]
                    speech.append((chunk,part,stamp[0].strip()))
                else:
                    plain+=1
                counts=Counter(knowledge.terms(chunk))
                size=counts.total()
                for word,count in counts.items():
                    buckets[_bucket(word)].setdefault(word,[]).append((part,count,size))
            if rows:
                pages.append((start//PAGE,_pack(rows)))
        for bucket,items in buckets.items():
            postings.append((bucket,base,_pack(items)))
    return plain,pages,postings,speech


def add(db,pid,source,chunks,prepared=None):
    """The source and its postings commit or roll back together."""
    plain,pages,postings,speech=prepared if prepared is not None else prepare(chunks)
    inserted=db.execute('''INSERT INTO search_sources(source,profile,version,plain)
                  SELECT id,profile,?,? FROM sources WHERE id=? AND profile=?''',
               (VERSION,plain,source,pid))
    if inserted.rowcount!=1:
        raise ValueError('Source unavailable in this profile.')
    db.executemany('INSERT INTO search_pages VALUES(?,?,?)',
                   ((source,page,data) for page,data in pages))
    db.executemany('INSERT INTO search_postings VALUES(?,?,?,?,?)',
                   ((pid,bucket,source,base,data) for bucket,base,data in postings))
    db.executemany('''INSERT INTO search_speech VALUES(?,?,?,?,?,NOT EXISTS(
                      SELECT 1 FROM search_speech WHERE profile=? AND body=?))''',
                   ((pid,body,source,part,stamp,pid,body) for body,part,stamp in speech))


def _pages(db,pid):
    rows=db.execute('''SELECT p.source,p.passages FROM search_sources i
                       JOIN search_pages p ON i.source=p.source
                       WHERE i.profile=? ORDER BY i.source,p.page''',(pid,))
    for source,data in rows:
        for part,text in json.loads(zlib.decompress(data)):
            yield source,part,text


def ready(db,pid):
    # knowledge.ready stops as soon as the vocabulary threshold is met.
    return knowledge.ready(dict(text=text) for _,_,text in _pages(db,pid))


class Profile:
    """Short read snapshots only. Never keep a DB transaction open during inference."""
    def __init__(self,db,pid):
        self.db=db
        self.pid=pid
        self.revision=self._revision()

    def _revision(self):
        row=self.db.execute('SELECT revision FROM profiles WHERE id=? AND deleted IS NULL',(self.pid,)).fetchone()
        if not row:
            raise RuntimeError('Profile unavailable.')
        return row[0]

    @contextmanager
    def _read(self):
        own=not self.db.in_transaction
        if own:
            self.db.execute('BEGIN')
        try:
            if self.revision!=self._revision():
                raise RuntimeError('Profile changed. Refresh and retry.')
            yield
        finally:
            if own:
                self.db.rollback()

    def __iter__(self):
        # Compatibility with callers that inspect the original source records.
        rows=self.db.execute('''SELECT id,name,body,provenance,chunks FROM sources
                                WHERE profile=? ORDER BY id''',(self.pid,))
        for sid,name,body,origin,chunks in rows:
            yield dict(id=sid,name=name,text=body,provenance=origin,chunks=json.loads(chunks))

    def snippets(self):
        """Return the same bounded style samples without loading whole documents."""
        with self._read():
            snippets=[]
            length=0
            for _,_,chunk in _pages(self.db,self.pid):
                snippets.append(chunk)
                length+=len(chunk)+1
                if length>=1400:
                    break
            n=self._spoken_count()
            if n:
                spoken=[self.db.execute('''SELECT body FROM search_speech WHERE profile=?
                                           AND canonical=1 ORDER BY source,part
                                           LIMIT 1 OFFSET ?''',(self.pid,at)).fetchone()[0][:360]
                        for at in (n//2,n*3//4)]
                snippets=spoken+snippets
            return snippets

    def _spoken_count(self):
        return self.db.execute('SELECT count(*) FROM search_speech WHERE profile=? AND canonical=1',
                               (self.pid,)).fetchone()[0]

    def _doc(self,source,part):
        name,data=self.db.execute('''SELECT s.name,p.passages FROM search_pages p
                                     JOIN sources s ON s.id=p.source WHERE s.profile=?
                                     AND s.id=? AND p.page=?''',(self.pid,source,(part-1)//PAGE)).fetchone()
        chunk=dict(json.loads(zlib.decompress(data)))[part]
        doc=dict(id=source,part=part,title=name,text=chunk)
        stamp=video_ingest.TIMECODE.match(chunk)
        if stamp:
            doc['text']=chunk[stamp.end():]
            doc['refs']=[]
            for title,origin,marker in self.db.execute('''SELECT s.name,s.provenance,v.stamp
                    FROM search_speech v JOIN sources s ON s.id=v.source
                    WHERE v.profile=? AND v.body=? ORDER BY v.source,v.part''',(self.pid,doc['text'])):
                label=title+' · '+marker
                try:
                    code=video_ingest.youtube_id(origin.split(' · ')[0])
                except ValueError:
                    code=None
                if code:
                    h,m,s=map(int,marker[1:-1].split(':'))
                    label+=f' · https://www.youtube.com/watch?v={code}&t={h*3600+m*60+s}s'
                doc['refs'].append(label)
        return doc

    def find(self,title,text):
        """Editorial aliases can select an exact existing sample passage only."""
        with self._read():
            rows=self.db.execute('''SELECT p.source,p.passages FROM search_pages p
                JOIN sources s ON s.id=p.source WHERE s.profile=? AND s.name=?
                ORDER BY p.source,p.page''',(self.pid,title))
            for source,data in rows:
                for part,chunk in json.loads(zlib.decompress(data)):
                    if text==chunk:
                        return self._doc(source,part)

    def select(self,question,selector):
        with self._read():
            spoken=self._spoken_count()
            media_only=spoken and MEDIA.search(question)
            total=spoken
            if not media_only:
                total+=self.db.execute('SELECT coalesce(sum(plain),0) FROM search_sources WHERE profile=?',
                                       (self.pid,)).fetchone()[0]
            if not total:
                return []
            # Repeated transcript bodies count once for scoring but cite all origins.
            voice=set()
            duplicates=set()
            if spoken:
                question=MEDIA.sub('',question)
                target=voice if media_only else duplicates
                target.update((sid,part) for sid,part in self.db.execute(
                    'SELECT source,part FROM search_speech WHERE profile=? AND canonical=?',
                    (self.pid,int(bool(media_only)))))

            def first():
                for source,part,_ in _pages(self.db,self.pid):
                    if not media_only or (source,part) in voice:
                        return [self._doc(source,part)]
                return []

            def search(query):
                return self._rank(query,total,voice,duplicates)

            return selector(question,first,search)

    def _rank(self,query,total,voice,duplicates):
        wanted=set(knowledge.terms(query))
        if not wanted:
            return []
        buckets=sorted({_bucket(w) for w in wanted})
        marks=','.join('?' for _ in buckets)
        def matching():
            rows=self.db.execute(f'''SELECT source,batch,data FROM search_postings
                    WHERE profile=? AND bucket IN ({marks}) ORDER BY source,batch''',(self.pid,*buckets))
            for source,base,data in rows:
                items=json.loads(zlib.decompress(data))
                for word in wanted.intersection(items):
                    hits=[(part,n,length) for part,n,length in items[word]
                          if (not voice or (source,part) in voice) and (source,part) not in duplicates]
                    if hits:
                        yield source,base,word,hits
        # Keep small matches in memory. For broad queries stream a second pass.
        freq=Counter()
        matches=[]
        count=0
        for source,base,word,hits in matching():
            freq[word]+=len(hits)
            count+=len(hits)
            if count<=32768:
                matches.append((source,base,word,hits))
        if count>32768:
            matches=matching()
        weights={w:1+math.log((1+total)/(1+freq[w])) for w in wanted}
        denominator=sum(weights.values())
        top=[]
        for (source,_),batch in groupby(matches,key=lambda row:row[:2]):
            scores=defaultdict(float)
            for _,_,word,hits in batch:
                for part,n,length in hits:
                    scores[part]+=weights[word]*(.87+.13*n/(n+length/35))
            for part,score in scores.items():
                entry=(round(score/denominator,5),-source,-part)
                if len(top)<4:
                    heapq.heappush(top,entry)
                else:
                    heapq.heappushpop(top,entry)
        return [dict(self._doc(-source,-part),score=score) for score,source,part in sorted(top,reverse=True)]
