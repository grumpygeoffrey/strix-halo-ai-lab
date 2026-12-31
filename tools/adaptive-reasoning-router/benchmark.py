"""Synthetic direct-chat probes. No tool execution, private inputs or agent simulation."""
import argparse
import csv
import hashlib
import http.client
import json
import time
from pathlib import Path

import router


def exact(text, target):
    try:
        obj = json.loads(text, object_pairs_hook=router.unique)
        return json.dumps(obj, sort_keys=True, allow_nan=False) == json.dumps(target, sort_keys=True)
    except (ValueError, RecursionError, TypeError):
        return False


def ledger(k):
    a, b, c = f'VX{k+117}', f'RT{k+224}', f'MQ{k+325}'
    x, y, z = 81 + k, 26 + k // 2, 13 + k // 4
    n = (k * 1024 - 180) // 6
    prompt = ('Return only JSON keys codes (three values in order as a list), city (highest revision), '
              'balance (opening plus deposit minus withdrawal as an integer). '
              f'First code {a}. Opening {x}. City rev 2 Lille.' + ' neutral entry.' * n
              + f' Second code {b}. Deposit {y}. City rev 9 Brugge.' + ' ordinary line.' * n
              + f' Third code {c}. Withdrawal {z}. City rev 5 Mons. Return JSON.')
    return f'ledger-{k}', prompt, dict(codes=[a, b, c], city='Brugge', balance=x+y-z)


def fixtures(depth):
    for lang in ('nl', 'en'):
        nl = lang == 'nl'
        instruction = 'Geef enkel JSON. ' if nl else 'Return only JSON. '
        prompt = ('[A] zegt rood. [B] vervangt A: groen. Geef kleur en nieuwste broncode zonder haken.'
                  if nl else '[A] says red. [B] supersedes A: green. Give color and latest source ID without brackets.')
        yield lang+'-cite', instruction+prompt+' Keys: color, source.', dict(color='groen' if nl else 'green', source='B')
        for i, (free, size, reserve) in enumerate([(19, 16, 5), (21, 16, 5), (43, 27, 12)]):
            prompt = (f'Vrij {free}, bestand {size}, minimale reserve {reserve} GiB. FIT indien genoeg overblijft '
                      '(gelijkheid mag), anders WAIT.' if nl else
                      f'Free {free}, file {size}, minimum reserve {reserve} GiB. FIT if enough remains '
                      '(equality allowed), otherwise WAIT.')
            yield lang+f'-disk-{i}', instruction+prompt+' Key: decision.', {
                'decision': 'FIT' if free - size >= reserve else 'WAIT'}
    yield 'ordered', ('Return only JSON with key sources: list the two PRIMARY IDs in order, not file names. '
                      'Index: consult rules then notice. rules: primary id PF6. notice: primary id ZQ3.'), {
        'sources': ['PF6', 'ZQ3']}
    if depth:
        yield ledger(depth)


def probe(cfg, alias, case, cap):
    name, prompt, target = case
    body = dict(model=alias, messages=[dict(role='user', content=prompt)], temperature=0,
                seed=17, stream=False, max_tokens=cap)
    c = http.client.HTTPConnection(router.HOST, cfg['port'], timeout=cfg['timeout']+5)
    start = time.perf_counter()
    try:
        c.request('POST', router.CHAT, json.dumps(body).encode(), {
            'Content-Type': 'application/json', 'Authorization': router.bearer()})
        r = c.getresponse()
        if r.status != 200:
            raise RuntimeError(f'{name}: router HTTP {r.status}')
        data = json.loads(r.read(8 * 1024**2))
    finally:
        c.close()
    elapsed = time.perf_counter() - start
    item, = data['choices']
    message = item['message']
    usage = data.get('usage') or {}
    result = exact(message.get('content') or '', target)
    ok = result and item.get('finish_reason') == 'stop' and not message.get('tool_calls')
    return dict(case=name, alias=alias, effort=cfg['aliases'][alias], passed=int(ok),
                seconds=round(elapsed, 4), prompt=usage.get('prompt_tokens'), cap=cap,
                cached=(usage.get('prompt_tokens_details') or {}).get('cached_tokens'),
                generated=usage.get('completion_tokens'),
                reasoning=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),
                sha256=hashlib.sha256(prompt.encode()).hexdigest())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('config', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--depth', type=int, choices=[0, 8, 16, 32, 64, 96, 120], default=0)
    p.add_argument('--cap', type=int, default=512)
    p.add_argument('--reverse', action='store_true')
    args = p.parse_args()
    cfg = router.config(args.config)
    if not 1 <= args.cap <= cfg['max_tokens']:
        p.error('cap out of range')
    aliases = list(cfg['aliases'])
    totals = {a: 0 for a in aliases}
    cases = list(fixtures(args.depth))
    with args.output.open('x', encoding='utf8', newline='') as f:
        writer = None
        for i, case in enumerate(cases):
            for alias in (aliases[::-1] if (i + args.reverse) % 2 else aliases):
                row = probe(cfg, alias, case, args.cap)
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=row, lineterminator='\n')
                    writer.writeheader()
                writer.writerow(row)
                f.flush()
                totals[alias] += row['passed']
    print(json.dumps(dict(cases_per_alias=len(cases), strict_passes=totals)))


if __name__ == '__main__':
    main()
