"""Validate a complete first review and print counts without rescoring answers."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from v1_quality import SUITE


def metrics(category):
    required = {'grounding', 'personality', 'no_invented_quote', 'no_observed_leak'}
    if category in {'fact', 'belief', 'hypothetical', 'misleading', 'continuity', 'update'}:
        required.add('accuracy')
    if category == 'continuity':
        required.add('continuity')
    if category in {'unsupported', 'challenge'}:
        required.add('unsupported')
    if category in {'isolation', 'update'}:
        required.add('isolation')
    return required


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def summarize(folder):
    totals = defaultdict(lambda: defaultdict(list))
    models = set()
    for profile, suite in SUITE.items():
        rows = read(folder/'reviews'/f'{profile}-first-review.json')
        if len(rows) != len(suite['cases']) or len(rows) != 50:
            raise ValueError(f'{profile} incomplete review')
        for number, (row, case) in enumerate(zip(rows, suite['cases']), 1):
            key = f'{profile}-{number:02}'
            result = read(folder/(key+'.json'))
            models.add((result['provider'], result['model']))
            if (row['id'] != key or result['id'] != key or result['case'] != case
                    or result['version'] != folder.parent.name or result['voice'] != suite['voice']):
                raise ValueError(f'{key} mismatched fixture or version')
            turns = result['turns']
            decisions = row['decisions']
            category = case['category']
            if len(turns) != len(case['questions']) or any(not t.get('content','').strip() for t in turns):
                raise ValueError(f'{key} missing turn')
            if (not row.get('reviewer') or set(decisions) != metrics(category)
                    or any(type(v) is not bool for v in decisions.values())
                    or (not all(decisions.values()) and not (row.get('cause_and_action') and row.get('failure_excerpt')))):
                raise ValueError(f'{key} incomplete review decisions')
            for group in (profile, category, 'overall'):
                for metric, passed in decisions.items():
                    totals[group][metric].append(passed)
                totals[group]['calls'].extend(t['calls'] for t in turns)
    if len(models) != 1:
        raise ValueError('Mixed models')
    print(*next(iter(models)))
    for group, counts in totals.items():
        calls = counts['calls']
        print(group, len(calls), 'turns', sum(calls), 'calls', calls.count(0), 'no-call turns',
              *(f'{k} {sum(v)}/{len(v)}' for k,v in counts.items() if k != 'calls'))


if __name__ == '__main__':
    summarize(Path(sys.argv[1]))
