import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

path = Path(__file__).with_name("git-copy-receipt.py")
spec = importlib.util.spec_from_file_location("git_copy_receipt", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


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
        # Windows forbids LF in filenames. Retain the newline fixture on POSIX.
        self.odd_name = "new line name" if os.name == "nt" else "new line\nname"
        for name, data in (("a", b"same"), (self.odd_name, b"original"), ("gone", b"x"), ("sub/b", b"child")):
            (src / name).write_bytes(data)
        if os.name == "nt":
            # Match a regular file here. Test the Git symlink mode separately
            # without requiring Windows Developer Mode or an elevated shell.
            (src / "link").write_bytes(b"a")
        else:
            (src / "link").symlink_to("a")
        self.git("add", "source")
        self.git("commit", "-qm", "fixture")
        (self.copy / "a").write_bytes(b"same")
        (self.copy / self.odd_name).write_bytes(b"other")
        (self.copy / "sub").mkdir()
        (self.copy / "sub/b").write_bytes(b"child")
        if os.name == "nt":
            (self.copy / "link").write_bytes(b"a")
        else:
            (self.copy / "link").symlink_to("a")

    def link_directory(self, link, target):
        if os.name == "nt":
            subprocess.check_output(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)])
        else:
            link.symlink_to(target, target_is_directory=True)

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args])

    def test_exact_pinned_bytes_and_missing_difference(self):
        result = module.compare(self.repo, "HEAD", "source", self.copy)
        self.assertEqual(result["counts"], {"match": 3, "different": 1, "missing": 1})
        self.assertEqual({r["path"] for r in result["entries"]}, {self.odd_name, "gone"})
        self.assertEqual(result["source_commit"], self.git("rev-parse", "HEAD").decode().strip())
        self.assertEqual(result["checked"], 5)
        self.assertNotIn("same", json.dumps(result))
        (self.repo / "source/a").write_bytes(b"changed worktree")
        self.assertEqual(module.compare(self.repo, "HEAD", "source", self.copy), result)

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
        self.assertEqual(result["checked"], 4)
        self.assertEqual(len(result["entries"]), 4)
        self.assertFalse(result["recursive"])

    def test_descendant_link_and_type_mismatch(self):
        (self.copy / "sub/b").unlink()
        (self.copy / "sub").rmdir()
        self.link_directory(self.copy / "sub", self.repo / "source/sub")
        (self.copy / "a").unlink()
        if os.name == "nt":
            (self.copy / "a").mkdir()
        else:
            (self.copy / "a").symlink_to(self.repo / "source/a")
        result = module.compare(self.repo, "HEAD", "source", self.copy, details=True)
        status = {r["path"]: r["status"] for r in result["entries"]}
        self.assertEqual(status["sub/b"], "symlink_parent")
        self.assertEqual(status["a"], "type_mismatch")

    def test_git_link_mode_rejects_regular_copy_even_with_matching_bytes(self):
        oid = self.git("rev-parse", "HEAD:source/link").strip().decode()
        self.git("update-index", "--add", "--cacheinfo", "120000," + oid + ",source/alias")
        self.git("commit", "-qm", "link stored in Git")
        (self.copy / "alias").write_bytes(b"a")
        result = module.compare(self.repo, "HEAD", "source", self.copy, details=True)
        entry, = [row for row in result["entries"] if row["path"] == "alias"]
        self.assertEqual(entry["status"], "type_mismatch")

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
        self.link_directory(root, self.copy)
        output = subprocess.check_output([sys.executable, "-B", str(path), str(self.repo),
                                          "HEAD", "source", str(root), "--flat"])
        self.assertEqual(json.loads(output), module.compare(self.repo, "HEAD", "source", self.copy, flat=True))


if __name__ == "__main__":
    unittest.main()
