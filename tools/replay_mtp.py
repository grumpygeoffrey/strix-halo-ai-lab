"""Recalculate recorded scores and matched elapsed times. Python 3.9+, offline."""
import csv
import itertools
import math
import re
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1] / 'results'
VERSIONS = ('0.2.47', '0.2.48')
MODES = ('stock', 'mtp')
REPS = ('1', '2')
EFFORTS = ('off', 'low')


def load(name, fields, grid):
    with (ROOT / f'mtp-{name}.csv').open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    data = {}
    prompts = {}
    for r in rows:
        key = tuple(r[k] for k in ('version', 'mode', 'repeat', *fields))
        if key in data or any(r[k] not in ('0', '1') for k in
                              ('path', 'answer', 'follow', 'failed', 'ok') if k in r):
            raise ValueError(f'Bad grade or duplicate: {key}')
        if name != 'agents':
            h = r['prompt_sha256']
            if not re.fullmatch('[a-f0-9]{64}', h) or prompts.setdefault(r['case'], h) != h:
                raise ValueError(f'Unpaired prompt: {key}')
        for k in ('tps', 'first_s', 'seconds', 'main_s', 'follow_s', 'prefill_ms'):
            if k in r and not 0 <= float(r[k]) < math.inf:
                raise ValueError(f'Bad timing: {key}')
        data[key] = r
    if set(data) != {a + b for a in itertools.product(VERSIONS, MODES, REPS) for b in grid}:
        raise ValueError(f'Unexpected grid: {name}')
    return data


def passed(r):
    return r['failed'] == '0' and r['path'] == r['answer'] == r['follow'] == '1'


def report(label, values):
    a, b = values
    print(f'{label}: {a:.3f} -> {b:.3f} ({100*(b/a-1):+.1f}%)' if a else f'{label}: {a} -> {b}')


def main():
    prod = itertools.product
    speed = load('speed', ['case'], list(prod('012')))
    agents = load('agents', ['study', 'case'], list(prod(['pilot'], 'AE')) +
                  list(prod(['expanded'], 'AEJKL')))
    cases = [f'{t}{i}' for t in ('disk', 'dutch', 'trace') for i in range(4)]
    tasks = load('tasks', ['case', 'effort', 'test'], list(prod(cases, EFFORTS, ['tasks'])))
    short = ['ordered'] + [f'{lang}-{t}' for lang in ('nl', 'en')
                           for t in ('cite', 'disk-0', 'disk-1', 'disk-2')]
    schema = load('structured', ['case', 'effort', 'test'],
                  list(prod(short, EFFORTS, ['demo', 'schema'])))
    for v in VERSIONS:
        print(v, 'stock -> mtp')
        for field in ('tps', 'first_s', 'prefill_ms'):
            report(field, [median(float(r[field]) for k, r in speed.items()
                                  if k[:2] == (v, m)) for m in MODES])
        report('direct seconds', [sum(float(r['seconds']) for k, r in tasks.items()
                                      if k[:2] == (v, m)) for m in MODES])
        for m in MODES:
            print(m, 'agent passes', sum(passed(r) for k, r in agents.items()
                                         if k[:2] == (v, m) and k[3] == 'expanded'))
            for i in REPS:
                prefix = (v, m, i)
                print(i, 'off/low', [sum(int(tasks[prefix + (c, e, 'tasks')]['ok'])
                                         for c in cases) for e in EFFORTS],
                      'plain/schema', [sum(int(schema[prefix + (c, e, t)]['ok'])
                                           for c, e in prod(short, EFFORTS)) for t in ('demo', 'schema')])
        for study, subset in [('pilot', 'A'), ('expanded', 'AE'), ('expanded', 'AEJKL')]:
            pairs = [[agents[v, m, i, study, c] for m in MODES] for i, c in prod(REPS, subset)]
            common = [p for p in pairs if all(map(passed, p))]
            totals = [sum(float(r['main_s']) + float(r['follow_s']) for r in arm)
                      for arm in zip(*common)]
            if common:
                report(f'{study} {subset} matched seconds n={len(common)}', totals)
            else:
                print(study, subset, 'no matched passes')


if __name__ == '__main__':
    main()
