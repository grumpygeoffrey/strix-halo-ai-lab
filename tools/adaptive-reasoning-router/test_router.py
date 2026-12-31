import unittest
from pathlib import Path

import router
import benchmark as b


class Checks(unittest.TestCase):
    def setUp(self):
        self.cfg = router.config(Path(__file__).with_name('config.example.json'))

    def test_pins(self):
        for name, mode in self.cfg['aliases'].items():
            body = router.adapt(self.cfg, dict(model=name, messages=[{'role':'user','content':'x'}],
                                               reasoning_effort='high', cache_prompt=True))
            self.assertEqual(body['model'], self.cfg['model'])
            self.assertEqual(body['reasoning_effort'], mode)
            self.assertEqual(body['chat_template_kwargs']['enable_thinking'], mode != 'none')
            self.assertFalse(body['cache_prompt'])

    def test_reject(self):
        for obj in [{}, {'model':'missing','messages':[{}]},
                    {'model':'fast','messages':[{}],'slot_id':1},
                    {'model':'fast','messages':[{}],'max_tokens':99999}]:
            with self.assertRaises(ValueError):
                router.adapt(self.cfg, obj)

    def test_grading(self):
        self.assertTrue(b.exact(' {"x":12}', {'x':12}))
        for v in ['{"x":"12"}', '{"x":12,"x":12}', '```{"x":12}```', '{"x":12.0}']:
            self.assertFalse(b.exact(v, {'x':12}))
        self.assertFalse(b.exact('{"x":true}', {'x':1}))
        self.assertFalse(b.exact('{"x":1}', {'x':1,'y':0}))

    def test_fixtures(self):
        cases = list(b.fixtures(8))
        self.assertEqual(len(cases), len({c[0] for c in cases}))
        self.assertEqual(len(cases), 10)
        self.assertEqual([x[2]['decision'] for x in cases if 'decision' in x[2]], ['WAIT','FIT','FIT']*2)
        self.assertEqual(b.ledger(16)[2]['balance'],114)
