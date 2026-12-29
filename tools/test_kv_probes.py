import json
import unittest
import kv_probes as kv


class KVTests(unittest.TestCase):
    def test_schedule(self):
        rows = kv.schedule()
        self.assertEqual(len(rows), 21)
        self.assertEqual(len(set(map(tuple, rows))), 21)
        for n in (1, 2, 3):
            self.assertCountEqual([tuple(r[1:]) for r in rows if r[0] == n], kv.MODES)
        self.assertEqual(sum(len(kv.depths(*r)) for r in rows), 30)

    def test_typed(self):
        for text in ['true', '1.0', 'NaN', '1 2', '```json\n1\n```']:
            self.assertFalse(kv.valid(text, 1))
        self.assertFalse(kv.valid('{"a":{"b":2,"b":3}}', {'a':{'b':3}}))
        for _, target in kv.TASKS.values():
            self.assertTrue(kv.valid(json.dumps(target), target))

    def test_depths(self):
        for k in kv.DEPTHS:
            prompt, answer = kv.context(k)
            self.assertEqual(answer[-1], 'Namur')
            for tag, code in zip('ABC', answer):
                self.assertIn(f'Record {tag}: {code}.', prompt)
            self.assertIn('Revision 4: Namur.', prompt)

    def test_sample(self):
        self.assertEqual(kv.stats([3,5,4,1,2]), [1,3,5])
        for xs in ([], [1]*4, [1]*4+[float('nan')]):
            with self.assertRaises(ValueError):
                kv.stats(xs)

class ReplayTests(unittest.TestCase):
    def test_reset_and_fields(self):
        import kv_replay as runner
        rows = list(runner.probes([8, 16], True))
        self.assertEqual([r[0] for r in rows[-4:]], ['depth8', 'reset8', 'depth16', 'reset16'])
        target = rows[-4][-1]
        self.assertTrue(runner.fields(', '.join(target), target)['exact'])
        self.assertFalse(runner.fields('A,B,C,Namur', target)['exact'])
        self.assertFalse(runner.fields('A,B,C,Lille,Namur,Mons', target)['revision'])

    def test_stream(self):
        from unittest.mock import patch
        import kv_replay as runner
        item = next(x for x in runner.probes([], False) if x[0] == 'typed.types')
        message = dict(model='local', choices=[dict(delta=dict(content=json.dumps(item[-1])),
                       finish_reason='stop')], usage=dict(prompt_tokens=20, completion_tokens=12))
        with patch.object(runner.http.client, 'HTTPConnection') as transport:
            reply = transport.return_value.getresponse.return_value
            reply.status = 200
            reply.__iter__.return_value = [b'data: ' + json.dumps(message).encode(), b'data: [DONE]']
            self.assertTrue(runner.send(9090, 'local', item)['strict'])
            with self.assertRaises(ValueError):
                runner.send(9090, 'other', item)
            reply.__iter__.return_value = []
            with self.assertRaises(ValueError):
                runner.send(9090, 'local', item)
            reply.status = 503
            with self.assertRaises(RuntimeError):
                runner.send(9090, 'local', item)
