import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("observation-receipt.py")
spec = importlib.util.spec_from_file_location("observation_receipt", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class TestReceipt(unittest.TestCase):
    def test_matches_and_exit(self):
        raw = "start\r\nβ FAIL\nOK\nFAIL without newline".encode()
        r = mod.receipt(raw, "job:1", ["FAIL", "β", "missing"], 7)
        self.assertEqual([m["matching_lines"] for m in r["matches"]], [[2, 4], [2], []])
        self.assertEqual(r["line_count"], 4)
        self.assertEqual(r["bytes"], len(raw))
        self.assertEqual(r["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(r["exit_status"], 7)

    def test_exact_ranges(self):
        raw = "A\r\nβ\nlast".encode()
        r = mod.extract(raw, "job:1", mod.digest(raw), [(2, 2), (1, 3)])
        for entry in r["excerpts"]:
            fragment = raw[entry["start_byte"]:entry["end_byte_exclusive"]]
            self.assertEqual(entry["content"].encode(), fragment)
            self.assertEqual(entry["sha256"], hashlib.sha256(fragment).hexdigest())
        self.assertEqual(r["excerpts"][1]["content"].encode(), raw)

    def test_binary_preserved(self):
        raw = b"hello\n\xff\r\n"
        e = mod.extract(raw, "a", mod.digest(raw), [(2, 2)])["excerpts"][0]
        self.assertEqual(e["encoding"], "base64")
        self.assertEqual(base64.b64decode(e["content"]), b"\xff\r\n")

    def test_tamper_rejected(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            mod.extract(b"altered", "a", mod.digest(b"original"), [(1, 1)])

    def test_invalid_ranges(self):
        for pair in [(0, 1), (2, 1), (1, 3)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                mod.extract(b"one\ntwo\n", "a", mod.digest(b"one\ntwo\n"), [pair])

    def test_empty_and_line_endings(self):
        for raw, count in [(b"", 0), (b"\n", 1), (b"one\n", 1), (b"a\r\nb", 2), (b"a\rb", 1)]:
            with self.subTest(raw=raw):
                self.assertEqual(mod.receipt(raw, "a")["line_count"], count)

    def test_invalid_literals(self):
        for value in ["", "two\nlines"]:
            with self.assertRaises(ValueError):
                mod.receipt(b"data", "a", [value])

    def test_cli_unchanged_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp, "artifact.log")
            raw = b"verbose\nerror: file.py:3\nlast"
            p.write_bytes(raw)
            args = [sys.executable, "-B", str(SCRIPT)]
            info = json.loads(subprocess.check_output(args + ["inspect", str(p), "--source", "test",
                                                              "--literal", "error:", "--exit-status", "1"]))
            self.assertEqual(info["matches"][0]["matching_lines"], [2])
            excerpt = json.loads(subprocess.check_output(args + ["retrieve", str(p), "--source", "test",
                "--sha256", info["sha256"], "--range", "2"]))["excerpts"][0]
            self.assertEqual(excerpt["content"], "error: file.py:3\n")
            self.assertEqual(p.read_bytes(), raw)
            p.write_bytes(raw + b"!")
            failure = subprocess.run(args + ["retrieve", str(p), "--source", "test", "--sha256", info["sha256"],
                                             "--range", "2"], capture_output=True)
            self.assertEqual(failure.returncode, 1)
            self.assertIn(b"SHA-256 mismatch", failure.stderr)
            self.assertEqual(failure.stdout, b"")


if __name__ == "__main__":
    unittest.main(verbosity=2)
