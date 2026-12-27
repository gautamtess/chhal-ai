"""Create a comparison from paired, sample-only HTTP measurements."""
import argparse
import html
import json
import statistics
from pathlib import Path

NAMES={'curie':'Marie Curie','lincoln':'Abraham Lincoln','twain':'Mark Twain'}
CASES=('greeting','thanks','fact','unsupported')

def load(path,provider):
    rows={}
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        r=json.loads(line)
        key=(r['profile'],r['case'])
        if key in rows or r['answer']['provider']!=provider:
            raise ValueError('Unexpected or duplicate result')
        rows[key]=r
    if set(rows)!={(p,c) for p in NAMES for c in CASES}:
        raise ValueError('Incomplete sample run')
    return rows

def cell(text):
    return html.escape(text).replace('|','&#124;').replace('\n',' ')

def report(local,groq=None):
    runs={'Local Qwen':load(local,'local')}
    if groq:
        runs['Groq GPT-OSS 20B']=load(groq,'groq')
    lines=['# Prototype provider comparison','',
        'Each profile has its own chat. Each run uses a fresh temporary database. Times are measured across the whole HTTP send operation including retrieval, queueing, retries and SQLite persistence. The first local request includes worker startup. Pacing between requests is excluded.',
        '', 'Medians include only turns that called a model. Each case was run once. A source excerpt is a fallback, even if its facts match. These checks cannot score humor or naturalness.','',
        '| Profile | Provider | Greeting | Thanks | Factual | Median | Checks passed |',
        '|---|---|---:|---:|---:|---:|---:|']
    for p,name in NAMES.items():
        for title,rows in runs.items():
            turns=[rows[p,c] for c in CASES]
            times=[x['elapsed'] for x in turns if x['answer']['calls']]
            values=[f"{x['elapsed']:.2f}s" if x['answer']['calls'] else 'No call' for x in turns[:3]]
            median=f'{statistics.median(times):.2f}s' if times else 'No calls'
            lines.append('| '+' | '.join([name,title,*values,median,str(sum(bool(x['passed']) for x in turns))+'/4'])+' |')
    lines+=['','Checks cover social routing, echo avoidance, basic gratitude wording, cited key facts and refusal to supply a live Bitcoin price. The last case exercises the app’s guard without calling a model. Read each answer for accuracy and style.','']
    for p,name in NAMES.items():
        lines+=['## '+name,'']
        for c in CASES:
            question=runs['Local Qwen'][p,c]['question']
            lines+=['**'+cell(question)+'**','']
            for title,rows in runs.items():
                row=rows[p,c]
                if row['question']!=question:
                    raise ValueError('Mismatched prompts')
                a=row['answer']
                status='Pass' if row['passed'] else 'Review'
                lines+=[f"- {title} · {status} · {a['mode']} · Model calls {a['calls']} · {cell(a['content'])}"]
            lines.append('')
    return '\n'.join(lines)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('local')
    arg.add_argument('output')
    arg.add_argument('--groq')
    a=arg.parse_args()
    Path(a.output).write_text(report(a.local,a.groq),encoding='utf-8')

