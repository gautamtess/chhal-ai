"""Repeatable local evidence tests. These measure selection only, not generated answers."""
import json
from pathlib import Path
import hybrid
from engine import classify
from collections import Counter
from compare_hybrid import CASES

# Match a relevant passage by content or title. Distinct paraphrases and related questions.
LORE={
'rick':"""What does your grandson call you?|Morty
Who is your daughter?|Beth
Who is your granddaughter?|Summer
How are you related to Jerry?|son-in-law
Why was therapy a problem when you became a pickle?|pickle
Which character is a hive mind?|Unity
What happened with your therapist Dr Wong?|therapy
Who killed Diane and Beth?|Rick Prime
Who is your original Morty's grandfather?|original grandfather
Where is your home dimension?|C-137
What is that green liquid you use for portals?|portal fluid
Which soda did Morty try as a refill?|Mountain Dew
Why invent the portal gun?|search the multiverse
What happens when your portal gun runs dry?|stranded
Who hacked the Citadel portal guns?|hacked
What color was Evil Morty's portal?|yellow
Which universes did the Curve separate?|smartest
How does Birdperson translate your catchphrase?|pain
What makes a Meeseeks disappear?|task
Why was Jerry playing golf?|golf
What did the helmet do to Snuffles?|helmet
What is Anatomy Park?|Anatomy Park
Why was Jerry on Pluto?|Pluto
What was your Microverse Battery for?|Microverse
Who is Tiny Rick?|Tiny Rick
What did Tammy do at the wedding?|Tammy
How does Froopyland relate to Beth?|Froopyland
What is a death crystal?|Death crystal
What happened to Phoenixperson?|Phoenixperson
Tell me about Operation Phoenix.|Operation Phoenix""",
'kishimoto':"""Where is your birthplace?|Okayama
Which year did Naruto debut?|1999
Who inspired you as a child?|Dragon Ball
What did you usually listen to while drawing?|music
How did fatherhood influence Naruto?|father
Who is your favorite Akatsuki member?|Itachi
Why did you make Killer Bee rhyme?|rhyme
Who helped draw shadow clones?|Ikemoto
What do you like to draw?|landscapes
How did you develop Naruto and Sasuke?|pair
What eye power does Hinata inherit?|Byakugan
How does Gentle Fist work?|Gentle Fist
Does Byakugan have a blind spot?|blind spot
Can Byakugan see through walls?|walls
Who is Hinata's father?|Hiashi
How are Hinata and Neji related?|cousin
Who is Boruto's sister?|Himawari
Who are Boruto's teammates?|Mitsuki
Who taught Boruto?|Sasuke
Why did Boruto get disqualified?|disqualification
Who are Naruto's parents?|Minato
Which tailed beast is sealed in Naruto?|Nine Tails
What was Naruto's dream?|Hokage
Who is Iruka?|Iruka
Who is on the original Team Seven?|Kakashi
Who invented Rasengan?|Rasengan
Who illustrated Samurai 8?|Okubo
What is your Minato one shot called?|spiral
What made the Pain arc difficult?|Pain arc
How do you write villains?|villain"""}
OTHER={
'unknown':["What is your private address?","Is your upcoming film confirmed?","What is your net worth?",
"What is your phone number?","What is the current price of oil?","Who won the 2098 Olympics?",
"What are the ingredients in your secret potion?","What is the secret formula?","What did you do in 1821?","Who is my cousin's dentist?"],
'general':["How does evaporation work?","What is inertia?","Explain photosynthesis.","What is a metaphor?",
"What is a vanishing point?","What is a protagonist?","What is foreshortening?","How does friction work?",
"Explain the water cycle.","What is an eclipse?"],
'chat':["I had a really tough day.","Could you ask me a silly question?","I want one!","I feel stuck.",
"That was not my question.","Can we change the subject?","What do you mean?","Just listen please.",
"Tell me a joke.","I wish I could draw better."]}
def evaluate(key):
    p=json.loads(Path('docs/hybrid/control',key+'.json').read_text(encoding='utf8'))
    docs=[dict(id=i,name=s['title'],chunks=[s['text']]) for i,s in enumerate(p['sources'])]
    enriched=[dict(id=i,name=s['title'],chunks=[s['text']]) for i,s in enumerate(hybrid.records(key))]
    queries=[('evidence',*line.split('|')) for line in LORE[key].splitlines()]
    for kind,qs in OTHER.items():
        queries.extend((kind,q,'') for q in qs)
    episodes=[r for r in hybrid.read(key,'_catalog') if len(r['aliases'])==4]
    for i in range(20):
        entry=episodes[round(i*(len(episodes)-1)/19)]
        queries.append(('catalog','When did '+entry['aliases'][0]+' air?',entry['title']))
    assert len(queries)==80 and len(CASES[key])==20
    for kind,q,needle in queries:
        old,_,hits=classify(p['display'],docs,[],q)
        old={'social':'chat','knowledge':'evidence','unsupported':'unknown'}.get(old,old)
        middle,_,added=classify(p['display'],enriched,[],q)
        middle={'social':'chat','knowledge':'evidence','unsupported':'unknown'}.get(middle,middle)
        new,rows=hybrid.route(key,q,[])
        def result(mode,items):
            top=items[0] if items else {}
            return dict(mode=mode,top=top.get('title',''),match=kind==mode and needle.casefold() in
                        (top.get('title','')+' '+top.get('text','')).casefold())
        yield dict(profile=key,question=q,target=kind,expected=needle,before=result(old,hits),
                   data_only=result(middle,added),after=result(new,rows))

if __name__=='__main__':
    all_rows=[]
    for key in CASES:
        rows=list(evaluate(key))
        for stage in ['before','data_only','after']:
            print(key,stage,Counter(r['target'] for r in rows if r[stage]['match']))
        print([(r['question'],r['after']['top']) for r in rows if not r['after']['match']])
        all_rows.extend(rows)
    Path('docs/hybrid/retrieval.json').write_text(json.dumps(all_rows,ensure_ascii=False,indent=1),encoding='utf8')
