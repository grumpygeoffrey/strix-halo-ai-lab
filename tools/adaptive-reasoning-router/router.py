"""One trusted user, one already-running local chat server. Python 3.11+."""
import argparse
import hmac
import http.client
import http.server
import json
import os
import re
import socket
import threading
from pathlib import Path

HOST = '127.0.0.1'
CHAT = '/v1/chat/completions'
FIELDS = {'model', 'messages', 'temperature', 'top_p', 'seed', 'stop', 'max_tokens',
          'tools', 'tool_choice', 'stream', 'stream_options', 'response_format',
          'reasoning_effort', 'chat_template_kwargs', 'cache_prompt'}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate key')
    return obj


def config(path):
    cfg = json.loads(path.read_bytes(), object_pairs_hook=unique)
    limits = {'port': 65535, 'upstream_port': 65535, 'timeout': 1800, 'max_tokens': 131072}
    if not isinstance(cfg, dict) or set(cfg) != set(limits) | {'model', 'aliases'}:
        raise ValueError('expected the keys in config.example.json')
    for key, bound in limits.items():
        if type(cfg[key]) is not int or not 1 <= cfg[key] <= bound:
            raise ValueError(key)
    aliases = cfg['aliases']
    if (cfg['port'] == cfg['upstream_port'] or not isinstance(cfg['model'], str)
            or not cfg['model'].strip() or not isinstance(aliases, dict) or len(aliases) != 2
            or any(not re.fullmatch(r'[A-Za-z0-9_-]{1,48}', a) for a in aliases)
            or any(v not in ('none', 'low', 'high') for v in aliases.values())
            or len(set(aliases.values())) != 2):
        raise ValueError('invalid ports, model or aliases')
    return cfg


def adapt(cfg, body):
    if not isinstance(body, dict) or set(body) - FIELDS:
        raise ValueError('unsupported fields')
    name = body.get('model')
    cap = body.get('max_tokens', cfg['max_tokens'])
    msgs = body.get('messages')
    if (not isinstance(name, str) or name not in cfg['aliases'] or type(cap) is not int
            or not 1 <= cap <= cfg['max_tokens'] or not isinstance(msgs, list) or not msgs
            or not all(isinstance(m, dict) and 'role' in m for m in msgs)
            or type(body.get('stream', False)) is not bool):
        raise ValueError('invalid model, messages, stream or cap')
    mode = cfg['aliases'][name]
    return dict(body, model=cfg['model'], max_tokens=cap, cache_prompt=False,
                reasoning_effort=mode, chat_template_kwargs={'enable_thinking': mode != 'none'})


def bearer():
    value = os.environ.get('ADAPTIVE_BEARER', '')
    if not re.fullmatch('[a-zA-Z0-9_-]{32,128}', value):
        raise ValueError('set ADAPTIVE_BEARER to a random URL-safe token (32–128 chars)')
    return 'Bearer ' + value


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False
    request_queue_size = 8

    def __init__(self, cfg, auth):
        self.cfg, self.auth = cfg, auth
        self.slot = threading.Lock()
        super().__init__((HOST, cfg['port']), Handler)

    def server_bind(self):
        if os.name == 'nt':
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        # Never log prompt text, request targets, headers or upstream error bodies.
        print('Local connection failed', flush=True)


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 20

    def log_message(self, *args):
        pass

    def reply(self, status, value):
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        h = self.headers
        ok = (h.get_all('Host') == [f'{HOST}:{self.server.server_port}']
              and 'Origin' not in h and 'Transfer-Encoding' not in h
              and len(h.get_all('Authorization', [])) == 1
              and h['Authorization'].isascii()
              and hmac.compare_digest(h['Authorization'], self.server.auth))
        if not ok:
            self.reply(403, {'error': 'forbidden'})
        return ok

    def do_GET(self):
        if not self.allowed():
            return
        if self.path != '/v1/models':
            return self.reply(404, {})
        self.reply(200, dict(object='list', data=[dict(id=k, object='model')
                                                 for k in self.server.cfg['aliases']]))

    def do_POST(self):
        if not self.allowed():
            return
        if self.path != CHAT:
            return self.reply(404, {})
        cfg = self.server.cfg
        try:
            length, = self.headers.get_all('Content-Length', [])
            if not re.fullmatch('[0-9]{1,8}', length) or not 0 < int(length) <= 8 * 1024**2:
                raise ValueError
            raw = self.rfile.read(int(length))
            if len(raw) != int(length):
                raise ValueError
            obj = adapt(cfg, json.loads(raw, object_pairs_hook=unique))
            payload = json.dumps(obj, allow_nan=False).encode()
        except (ValueError, RecursionError):
            return self.reply(400, {'error': 'invalid request'})
        if not self.server.slot.acquire(blocking=False):
            return self.reply(429, {'error': 'busy'})
        peer = http.client.HTTPConnection(HOST, cfg['upstream_port'], timeout=cfg['timeout'])
        sent = False
        try:
            peer.request('POST', CHAT, payload, {'Content-Type': 'application/json'})
            r = peer.getresponse()
            if r.status != 200:
                return self.reply(502, {'error': 'backend rejected request', 'status': r.status})
            mime = 'text/event-stream' if obj.get('stream') else 'application/json'
            if r.headers.get_content_type() != mime:
                return self.reply(502, {'error': 'unexpected backend response'})
            sent = True
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Connection', 'close')
            self.end_headers()
            while chunk := r.read1(65536):
                self.wfile.write(chunk)
        except (OSError, http.client.HTTPException):
            if not sent:
                self.reply(502, {'error': 'backend unavailable'})
        finally:
            peer.close()
            self.server.slot.release()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    cfg = config(parser.parse_args().config)
    with Server(cfg, bearer()) as server:
        print(f'Listening on http://{HOST}:{server.server_port}/v1', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
