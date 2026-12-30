import json
import tempfile
import unittest
from pathlib import Path
from attribution import alias, audit, delta, instant


class Attribution(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "sessions").mkdir()
        self.a = dict(at="2020-01-01T00:00:00Z", used=10, plan="p", account="a", reset=1600000000)
        self.b = dict(self.a, at="2020-01-01T01:00:00Z", used=13)
        self.p = dict(response_id="r", thread_id="t", turn_id="x", model="test",
                      usage=dict(input_tokens=9, cached_input_tokens=4, output_tokens=2,
                                 reasoning_output_tokens=1, total_tokens=11))

    def read(self, *rows):
        data = [dict(type="token_usage_record", timestamp=self.a["at"], payload=p) for p in rows]
        data.append(dict(data[0], timestamp=self.b["at"], payload=dict(self.p,response_id="end")))
        data.append(dict(data[0], type="compacted"))
        (self.root / "sessions/a.jsonl").write_text("\n".join(map(json.dumps,data)))
        return audit(self.root,instant(self.a["at"]),instant(self.b["at"]),{alias("t"):"fixture"})

    def test_dedup_and_boundary(self):
        x = self.read(self.p,self.p)
        self.assertEqual(x["observed"]["total"],11)
        self.assertEqual(x["observed"]["uncached"],5)
        self.assertEqual(x["rows"][0]["task"],"fixture")
        self.assertIsNone(x["rows"][0]["quota_points"])

    def test_conflict(self):
        self.assertIsNone(self.read(self.p,dict(self.p,turn_id="b"))["observed"])

    def test_bad_counter(self):
        self.assertIsNone(self.read(dict(self.p,usage=dict(self.p["usage"],cached_input_tokens=10)))["observed"])

    def test_overlap(self):
        x = self.read(self.p,dict(self.p,response_id="r2",turn_id="y"))
        self.assertEqual(len(x["rows"]),2)
        self.assertEqual(x["observed"]["total"],22)

    def test_meter(self):
        self.assertEqual(delta(self.a,self.b),3)
        for change in [dict(account="b"),dict(plan="q"),dict(reset=1),dict(used=9)]:
            self.assertIsNone(delta(self.a,dict(self.b,**change)))

    def test_time(self):
        self.assertEqual(instant(self.a["at"]),instant("2020-01-01T07:00:00+07:00"))
        with self.assertRaises(ValueError):
            instant("2020-01-01")


if __name__ == "__main__":
    unittest.main()
