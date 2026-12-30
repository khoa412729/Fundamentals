import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

path = Path(__file__).with_name("git-copy-receipt.py")
spec = importlib.util.spec_from_file_location("git_copy_receipt", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


# Windows forbids LF in filenames. Keep the NUL-delimited Git case on POSIX.
ODD_NAME = "new line name" if os.name == "nt" else "new line\nname"


def link_directory(link, target):
    if os.name == "nt":
        # Native directory junctions do not require symlink privileges.
        subprocess.run(["cmd", "/d", "/c", "mklink", "/J", link.name, str(target)],
                       cwd=link.parent, check=True, capture_output=True)
    else:
        link.symlink_to(target, target_is_directory=True)


class CopyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repo"
        self.copy = Path(self.tmp.name) / "copy"
        self.repo.mkdir()
        self.copy.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        src = self.repo / "source"
        src.mkdir()
        (src / "sub").mkdir()
        for name, data in (("a", b"same"), (ODD_NAME, b"original"), ("gone", b"x"), ("sub/b", b"child")):
            (src / name).write_bytes(data)
        self.git("add", "source")
        self.git("commit", "-qm", "fixture")
        (self.copy / "a").write_bytes(b"same")
        (self.copy / ODD_NAME).write_bytes(b"other")
        (self.copy / "sub").mkdir()
        (self.copy / "sub/b").write_bytes(b"child")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args])

    def test_exact_pinned_bytes_and_missing_difference(self):
        result = module.compare(self.repo, "HEAD", "source", self.copy)
        self.assertEqual(result["counts"], {"match": 2, "different": 1, "missing": 1})
        self.assertEqual({r["path"] for r in result["entries"]}, {ODD_NAME, "gone"})
        self.assertEqual(result["source_commit"], self.git("rev-parse", "HEAD").decode().strip())
        self.assertEqual(result["checked"], 4)
        self.assertNotIn("same", json.dumps(result))
        (self.repo / "source/a").write_bytes(b"changed worktree")
        self.assertEqual(module.compare(self.repo, "HEAD", "source", self.copy), result)

    def test_edited_file_and_independent_change_detection(self):
        target = self.copy / "a"
        target.write_bytes(b"edited")
        row = ("a", "100644", "blob", "0" * 40)
        def inspect():
            return module.inspect(self.copy, row, "sha1")[0]["status"]

        self.assertEqual(inspect(), "different")
        # A changed path or handle must still invalidate an observation.
        for api, name in ((Path, "lstat"), (os, "fstat")):
            original = getattr(api, name)
            calls = []
            def changed(*args):
                info = original(*args)
                calls.append(info)
                if len(calls) == 1:
                    return info
                fields = {k: getattr(info, k) for k in dir(info) if k.startswith("st_")}
                fields["st_ctime_ns"] += 1
                return SimpleNamespace(**fields)

            with self.subTest(api=name), patch.object(api, name, changed):
                self.assertEqual(inspect(), "changed_during_read")

    def test_commit_uses_original_tree_even_with_local_replacement(self):
        original = module.compare(self.repo, "HEAD", "source", self.copy)
        first = original["source_commit"]
        (self.repo / "source/a").write_bytes(b"later")
        self.git("commit", "-qam", "later")
        self.git("replace", first, "HEAD")
        self.assertEqual(module.compare(self.repo, first, "source", self.copy), original)
        self.assertEqual(module.compare(self.repo, "HEAD", "source", self.copy)["counts"]["different"], 2)
        self.assertEqual(self.git("show", first + ":source/a"), b"later")

    def test_flat_and_expanded_details(self):
        result = module.compare(self.repo, "HEAD", "source", self.copy, flat=True, details=True)
        self.assertEqual(result["checked"], 3)
        self.assertEqual(len(result["entries"]), 3)
        self.assertFalse(result["recursive"])

    def test_link_text(self):
        # On hosts without symlink privileges, the Git entry is still a link.
        oid = subprocess.check_output(
            ["git", "-C", str(self.repo), "hash-object", "-w", "--stdin"], input=b"a").decode().strip()
        self.git("update-index", "--add", "--cacheinfo", f"120000,{oid},source/link")
        self.git("commit", "-qm", "tracked link")
        link = self.copy / "link"
        try:
            link.symlink_to("a")
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            link.write_bytes(b"a")
        result = module.compare(self.repo, "HEAD", "source", self.copy, details=True)
        status = next(r["status"] for r in result["entries"] if r["path"] == "link")
        self.assertEqual(status, "match" if link.is_symlink() else "type_mismatch")

    def test_descendant_link_and_type_mismatch(self):
        (self.copy / "sub/b").unlink()
        (self.copy / "sub").rmdir()
        link_directory(self.copy / "sub", self.repo / "source/sub")
        (self.copy / "a").unlink()
        if os.name == "nt":
            (self.copy / "a").mkdir()
        else:
            (self.copy / "a").symlink_to(self.repo / "source/a")
        result = module.compare(self.repo, "HEAD", "source", self.copy, details=True)
        status = {r["path"]: r["status"] for r in result["entries"]}
        self.assertEqual(status["sub/b"], "junction_parent" if os.name == "nt" else "symlink_parent")
        self.assertEqual(result["target_bytes_read"], len(b"other"))
        self.assertEqual(status["a"], "type_mismatch")

    def test_summary_preserves_all_counts_and_omits_paths_even_on_git_error(self):
        args = [sys.executable, "-B", str(path), str(self.repo), "HEAD", "source", str(self.copy)]
        expected = json.loads(subprocess.check_output(args))
        del expected["source_directory"], expected["entries"]
        self.assertEqual(json.loads(subprocess.check_output(args + ["--summary"])), expected)
        args[5] = "CANARY"
        failed = subprocess.run(args + ["--summary"], capture_output=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(failed.stdout, b"")
        self.assertIn(b"Git source lookup failed", failed.stderr)
        self.assertNotIn(b"CANARY", failed.stderr)

    def test_cli_and_explicit_root_link(self):
        root = Path(self.tmp.name) / "linked-copy"
        link_directory(root, self.copy)
        output = subprocess.check_output([sys.executable, "-B", str(path), str(self.repo),
                                          "HEAD", "source", str(root), "--flat"])
        self.assertEqual(json.loads(output), module.compare(self.repo, "HEAD", "source", self.copy, flat=True))


if __name__ == "__main__":
    unittest.main()
