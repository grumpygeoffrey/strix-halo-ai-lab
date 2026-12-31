"""Exercise the local wire boundary with a test-only HTTP server."""
import http.client
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

import router


class Backend(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        self.server.captured = (dict(self.headers), json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(self.server.code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(b'{"ok":true}')


class Boundary(unittest.TestCase):
    def setUp(self):
        cfg = router.config(Path(__file__).with_name('config.example.json'))
        self.peer = http.server.HTTPServer((router.HOST, 0), Backend)
        self.peer.code = 200
        self.addCleanup(self.peer.server_close)
        self.auth = 'Bearer ' + 'x'*36
        self.server = router.Server(dict(cfg, port=0, upstream_port=self.peer.server_port), self.auth)
        self.addCleanup(self.server.server_close)
        for server in (self.peer, self.server):
            threading.Thread(target=server.serve_forever, args=(.02,), daemon=True).start()
            self.addCleanup(server.shutdown)
        self.payload = json.dumps(dict(model='reason', messages=[dict(role='user', content='x')]))

    def call(self, body=None, **headers):
        c = http.client.HTTPConnection(router.HOST, self.server.server_port, timeout=5)
        try:
            c.request('POST', router.CHAT, body if body is not None else self.payload,
                      {'Authorization': self.auth, **headers})
            r = c.getresponse()
            return r.status, r.read()
        finally:
            c.close()

    def test_denials(self):
        for h in [dict(Authorization='wrong'), dict(Host='example.invalid'), dict(Origin='null')]:
            self.assertEqual(self.call(**h)[0], 403)
        for body in ['{', 'null', '{"model":"fast","model":"reason"}', '[]']:
            self.assertEqual(self.call(body)[0], 400)
        with self.server.slot:
            self.assertEqual(self.call()[0], 429)
        self.assertFalse(hasattr(self.peer, 'captured'))

    def test_forward(self):
        self.assertEqual(self.call()[0], 200)
        headers, body = self.peer.captured
        self.assertNotIn('Authorization', headers)
        self.assertEqual(body['reasoning_effort'], 'low')
        self.assertEqual(body['model'], self.server.cfg['model'])
        self.peer.code = 302
        self.assertEqual(self.call()[0], 502)

    def test_config(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'router.json'
            for k, v in [('port', 0), ('max_tokens', True), ('aliases', {}), ('timeout', -1)]:
                p.write_text(json.dumps(dict(self.server.cfg, port=8765) | {k:v}))
                with self.assertRaises(ValueError):
                    router.config(p)
