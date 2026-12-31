"""Recalculate totals from published grades, without inference."""
import csv
from itertools import product
from pathlib import Path


def load(name, keys, *axes):
    path = Path(__file__).resolve().parents[2] / 'results' / f'effort-{name}.csv'
    with path.open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    ids = {tuple(r[k] for k in keys.split()) for r in rows}
    if ids != set(product(*axes)) or len(ids) != len(rows):
        raise ValueError(f'Incomplete or duplicate grid: {name}')
    return rows


def total(rows, key):
    return sum(int(r[key]) for r in rows)


if __name__ == '__main__':
    modes = ('none', 'low')
    rows = load('pairs', 'run case mode', '12', 'ABCDEFGHIJKLMNO', modes)
    policy = {'research': 'none', 'reserve': 'low'}
    for mode in (*modes, 'post-hoc'):
        part = [r for r in rows if r['mode'] == (policy[r['family']] if mode == 'post-hoc' else mode)]
        print(mode, total(part, 'strict'), '/', len(part), total(part, 'completion_tokens'),
              'tokens', round(sum(float(r['seconds']) for r in part), 2), 's')
        for family in policy:
            sub = [r for r in part if r['family'] == family]
            print(' ', family, total(sub, 'strict'), '/', len(sub), 'false FIT', total(sub, 'false_fit'),
                  'length hits', total(sub, 'length_hit'))
    caps = ('512', '1024', '2048')
    budget = load('budget', 'stack case cap', ('045-fp16', '047-k8v4'), 'ABCDEFG', caps)
    for cap in caps:
        part = [r for r in budget if r['cap'] == cap]
        print(cap, total(part, 'strict'), '/', len(part), total(part, 'generated'),
              'tokens, length hits', total(part, 'length_hit'))
    for r in load('ledger', 'run mode', '12', modes):
        print('ledger', r['mode'], r['balance'], 'expected', r['expected'])
    cases = ['ordered', 'ledger-16'] + [lang+'-'+k for lang in ('nl', 'en')
                                       for k in ('cite', 'disk-0', 'disk-1', 'disk-2')]
    demo = load('demo', 'case alias', cases, ('fast', 'reason'))
    for alias in ('fast', 'reason'):
        part = [r for r in demo if r['alias'] == alias]
        print('direct', alias, total(part, 'passed'), '/', len(part))
