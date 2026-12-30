"""Local synthetic workload. Never connects to the user's database."""
import json
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from statistics import median
from time import perf_counter, process_time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server
import knowledge
import engine
import search_index


def measure(count, fn):
    elapsed = []
    for _ in range(count):
        start = perf_counter()
        fn()
        elapsed.append((perf_counter()-start)*1000)
    return round(median(elapsed), 3)


def run():
    cpu = process_time()
    with tempfile.TemporaryDirectory() as tmp, patch.object(server, 'DATA', Path(tmp)):
        result = {'first_init':measure(1,server.init),'restart':measure(3,server.init)}
        with closing(server.connect()) as db, db:
            req = server.Request(db, '')
            req.email = 'load@example.org'
            db.execute('insert into users(email,digest) values(?,?)',(req.email,'fixture'))
            for i in range(100):
                req.save(dict(name=f'test{i}',display='Test'))
            result['discover104'] = measure(25,req.state)
            messages = json.dumps([dict(role='user',content='x'*256),dict(role='assistant',content='y'*512)]*500)
            db.execute('insert into chats(participant,name,messages) values(?,?,?)',(req.email,'Load',messages))
            result['state1000messages'] = measure(25,lambda:json.dumps(req.state()))
            cid=db.execute('select id from chats where participant=?',(req.email,)).fetchone()[0]
            for label,active in [('legacy',None),('navigation',0),('chat',cid)]:
                payload=lambda:json.dumps(req.state(active))
                result[label+'_bytes']=len(payload().encode())
                result[label+'_ms']=measure(10,payload)
            result['lookup'] = measure(100,lambda:req.one('select id from profiles where name=?','test99'))
            pid = req.one("select id from profiles where name='jobs'")['id']
            passages = [dict(id=s['id'],title=s['name'],text=c) for s in server.sources(db,pid) for c in s['chunks']]
            result['retrieve'] = measure(10,lambda:knowledge.retrieve('What did Bill Hewlett teach you?',passages))
            scoped=search_index.Profile(db,pid)
            result['indexed_ms']=measure(10,lambda:engine.select('Steve Jobs',scoped,[],'What did Bill Hewlett teach you?'))
            text = 'Wind and rain carried the seeds across the river into the orchard. '*1000
            result['extract_chunk'] = measure(10,lambda:knowledge.chunks(knowledge.extract_file('notes.txt',text.encode())))
        result['cpu_ms'] = round(process_time()*1000-cpu*1000,2)
        print(json.dumps(result))


if __name__ == '__main__':
    run()
