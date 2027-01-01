import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from zenny_receipts import inspect, history, snapshot


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.rid = "fixture01"
        self.job = self.root / self.rid
        self.job.mkdir()
        self.op = "verified_file_copy"
        self.request = self.job / "request.json"
        self.request.write_text(json.dumps(dict(id=self.rid, op=self.op)))
        self.file = self.job / "receipt.json"
        self.sha = hashlib.sha256(b"ok").hexdigest()
        self.record = dict(id=self.rid, operation=self.op, status="VERIFIED", backend_exit=0,
                           receipt=dict(id=self.rid, status="VERIFIED", bytes=2,
                                        private="SENSITIVE", sha256=self.sha))
        self.copy = self.job / "verified-copy.txt"
        self.copy.write_bytes(b"ok")

    def check(self, expected):
        self.file.write_text(json.dumps(self.record))
        self.assertEqual(inspect(self.root, self.rid, self.op, self.root, self.sha), expected)

    def test_copy(self):
        self.check("EXPECTED_COPY_MATCH")
        self.assertEqual(inspect(self.root, self.rid), "RECEIPT_ONLY")
        self.assertEqual(inspect(self.root, self.rid, self.op, self.root, "wrong"), "MISMATCH")
        self.copy.write_bytes(b"no")
        self.check("MISMATCH")
        self.copy.unlink()
        self.check("UNVERIFIED")

    def test_partial(self):
        self.assertEqual(inspect(self.root, self.rid), "REQUEST_ONLY")
        for data in ("{", "null", '{"id":1,"id":2}'):
            self.file.write_text(data)
            self.assertEqual(inspect(self.root, self.rid), "UNVERIFIED")
        self.assertEqual(inspect(self.root, "../badjob"), "INVALID_ID")

    def test_identity(self):
        self.record["receipt"]["id"] = "different"
        self.check("MISMATCH")
        self.record["receipt"]["id"] = self.rid
        self.record["operation"] = "different"
        self.check("MISMATCH")

    def test_uncertain(self):
        self.record["backend_exit"] = False
        self.check("RECONCILE")
        self.record["backend_exit"] = 0
        self.record["receipt"]["status"] = "STOPPED"
        self.check("RECONCILE")

    def test_link(self):
        self.copy.unlink()
        try:
            self.copy.symlink_to(self.request)
        except OSError:
            self.skipTest("symlink unavailable")
        self.check("UNVERIFIED")

    def test_independent_archive(self):
        self.check("EXPECTED_COPY_MATCH")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "history"
            result = snapshot(self.root, self.root, folder)
            self.assertEqual(result["counts"], {"COPY_MATCHES_RECEIPT": 1})
            self.assertEqual(snapshot(self.root, self.root, folder), result)
            self.file.unlink()
            with self.assertRaises(ValueError):
                snapshot(self.root, self.root, folder)
            self.assertEqual(history(folder), result)
            (folder / "copies" / self.rid / self.copy.name).write_bytes(b"drift")
            with self.assertRaises(ValueError):
                history(folder)

    def test_stop_is_not_a_success(self):
        self.record.update(status="STOPPED_NO_RETRY", backend_exit=1,
                           receipt=dict(status="STOPPED", reason="BACKEND_RECEIPT_MISSING"))
        self.check("RECONCILE")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "history"
            snapshot(self.root, self.root, folder)
            self.assertEqual(history(folder)["counts"], {"STOPPED_UNCONFIRMED_NO_RETRY": 1})
            self.assertFalse((folder / "copies" / self.rid).exists())

    def test_projection(self):
        self.check("EXPECTED_COPY_MATCH")
        cli = Path(__file__).with_name("zenny_receipts.py")
        raw = subprocess.check_output([sys.executable, "-B", cli, self.root])
        self.assertEqual(json.loads(raw), {"counts": {"RECEIPT_ONLY": 1}})


if __name__ == "__main__":
    unittest.main()
