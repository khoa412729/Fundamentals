import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

path = Path(__file__).with_name("poco-job-receipt.py")
spec = importlib.util.spec_from_file_location("poco_job_receipt", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def lines(rows):
    return [json.dumps(row, ensure_ascii=False) for row in rows]


class ReceiptTest(unittest.TestCase):
    def test_exact_status_fields_and_order(self):
        rows = [{"id": "a", "title": "Kiểm chứng", "state": "done",
                 "exit_code": 0, "created": "t0", "ended": "t1", "signal": None,
                 "repeat": 0, "runs": 1, "command": "private command", "cwd": "private path"},
                {"id": "b", "state": "running", "exit_code": None},
                {"id": "c", "state": "cut"}]
        result = module.receipt(lines(rows))
        self.assertEqual(result["jobs"], [
            {k: v for k, v in row.items() if k in module.STATUS_FIELDS} for row in rows
        ])
        self.assertEqual(result["missing_ids"], [])
        self.assertNotIn("private", json.dumps(result))

    def test_selected_ids_and_missing(self):
        result = module.receipt(lines([{"id": "a"}, {"id": "b"}]), ["b", "missing", "a", "b"])
        self.assertEqual(result, {"jobs": [{"id": "b"}, {"id": "a"}], "missing_ids": ["missing"]})

    def test_blank_empty_and_invalid(self):
        self.assertEqual(module.receipt(["\n"], ["lost"]), {"jobs": [], "missing_ids": ["lost"]})
        for invalid in (["{}"], ["[]"], ["x"], ['{"id":"a"}', '{"id":"a"}']):
            with self.assertRaises(ValueError):
                module.receipt(invalid)

    def test_omit_title(self):
        output = subprocess.check_output([sys.executable, "-B", str(path), "--omit-title", "a"],
                                         input=b'{"id":"a","state":"done","title":"CANARY"}')
        self.assertEqual(json.loads(output), {"jobs": [{"id": "a", "state": "done"}],
                                              "missing_ids": []})

    def test_metadata_never_copies_untrusted_strings_or_objects(self):
        rows = [{"id": "CANARY1", "title": "CANARY", "state": "cut", "runs": 1,
                 "repeat": 0, "command": "CANARY", "signal": None, "created": "CANARY"},
                {"id": "CANARY2", "title": "upload CANARY", "state": "done", "exit_code": None,
                 "signal": "CANARY", "ended": {"secret": "CANARY"}}]
        result = subprocess.run([sys.executable, "-B", str(path), "--metadata-only",
                                 "CANARY2", "CANARY3", "CANARY2", "CANARY1"],
                                input="\n".join(lines(rows)), text=True, capture_output=True, check=True)
        self.assertNotIn("CANARY", result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "jobs": [{"position": 1, "state": "done", "exit_code": None, "signaled": True},
                     {"position": 3, "state": "cut", "runs": 1, "repeat": 0, "signaled": False}],
            "missing_positions": [2]})

    def test_metadata_status_and_source_order(self):
        states = ["running", "cut", "unknown", "failed", "stopped", "done"]
        rows = [{"id": str(i), "state": state} for i, state in enumerate(states)]
        rows[-1]["exit_code"] = 7
        jobs = module.receipt(lines(rows), metadata_only=True)["jobs"]
        self.assertEqual([job["state"] for job in jobs], states)
        self.assertEqual([job["position"] for job in jobs], list(range(1, 7)))
        self.assertEqual(jobs[-1]["exit_code"], 7)

    def test_metadata_invalid_status_has_no_partial_output(self):
        good = '{"id":"one","state":"running"}\n'
        for bad in ('{"id":"two","state":"done","state":"CANARY"}',
                    '{"id":"two","state":{"text":"CANARY"}}',
                    '{"id":"two","state":"CANARY"}',
                    '{"id":"two","state":"done","exit_code":["CANARY"]}',
                    '{"id":"two","state":"done","repeat":true}',
                    '{"id":"two","state":"done","runs":-1}'):
            failure = subprocess.run([sys.executable, "-B", str(path), "--metadata-only"],
                                     input=good + bad, text=True, capture_output=True)
            self.assertEqual(failure.returncode, 1)
            self.assertEqual(failure.stdout, "")
            self.assertNotIn("CANARY", failure.stderr)

    def test_cli(self):
        result = subprocess.run([sys.executable, "-B", str(path), "a"],
                                input='{"id":"a","state":"failed","exit_code":null}\n',
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout),
                         {"jobs": [{"id": "a", "state": "failed", "exit_code": None}], "missing_ids": []})
        bad = subprocess.run([sys.executable, "-B", str(path)], input="private malformed input",
                             capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertNotIn("private", bad.stderr)


if __name__ == "__main__":
    unittest.main()
