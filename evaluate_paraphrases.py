"""Paraphrase check after tuning. Mark against expected top passage text."""
import json
from pathlib import Path
from engine import classify
import hybrid
questions={
'rick':[
('Which device lets the family get chores done in their sleep?', 'somnambulator'),
('Who rules the sea and controls the cops?', 'Nimbus'),
('Why did you want to reach Valhalla?', 'harvest energy'),
('Who was Zeep Xanflorp?', 'smaller universe'),
('Where could you leave a spare Jerry for the day?', 'daycare'),
('Did that remote actually take Morty back in time?', 'rewinding time'),
('Who let Mr Frundles loose?', 'other Jerry'),
('Why would Jerry curl himself into a ball?', 'pill bug'),
('Can you name the guy who can control the police?', 'Nimbus'),
('Which family member tried putting Mountain Dew in your equipment?', 'Morty used')],
'kishimoto':[
('Which ninja won the worldwide popularity poll?', 'NARUTOP99'),
('Why did you bring back dead characters in the war?', 'Reanimation'),
('Who leads the team that Neji is on?', 'Might Guy'),
('Which technique gives Neji sixty-four palm strikes?', 'Sixty-Four Palms'),
('What did Hachimaru hope to become?', 'samurai'),
('Who gave his life to avoid conflict with the Hidden Cloud?', 'Hizashi'),
('What advantage did you see in digital manga distribution?', 'local stores'),
('Who supervised the first Boruto volume?', 'supervisor'),
('Which school of fighting targets chakra pathways?', 'Gentle Fist'),
('What did you call the short story about the Fourth Hokage?', 'Spiral')]}
def run():
    results=[]
    for key,queries in questions.items():
        base=json.loads(Path('docs/hybrid/control',key+'.json').read_text(encoding='utf8'))
        docs=[dict(id=i,name=r['title'],chunks=[r['text']]) for i,r in enumerate(base['sources'])]
        expanded=[dict(id=i,name=r['title'],chunks=[r['text']]) for i,r in enumerate(hybrid.records(key))]
        for q,phrase in queries:
            row=dict(profile=key,q=q,expected=phrase)
            for label,hits in [('before',classify(base['display'],docs,[],q)[2]),
                               ('data_only',classify(base['display'],expanded,[],q)[2]),
                               ('after',hybrid.route(key,q,[])[1])]:
                row[label]=dict(hit=bool(hits and phrase.lower() in hits[0]['text'].lower()),
                                top=hits[0]['title'] if hits else '')
            results.append(row)
    for key in questions:
        print(key,[sum(r[label]['hit'] for r in results if r['profile']==key) for label in ('before','data_only','after')])
        print([(r['q'],r['after']['top']) for r in results if r['profile']==key and not r['after']['hit']])
    Path('docs/hybrid/paraphrases.json').write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':run()
