"""Interrupt and reconcile a disposable export using the existing Git receipt."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SPEC = importlib.util.spec_from_file_location("copy_receipt", HERE.parents[1] / "resource/git-copy-receipt.py")
receipt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(receipt)


def restore(target, commit, interrupt=False):
    report = receipt.compare(REPO, commit, "agent-harness/personal-os/devices", target)
    written = 0
    for row in report["entries"]:
        if row["status"] != "missing" or row["source_mode"] not in ("100644", "100755"):
            raise ValueError("unexpected fixture entry")
        dest = target / row["path"]
        if not dest.resolve().is_relative_to(target.resolve()):
            raise ValueError("unexpected fixture path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as out:
            subprocess.run(["git", "--no-replace-objects", "cat-file", "blob", row["expected_oid"]],
                           cwd=REPO, stdout=out, check=True)
        written += 1
        if interrupt and written == 5:
            os._exit(37)
    return written


class Recovery(unittest.TestCase):
    def test_interruption(self):
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            proc = subprocess.run([sys.executable, "-B", "-c",
                                   "import sys, zenny_recovery_test as t; "
                                   "t.restore(t.Path(sys.argv[1]), sys.argv[2], True)",
                                   tmp, commit], cwd=HERE)
            self.assertEqual(proc.returncode, 37)
            prior = {p: p.stat().st_mtime_ns for p in target.rglob("*") if p.is_file()}
            self.assertEqual(len(prior), 5)
            missing = restore(target, commit)
            self.assertGreater(missing, 0)
            self.assertEqual(restore(target, commit), 0)
            report = receipt.compare(REPO, commit, "agent-harness/personal-os/devices", target)
            self.assertEqual(report["counts"], {"match": missing + len(prior)})
            self.assertTrue(all(p.stat().st_mtime_ns == v for p, v in prior.items()))


if __name__ == "__main__":
    unittest.main()
