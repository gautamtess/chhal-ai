"""Run fixed public fixtures through Chhal's actual engine, outside the user database."""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import os
import json
from pathlib import Path
import sys
from time import perf_counter, sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import bundles
import engine
import hybrid
import knowledge
import model

FIXTURE = Path(__file__).with_name('v1_cases.json')
SUITE = json.loads(FIXTURE.read_text(encoding='utf8'))


def fingerprint(provider):
    digest = sha256()
    files = [FIXTURE, Path(__file__), ROOT/'inference.mjs', ROOT/'docs/V1-quality.md']
    files.extend(sorted(ROOT.glob('*.py')))
    files.extend(sorted(bundles.ROOT.glob('*/*.json')))
    for path in files:
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    if provider == 'local':
        # Keep results from different installed inference runtimes separate.
        for package in ('node-llama-cpp','@node-llama-cpp/win-x64'):
            installed=ROOT/'runtime'/'node_modules'/package/'package.json'
            digest.update(installed.read_bytes())
        path = Path(os.environ.get('CHHAL_MODEL') or ROOT/'runtime/model.gguf')
        with (ROOT/path).open('rb') as stream:
            digest.update(file_digest(stream, 'sha256').digest())
    return digest.hexdigest()[:16]


def diagnostic(key, display, docs, history, q, case, turn):
    if case['category'] == 'update':
        mode, _, hits = engine.classify(display, docs, history, q)
        target = 'knowledge' if turn else 'unsupported'
    else:
        mode, hits = hybrid.route(key, q, history)
        target = 'chat' if case['category'] == 'social' else 'unknown'
    title = hits[0]['title'] if hits else ''
    if 'source' in case and (turn or case['category'] != 'update'):
        ok = title == case['source']
    else:
        ok = mode == target
    return dict(mode=mode, top=title, match=ok)


def evaluate(profile, case, provider, api_key=None):
    key, display = profile['name'], profile['display']
    docs = [dict(id=i, name=row['title'], chunks=knowledge.chunks(row['text']))
            for i, row in enumerate(profile['sources'])]
    update = case['category'] == 'update'
    history, turns = [], []
    for turn, q in enumerate(case['questions']):
        if update and turn:
            docs.append(dict(id=len(docs), name=case['source'], chunks=knowledge.chunks(case['expected'])))
        start = perf_counter()
        if provider == 'retrieval':
            result = diagnostic(key, display, docs, history, q, case, turn)
        else:
            with model.provider(provider, api_key=api_key) as stats:
                result = engine.reply(display, profile['style'], docs, history, q, bundled=not update)
                result['calls'] = stats['calls']
                result['firstTokenMs'] = stats.get('firstTokenMs')
        result['seconds'] = round(perf_counter()-start, 4)
        turns.append(result)
        history.append(dict(role='user', content=q))
        if provider != 'retrieval':
            history.append(dict(role='assistant', **result))
            if provider in model.GROQ_MODELS and result['calls']:
                sleep(6.5 * result['calls'])
    return turns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('provider', choices=['retrieval', 'local', *model.GROQ_MODELS])
    parser.add_argument('--profile', choices=SUITE)
    parser.add_argument('--limit', type=int, help='Maximum new cases to execute')
    parser.add_argument('--run', type=int, default=1)
    parser.add_argument('--share-samples', action='store_true')
    args = parser.parse_args()
    api_key = None
    if args.provider in model.GROQ_MODELS:
        if not args.share_samples:
            parser.error('Cloud runs require --share-samples and account sign-in.')
        from configure_groq import benchmark_key
        api_key = benchmark_key()
    version = fingerprint(args.provider)
    folder = ROOT/'data'/'benchmarks'/version/f'{args.provider}-{args.run}'
    folder.mkdir(parents=True, exist_ok=True)
    print(folder, flush=True)
    new = 0
    for key, suite in SUITE.items():
        if args.profile and args.profile != key:
            continue
        profile = bundles.load(bundles.ROOT/key)
        complete, failures, calls = 0, [], 0
        for index, case in enumerate(suite['cases'], 1):
            name = f'{key}-{index:02}'
            path = folder/(name+'.json')
            if path.exists():
                turns = json.loads(path.read_text(encoding='utf8'))['turns']
            else:
                if args.limit is not None and new >= args.limit:
                    continue
                try:
                    turns = evaluate(profile, case, args.provider, api_key)
                except Exception as exc:
                    with (folder/'errors.log').open('a', encoding='utf8') as log:
                        print(name, type(exc).__name__, file=log)
                    raise SystemExit(f'{name}: {type(exc).__name__}. Run interrupted. Retry to resume.') from None
                row = dict(id=name, version=version, provider=args.provider,
                           model=model.GROQ_MODELS.get(args.provider, args.provider),
                           voice=suite['voice'], case=case, turns=turns)
                tmp = path.with_suffix('.tmp')
                tmp.write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding='utf8')
                tmp.replace(path)
                new += 1
            complete += 1
            calls += sum(t.get('calls', 0) for t in turns)
            if args.provider == 'retrieval' and not all(t['match'] for t in turns):
                failures.append(name)
        print(key, 'completed', complete, 'model calls', calls, flush=True)
        if args.provider == 'retrieval':
            print('routing matches', complete-len(failures), 'misses', failures)


if __name__ == '__main__':
    main()
