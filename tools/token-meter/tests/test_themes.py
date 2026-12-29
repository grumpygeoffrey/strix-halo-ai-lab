import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import themes as t


class Palette(unittest.TestCase):
    def test_default(self):
        self.assertEqual(
            list(t.DEFAULT.values()),
            [
                "#111b23",
                "#f2f5ee",
                "#a9bdc8",
                "#21313d",
                "#79e5bf",
                "#ffca81",
                "#082b25",
                "Segoe UI",
            ],
        )

    def test_roundtrip(self):
        p = dict(t.DEFAULT, local="#ddccff")
        self.assertEqual(t.decode(t.encode(p)), p)

    def test_strict(self):
        for x in [
            dict(t.DEFAULT, command="evil"),
            dict(t.DEFAULT, cloud="red"),
            dict(t.DEFAULT, font="script"),
            {},
            dict(t.DEFAULT, local=t.DEFAULT["background"]),
        ]:
            with self.assertRaises(ValueError):
                t.encode(x)

    def test_bounds(self):
        for x in ['{"x":1,"x":2}', " " * 9000, "[]", "not json"]:
            with self.assertRaises(ValueError):
                t.decode(x)

    def test_bridge(self):
        p = t.PRESETS["Bridge"]
        self.assertEqual(t.decode(t.encode(p))["layout"], "bridge")
        self.assertNotIn("layout", t.DEFAULT)
        with self.assertRaises(ValueError):
            t.validate(dict(p, layout="external"))
