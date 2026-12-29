"""Summarize a V1 evaluation run without issuing model calls or grading output."""
from collections import Counter
from pathlib import Path
from statistics import median
import argparse
import json

from v1_quality import ROOT, SUITE, fingerprint


def progress(folder):
    for name, suite in SUITE.items():
        elapsed, first, calls, modes = [], [], 0, Counter()
        for index, case in enumerate(suite['cases'],1):
            path = folder/f'{name}-{index:02}.json'
            if not path.exists():
                continue
            row = json.loads(path.read_text(encoding='utf8'))
            if row['case'] != case or row['version'] != folder.parent.name or len(row['turns']) != len(case['questions']):
                raise ValueError('Mismatched benchmark record '+path.name)
            elapsed.append(sum(t['seconds'] for t in row['turns']))
            for turn in row['turns']:
                modes[turn['mode']] += 1
                calls += turn.get('calls',0)
                if turn.get('firstTokenMs') is not None:
                    first.append(turn['firstTokenMs'])
        print(name,len(elapsed),'/ 50 cases,',calls,'model calls, median case seconds',
              round(median(elapsed),2) if elapsed else 'pending',
              'median worker first token ms',median(first) if first else 'pending',dict(modes))
    if (folder/'errors.log').exists():
        print('Inspect errors.log for interrupted cases.')
    print('Completion only. Manual quality scoring required.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',nargs='?',type=Path)
    args=parser.parse_args()
    folder=args.folder or ROOT/'data'/'benchmarks'/fingerprint('local')/'local-1'
    if not folder.is_dir():
        parser.error('No matching run directory')
    print(folder)
    progress(folder)
