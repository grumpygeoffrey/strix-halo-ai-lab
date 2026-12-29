"""Replay original synthetic KV probes on a trusted local OpenAI-compatible server.

Start the engine separately. No system access, shell calls or tools are offered
to the model. Emits JSONL metrics only. Not a launcher or a full quality suite.
"""
import argparse
import http.client
import json
import time

from kv_probes import DEPTHS, TASKS, context, speed, valid


def probes(levels, grow):
    yield 'warm', 'Capital of Belgium? One word.', 24, None
    for j in range(5):
        yield f'speed{j}', speed(j), 96, None
    for key, (prompt, target) in TASKS.items():
        yield 'typed.' + key, prompt, 128, target
    for k in levels:
        prompt, target = context(k)
        yield f'depth{k}', prompt, 64, target
        if grow or k == 120:
            yield f'reset{k}', 'Capital of France? One word.', 20, None


def fields(text, expected):
    parts = [x.strip() for x in text.split(',')]
    return dict(exact=parts == expected, all_codes_present=all(x in parts for x in expected[:3]),
                revision=len(parts) == 4 and parts[-1] == expected[-1])


def send(port, model, item):
    tag, prompt, cap, target = item
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=1500)
    try:
        body = dict(model=model, messages=[dict(role='user', content=prompt)],
                    temperature=0, seed=17, cache_prompt=False, max_tokens=cap,
                    chat_template_kwargs=dict(enable_thinking=False), stream=True,
                    stream_options={'include_usage': True})
        start = time.monotonic()
        conn.request('POST', '/v1/chat/completions', json.dumps(body),
                     {'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f'{tag}: HTTP {response.status}')
        text, first, stop, timing, usage, size = '', None, None, {}, {}, 0
        for line in response:
            size += len(line)
            if size > 4_000_000:
                raise ValueError('oversized response')
            if not line.startswith(b'data:'):
                continue
            if line[5:].strip() == b'[DONE]':
                break
            data = json.loads(line[5:])
            if data.get('error') or data.get('model', model) != model:
                raise ValueError('wrong model or stream error')
            timing = data.get('timings') or timing
            usage = data.get('usage') or usage
            for choice in data.get('choices', []):
                text += choice.get('delta', {}).get('content') or ''
                stop = choice.get('finish_reason') or stop
                if text and first is None:
                    first = time.monotonic() - start
        if not stop or not usage.get('prompt_tokens') or first is None:
            raise ValueError('incomplete stream')
        output = dict(case=tag, stop=stop, ttft_s=first, prompt=usage['prompt_tokens'],
                      generated=usage['completion_tokens'], cached=timing.get('cache_n'),
                      prefill=timing.get('prompt_per_second'), decode=timing.get('predicted_per_second'))
        if tag.startswith('typed.'):
            output['strict'] = valid(text, target)
        if tag.startswith('depth'):
            output.update(fields(text, target))
        return output
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--depth', type=int, choices=DEPTHS, nargs='+', default=[])
    parser.add_argument('--grow', action='store_true')
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Use a dedicated unprivileged loopback port')
    conn = http.client.HTTPConnection('127.0.0.1', args.port, timeout=10)
    try:
        conn.request('GET', '/v1/models')
        response = conn.getresponse()
        if response.status != 200 or [m['id'] for m in json.loads(response.read(1_000_000))['data']] != [args.model]:
            raise ValueError('expected one matching model')
    finally:
        conn.close()
    for item in probes(args.depth, args.grow):
        print(json.dumps(send(args.port, args.model, item), allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
