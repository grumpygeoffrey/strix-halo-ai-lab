import unittest
import json
import bench as b


def fixture_turn(n, i):
    # Unit input only, never included in the live test.
    route, _, key = b.packet(i)
    if n == 4:
        return {"content": json.dumps(key)}
    return {"tool_calls": [{"id": str(n), "type": "function", "function": {
        "name": "lees", "arguments": json.dumps({"id": route[n - 1]})}}]}



class Grades(unittest.TestCase):
    def test_schedule(self):
        rows = list(b.schedule())
        self.assertEqual(len(set(rows)), 18)
        self.assertEqual(rows[:2], [(1, 0, False), (1, 0, True)])
        self.assertEqual(rows[6:8], [(2, 0, True), (2, 0, False)])
        self.assertEqual({i for _, i, _ in rows}, {0, 1, 2})

    def test_controlled_chain(self):
        messages = []
        def fixture(msg):
            messages.append(len(msg))
            return fixture_turn(len(messages), 0)
        self.assertEqual(b.attempt(fixture, 0, True)["grade"], "strict")
        self.assertEqual(messages, [1, 3, 5, 7])
        self.assertEqual(b.attempt(lambda _: fixture_turn(2, 0), 0, False)["grade"], "path")
        self.assertEqual(b.attempt(lambda _: fixture_turn(4, 0), 0, False)["grade"], "path")
        self.assertEqual(b.attempt(lambda _: fixture_turn(1, 0), 0, False)["steps"], 1)

    def test_strict_and_diagnostic(self):
        key = {"datum": "7 mei", "aantal": 1, "bron": "S"}
        raw = json.dumps(key)
        self.assertEqual(b.grade(raw, key), "strict")
        self.assertEqual(b.grade("```json\n" + raw + "\n```", key), "fenced")
        self.assertEqual(b.grade(raw.replace('"7 mei"', '{"dag":7,"maand":"mei"}'), key), "date-object")
        for bad in [raw.replace("1", "true"), raw.replace("1", "1.0"),
                    raw.replace("mei", "maart"), raw.replace("1", "1, \"aantal\": 1"),
                    raw.replace("1", "NaN"), "prefix " + raw, "[]"]:
            self.assertNotIn(b.grade(bad, key), {"strict", "date-object", "fenced"})
