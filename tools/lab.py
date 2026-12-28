"""Local synthetic workload sampler. Use a dedicated loopback server only."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
import platform
import subprocess
import threading
import time

import bench


def snapshot():
    info = dict(os=platform.system(), arch=platform.machine(), release=platform.release())
    if info['os'] == 'Windows':
        query = r"""
$ErrorActionPreference='Stop'
$o=Get-CimInstance Win32_OperatingSystem
$m=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
[pscustomobject]@{
 cpu=@(Get-CimInstance Win32_Processor | Select-Object -ExpandProperty Name)
 graphics=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion)
 installedBytes=(Get-CimInstance Win32_PhysicalMemory | Measure-Object Capacity -Sum).Sum
 visibleKiB=$o.TotalVisibleMemorySize
 freeKiB=$o.FreePhysicalMemory
 commitFreeBytes=($m.CommitLimit-$m.CommittedBytes)
} | ConvertTo-Json -Compress -Depth 4
"""
        output = subprocess.check_output(
            [r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe',
             '-NoProfile', '-NonInteractive', '-Command', query], timeout=30)
        info.update(json.loads(output.decode('utf-8', 'replace')))
    return info


def tokens(value):
    if type(value) is not int or value <= 0:
        raise ValueError('Missing or invalid token count')
    return value


def isolated(answer, own, others):
    return answer.startswith(own) and not any(tag in answer for tag in others)


def request(port, body=None):
    client = http.client.HTTPConnection('127.0.0.1', port, timeout=180)
    try:
        if body is None:
            client.request('GET', '/v1/models')
        else:
            client.request('POST', '/v1/chat/completions', json.dumps(body),
                           {'Content-Type': 'application/json'})
        response = client.getresponse()
        if response.status != 200:
            raise RuntimeError(f'HTTP {response.status}; incomplete')
        raw = response.read(4000001)
        if len(raw) > 4000000:
            raise ValueError('Response too large')
        return bench.decode(raw)
    finally:
        client.close()


def sample(port, model, clients, rep):
    tags = [f'ID{i+3}R{rep}' for i in range(clients)]
    barrier = threading.Barrier(clients, timeout=10)

    def one(tag):
        prompt = (f'Begin with {tag} and then describe the water cycle in 250 words. '
                  'Do not include any other IDs.')
        barrier.wait()
        data = request(port, dict(model=model, messages=[dict(role='user', content=prompt)],
                                  max_tokens=96, seed=17, temperature=0, stream=False,
                                  cache_prompt=False, chat_template_kwargs={'enable_thinking': False}))
        if data['model'] != model:
            raise ValueError('Model mismatch')
        choice = data['choices'][0]
        text = choice['message']['content']
        if not isinstance(text, str) or choice['finish_reason'] not in ('length', 'stop'):
            raise ValueError('Unexpected response')
        usage = data['usage']
        ok = isolated(text, tag, [t for t in tags if t != tag])
        return tokens(usage['prompt_tokens']), tokens(usage['completion_tokens']), ok

    with ThreadPoolExecutor(clients) as pool:
        start = time.monotonic()
        results = list(pool.map(one, tags))
        seconds = time.monotonic() - start
    generated = sum(r[1] for r in results)
    return dict(clients=clients, repetition=rep, total_prompt=sum(r[0] for r in results),
                total_output=generated, seconds=seconds, aggregate_tps=generated / seconds,
                marker_passes=sum(r[2] for r in results))


def export(dest, metadata, rows):
    dest.mkdir()
    with (dest / 'report.csv').open('x', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (dest / 'report.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(metadata=metadata, rows=rows), stream, indent=2, allow_nan=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', action='store_true')
    parser.add_argument('--port', type=int, metavar='PORT')
    parser.add_argument('--model')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--clients', type=int, choices=[1, 2, 4], default=1)
    args = parser.parse_args()
    if args.inventory:
        print(json.dumps(snapshot(), indent=2))
        return
    if not args.port or not 1024 <= args.port <= 65535 or not args.model or not args.out or args.out.exists():
        parser.error('Supply port, exact model and a new output directory')
    if [m['id'] for m in request(args.port)['data']] != [args.model]:
        parser.error('Expected just the specified model')
    meta = dict(protocol='marker-v1', before=snapshot())
    rows = [sample(args.port, args.model, args.clients, rep) for rep in (1, 2, 3)]
    meta['after'] = snapshot()
    export(args.out, meta, rows)
    print('Complete. Inspect marker_passes and review metadata before sharing.')


if __name__ == '__main__':
    main()
