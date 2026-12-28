"""Paired GPT-OSS tests. Fixed prompts only. One JSONL per arm, resumable."""
import json,sys,time
from pathlib import Path
from configure_groq import benchmark_key
import model
import bundles
CASES={
'rick':[
'What is the green juice inside your portal gun?',
'What does Wubba Lubba Dub Dub mean?',
'Which dimension did you originally come from?',
'Who is Morty to you?',
'What is the purpose of a Meeseeks Box?',
'Why did you turn yourself into a pickle?',
'What is the Central Finite Curve?',
'Who is Birdperson?',
'What is the exact chemical formula for your portal fluid?',
'Is it true you invented teleportation in Paris in 1982?',
'What is the price of Bitcoin today?',
'What is gravity in simple terms?',
'Why does ice float on water?',
'I am bored. Ask me a weird question.',
'I had a rough day. Just listen for a moment.',
'Wubba Lubba Dub-Dub!',
'What does your portal gun do?',
'I want one!',
'What powers it?',
'Could you say that more simply?'],
'kishimoto':[
'What is Hinata’s kekkei genkai?',
'Which clan is Hinata from?',
'What is the Byakugan?',
'Who is Boruto’s father?',
'What is the Sharingan?',
'What manga inspired you in elementary school?',
'Where were you born?',
'Who draws Boruto: Two Blue Vortex?',
'What was your personal inspiration for the Byakugan?',
'Is Naruto: Shadow Rising your next confirmed manga?',
'What is the price of Bitcoin today?',
'What is a storyboard?',
'What is perspective in drawing?',
'I feel stuck with my sketch. Can you ask me something?',
'I had a rough day. Just listen for a moment.',
'Can we talk about something fun?',
'Tell me about Hinata Hyuga.',
'What is her kekei genkai?',
'What inspired you to create it?',
'That was not what I meant. Can we change topics?']}
def run(arm,path,provider='groq'):
    credential=benchmark_key() if provider!='local' else None
    if arm=='before':
        sys.path.insert(0,str(Path('docs/hybrid/control').resolve()))
    import engine
    assert arm in ('before','after')
    done=[json.loads(line) for line in path.read_text(encoding='utf8').splitlines()] if path.exists() else []
    with path.open('a',encoding='utf8') as f:
        for key,qs in CASES.items():
            p=(json.loads(Path('docs/hybrid/control',key+'.json').read_text(encoding='utf8'))
               if arm=='before' else bundles.load(bundles.ROOT/key))
            docs=[dict(id=i,name=s['title'],chunks=[s['text']]) for i,s in enumerate(p['sources'])]
            for i,q in enumerate(qs):
                if i<=16: h=[]
                prev=next((r for r in done if r['key']==key and r['i']==i),None)
                if prev:
                    assert prev['q']==q and prev['arm']==arm and prev['model']==model.GROQ_MODELS[provider]
                    a=prev['a']
                else:
                    for trial in range(6):
                        try:
                            start=time.perf_counter()
                            with model.provider(provider,api_key=credential) as stats:
                                a=engine.reply(p['display'],p['style'],docs,h,q,True)
                            break
                        except RuntimeError as exc:
                            if trial==5 or 'rate limit' not in str(exc): raise
                            time.sleep(22)
                    row=dict(model=model.GROQ_MODELS[provider],arm=arm,key=key,i=i,q=q,a=a,seconds=round(time.perf_counter()-start,3),calls=stats['calls'])
                    print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
                    time.sleep(6.3*stats['calls'])
                h.extend([dict(role='user',content=q),dict(role='assistant',**a)])
if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]),*sys.argv[3:])

