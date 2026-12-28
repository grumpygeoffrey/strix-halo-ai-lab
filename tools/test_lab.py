import tempfile
import unittest
from pathlib import Path
import lab


class Lab(unittest.TestCase):
    def test_isolation(self):
        self.assertTrue(lab.isolated('ID3R1 water', 'ID3R1', ['ID4R1']))
        self.assertFalse(lab.isolated('ID3R1 ID4R1', 'ID3R1', ['ID4R1']))
        self.assertFalse(lab.isolated('ID4R1', 'ID3R1', []))

    def test_reject(self):
        for value in (None, True, -1, 0, '5'):
            with self.assertRaises(ValueError):
                lab.tokens(value)

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'r'
            lab.export(dest, {'os': 'test'}, [{'passed': True}])
            self.assertTrue((dest / 'report.csv').is_file())
            with self.assertRaises(FileExistsError):
                lab.export(dest, {}, [])

class Loopback(unittest.TestCase):
    def test_batch(self):
        import json
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        class Stub(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                tag = data['messages'][0]['content'].split()[2]
                reply = dict(model='fixture', usage=dict(prompt_tokens=5, completion_tokens=2),
                             choices=[dict(message=dict(content=tag), finish_reason='stop')])
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(reply).encode())

        with ThreadingHTTPServer(('127.0.0.1', 0), Stub) as server:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                for n in (1, 2, 4):
                    row = lab.sample(server.server_port, 'fixture', n, 1)
                    self.assertEqual(row['marker_passes'], n)
                    self.assertEqual(row['total_output'], 2 * n)
                    self.assertGreater(row['aggregate_tps'], 0)
            finally:
                server.shutdown()
                worker.join()
