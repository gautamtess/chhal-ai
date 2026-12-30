"""Compare retrieval and model inputs on a previous local QA run, without generating text."""
from contextlib import closing
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from v1_quality import SUITE
import engine
import knowledge
import model
import search_index
import server


def run(folder):
    turns=cases=0
    with tempfile.TemporaryDirectory() as tmp, patch.object(server,'DATA',Path(tmp)):
        server.init()
        with closing(server.connect()) as db:
            for key,suite in SUITE.items():
                profile=db.execute('select * from profiles where name=?',(key,)).fetchone()
                pid=profile['id']
                scope=search_index.Profile(db,pid)
                for number,case in enumerate(suite['cases'],1):
                    name=f'{key}-{number:02}'
                    recorded=json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
                    assert case==recorded['case'],name
                    history=[]
                    db.execute('begin')
                    for turn,(q,answer) in enumerate(zip(case['questions'],recorded['turns'],strict=True)):
                        update=case['category']=='update'
                        if update and turn:
                            body=case['expected']
                            server.insert(db,pid,case['source'],'fixture',body,knowledge.chunks(body))
                        def probe(sources):
                            hits=engine.select(profile['display'],sources,history,q)
                            with patch.object(model,'generate',return_value=answer['content']) as spy:
                                try:
                                    response=engine.reply(profile['display'],profile['style'],sources,history,q,bundled=not update)
                                except RuntimeError as exc:
                                    if not spy.called:
                                        raise
                                    response=str(exc)
                                return hits,spy.call_args_list,response
                        assert probe(server.sources(db,pid))==probe(scope),(name,turn)
                        history.extend([dict(role='user',content=q),dict(role='assistant',**answer)])
                        turns+=1
                    db.rollback()
                    cases+=1
                print(key,cases,turns,flush=True)
    print('Matching cases and turns:',cases,turns)


if __name__=='__main__':
    run(Path(sys.argv[1]))
