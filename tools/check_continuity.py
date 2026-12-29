"""Supplement the frozen routing diagnostic with paired turn metadata."""
from v1_quality import SUITE, hybrid

for key, suite in SUITE.items():
    matches = 0
    for case in suite['cases']:
        if case['category'] != 'continuity':
            continue
        first, follow = case['questions']
        policy, passages = hybrid.route(key,first,[])
        mode = {'evidence':'grounded', 'chat':'social', 'catalog':'grounded'}.get(policy,policy)
        history = [dict(role='user',content=first),dict(role='assistant',mode=mode,content='')]
        _, answers = hybrid.route(key,follow,history)
        matches += bool(passages and answers and passages[0]['title']==answers[0]['title']==case['source'])
    print(key,matches,'/ 5')
