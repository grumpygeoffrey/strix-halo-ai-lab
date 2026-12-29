import unittest
import tempfile
import json
import sqlite3
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import meter as m


class Logs(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.log = self.root / "engine.log"
        self.state = self.root / "private"

    def collect(self, engine="llama.cpp"):
        return m.collect(
            self.state,
            {
                "sources": [
                    {
                        "path": str(self.log),
                        "engine": engine,
                        "model": "Demo",
                        "workload": "Lab",
                    }
                ]
            },
        )["rows"]

    def test_counts(self):
        self.log.write_text(
            "slot print_timing: id 0 | task 6 | prompt eval time = 10 ms / 111 tokens\nslot print_timing: id 0 | task 6 | eval time = 14 ms / 9 tokens\nllama_perf_context_print: eval time = 12 ms / 200 runs\n"
        )
        rows = self.collect()
        self.assertEqual(rows[0][1:6], ["llama.cpp", "Demo", "Lab", 111, 9])
        self.assertEqual(rows, self.collect())

    def test_strata(self):
        data = b"[strata] done: 9 tokens in 3 s (stop) [request a1bc, 2025-11-18 00:01:00]\n"
        self.log.write_bytes(data + data[:-1])
        row = self.collect("Strata")[0]
        self.assertEqual(row[:6], ["2025-11-18", "Strata", "Demo", "Lab", 0, 9])
        self.assertEqual(row[8], 1)
        self.log.write_bytes(data * 2)
        self.assertEqual(self.collect("Strata")[0][5], 18)
        self.log.unlink()
        self.assertEqual(self.collect("Strata")[0][5], 18)

    def test_ollama(self):
        self.log.write_text(
            'broken\n{"done":false,"eval_count":3}\n{"done":true,"model":"x","response":"PRIVATE","prompt_eval_count":19,"eval_count":7,"total_duration":500000000}\n'
        )
        row = self.collect("Ollama")[0]
        self.assertEqual(row[4:8], [19, 7, 0.5, 1])
        self.assertNotIn("PRIVATE", (self.state / "ledger.json").read_text())

    def test_lmstudio(self):
        self.log.write_text(
            '{"stats":{"input_tokens":29,"total_output_tokens":11,"reasoning_output_tokens":7}}\n'
        )
        self.assertEqual(self.collect("LM Studio")[0][4:6], [29, 11])

    def test_hermes(self):
        p = self.root / "usage.db"
        c = sqlite3.connect(p)
        c.executescript(
            """create table session_model_usage(session_id,model,billing_provider,billing_base_url,billing_mode,task,api_call_count,input_tokens,output_tokens,first_seen,last_seen);create table sessions(id,source);insert into session_model_usage values('a','mock','nous','https://example.invalid','','',1,5,3,1700000000,1700000001),('b','local','custom','http://localhost:9000','','',1,6,9,1700000000,1700000000);"""
        )
        c.commit()
        config = {"hermes": [str(p)]}
        for n in [3, 3, 5]:
            c.execute(
                'update session_model_usage set output_tokens=? where session_id="a"',
                (n,),
            )
            c.commit()
            before = p.read_bytes()
            self.assertEqual(m.collect(self.state, config)["rows"][0][5], n)
            self.assertEqual(p.read_bytes(), before)
        c.close()

    def test_demo(self):
        rows = m.demo(dt.date(2028, 2, 29))["rows"]
        self.assertGreater(len(rows), 28)
        self.assertEqual(len(m.select(rows, "Quartz", "Lab")), 28)

    def test_calendar(self):
        self.assertEqual(
            m.period(dt.date(2028, 3, 1), "Month", 1), ("2028-02-01", "2028-02-29")
        )
        self.assertEqual(m.cost(1000000, 2000000, 3600, [1, 4, 100, 0.3]), (9, 0.03))

    def test_strata_engine(self):
        self.log.write_text(
            "strata serve: prompt 30 tokens = 2 reused + 28 read in 206 ms (145.4 tok/s), 3 generated in 46 ms (64.9 tok/s), drafts accepted 0 of 0\n"
        )
        self.assertEqual(self.collect("Strata")[0][4:7], [28, 3, 0.252])

    def test_no_model_payload(self):
        self.log.write_text(
            "srv load_model: loading model 'X:/private/folder/Willow.gguf'\nslot print_timing: id 0 | task 2 | eval time = 3 ms / 4 tokens\n"
        )
        r = m.collect(
            self.state, {"sources": [{"path": str(self.log), "engine": "llama.cpp"}]}
        )
        self.assertEqual(r["rows"][0][2], "Willow")
        self.assertNotIn("private", str(r))

    def test_duplicate_rotation(self):
        raw = b"[strata] done: 5 tokens in 1 s\n"
        self.log.write_bytes(raw)
        self.collect("Strata")
        self.log.write_bytes(raw * 2)
        self.collect("Strata")
        copy = self.root / "rolled.log"
        copy.write_bytes(raw * 2)
        cfg = {"sources": [dict(path=str(copy), engine="Strata")]}
        self.assertEqual(sum(r[5] for r in m.collect(self.state, cfg)["rows"]), 10)

    def test_partial_warning(self):
        self.log.write_bytes(b"{not json}\n")
        self.collect("Ollama")
        self.assertEqual(
            json.loads((self.state / "usage.json").read_bytes())["warnings"], [1]
        )

    def test_interleaved(self):
        self.log.write_text(
            "slot print_timing: id 0 | task 6 | prompt eval time = 10 ms / 111 tokens\nslot print_timing: id 1 | task 7 | prompt eval time = 11 ms / 12 tokens\nslot print_timing: id 0 | task 6 | eval time = 1 ms / 1 tokens\n"
        )
        self.assertEqual(self.collect()[0][4], 111)

    def test_shortcut(self):
        import shortcuts

        d = self.root / "with spaces"
        d.mkdir()
        shortcuts.link(d, True)
        p = d / "Local AI Token Meter.lnk"
        self.assertTrue(p.exists())
        shortcuts.link(d, False)
        self.assertFalse(p.exists())
        p.write_bytes(b"other")
        self.assertRaises(Exception, shortcuts.link, d, False)
        self.assertEqual(p.read_bytes(), b"other")

    def test_ollama_date(self):
        self.log.write_text(
            '{"done":true,"created_at":"2024-07-04T12:23:00Z","eval_count":3}\n'
        )
        self.assertEqual(
            self.collect("Ollama")[0][0],
            dt.datetime.fromisoformat("2024-07-04T12:23:00Z")
            .astimezone()
            .date()
            .isoformat(),
        )

    def test_no_remote_paths(self):
        with self.assertRaises(ValueError):
            m.collect(
                self.state,
                {
                    "sources": [
                        {
                            "path": r"\\example.invalid\share\input.log",
                            "engine": "Strata",
                        }
                    ]
                },
            )

    def test_partial_utf8(self):
        self.log.write_bytes(b"[strata] done: 9 tokens in 1 s")
        self.assertFalse(self.collect("Strata"))

    def test_auto_config(self):
        self.log.write_text("[strata] done: 5 tokens in 2 s\n")
        self.state.mkdir()
        (self.state / "config.json").write_text(
            json.dumps({"sources": [{"path": str(self.log), "engine": "Strata"}]})
        )
        self.assertEqual(m.collect(self.state)["rows"][0][5], 5)
