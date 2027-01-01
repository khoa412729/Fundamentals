"""Local dry runs and aggregate-only GitHub fixtures. Never contact a provider."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import asset_receipt as assets


class Assets(unittest.TestCase):
    def git(self, *args):
        return assets.git(self.repo, "-c", "user.name=Fixture", "-c",
                          "user.email=fixture@example.invalid", *args).decode().strip()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "AGENTS.md").write_text("private history")
        self.git("add", ".")
        self.git("commit", "-qm", "private title")
        self.before = self.git("rev-parse", "HEAD")
        (self.repo / "AGENTS.md").unlink()
        (self.repo / "README.md").write_bytes(b"ordinary text")
        (self.repo / "NOTICE.txt").write_bytes(b"notice")
        (self.repo / "notes.txt").write_bytes(b"private notebook")
        (self.repo / "public.txt").write_bytes(b"password=" + b"X" * 18)
        (self.repo / "old.zip").write_bytes(b"archive")
        (self.repo / "linked").symlink_to("notes.txt")
        self.git("add", "-A")
        self.git("commit", "-qm", "candidate")
        self.pin = self.git("rev-parse", "HEAD")
        self.git("replace", self.pin, self.before)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", assets.__file__, *args], capture_output=True)

    def test_inventory(self):
        result = assets.inventory(self.repo, self.pin, "mixed")
        self.assertEqual(result["entries"], 6)
        self.assertEqual(result["notice_candidates"], 1)
        self.assertEqual(result["removed_paths"], 1)
        self.assertEqual(result["removed_activation"], 1)
        self.assertEqual(result["history_commits"], 2)
        self.assertNotIn("AGENTS", json.dumps(result))
        with self.assertRaises(ValueError):
            assets.inventory(self.repo, "HEAD", "unknown")

    def test_history_and_incremental_review(self):
        # A flagged blob is replaced under the same path. Another is later deleted.
        (self.repo / "public.txt").write_bytes(b"ordinary text")
        (self.repo / "empty.txt").write_bytes(b"")
        (self.repo / "archive.bin").write_bytes(b"\0" * 140000)
        (self.repo / "removed.txt").write_bytes(b"access_token=" + b"Y" * 18)
        self.git("add", "-A")
        self.git("commit", "-qm", "revisions")
        (self.repo / "removed.txt").unlink()
        self.git("commit", "-qam", "removed")
        pin = self.git("rev-parse", "HEAD")
        cache = {}
        cold = assets.history(self.repo, pin, cache)
        self.assertEqual(cold["verdicts"]["history_only"]["BLOCKED"], 2)
        self.assertEqual(cold["verdicts"]["current"]["UNSUPPORTED"], 2)
        self.assertEqual(cold["reused"], 0)
        with patch.object(assets, "historical_content", side_effect=AssertionError):
            warm = assets.history(self.repo, pin, cache)
            self.assertEqual(warm["reused"], cold["unique_blobs"])
            self.assertEqual(warm["verdicts"], cold["verdicts"])
        (self.repo / ".env").write_bytes(b"ordinary text")
        (self.repo / "new.txt").write_bytes(b"another version")
        self.git("add", "-A")
        self.git("commit", "-qm", "alias and new object")
        pin = self.git("rev-parse", "HEAD")
        revised = assets.history(self.repo, pin, cache)
        self.assertEqual(revised["reused"], cold["unique_blobs"])
        self.assertEqual(revised["unique_blobs"], cold["unique_blobs"] + 1)
        self.assertEqual(revised["verdicts"]["current"]["BLOCKED"], 1)
        with patch.object(assets, "scanner_revision", return_value="new-version"):
            self.assertEqual(assets.history(self.repo, pin, cache)["reused"], 0)
        for value in ("ordinary text", ".env", "removed.txt", "access_token"):
            self.assertNotIn(value, json.dumps([cache, revised]))

    def test_interrupted_history_stream(self):
        result = subprocess.run(["node", assets.HISTORY_SCANNER],
                                input=b"a" * 40 + b" blob 100\ntruncated", capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout + result.stderr, b"")
        with patch.object(assets, "scanner_revision", side_effect=["old", "changed"]):
            cache = {}
            with self.assertRaises(ValueError):
                assets.history(self.repo, self.pin, cache)
            self.assertFalse(cache)

    def test_history_cli(self):
        receipt, cache = self.root / "summary", self.root / "cache"
        args = ["history", self.repo, self.pin, "--receipt", receipt, "--cache"]
        self.assertNotEqual(self.cli(*args, self.repo / "tracked").returncode, 0)
        self.assertNotEqual(self.cli(*args, receipt).returncode, 0)
        done = self.cli(*args, cache)
        self.assertEqual(done.returncode, 0)
        self.assertNotIn(b"public.txt", done.stdout + done.stderr + cache.read_bytes() + receipt.read_bytes())
        self.assertNotIn(b"password", done.stdout + done.stderr + cache.read_bytes() + receipt.read_bytes())
        self.assertNotIn("blobs", json.loads(receipt.read_text()))

    def test_zip_and_readback(self):
        # Inspect the actual transient archive independently of its reported manifest.
        data = []
        reader = assets.io.BytesIO
        with patch.object(assets.io, "BytesIO", side_effect=lambda *a: data.append(reader(*a)) or data[-1]):
            result = assets.preview(self.repo, self.pin, ["README.md", "NOTICE.txt"])
        raw = data[0].getvalue()
        for private in (b"private", b"AGENTS", b".git", b"fixture@", b"notes.txt", self.pin.encode()):
            self.assertNotIn(private, raw)
        self.assertEqual(result["archive_sha256"], assets.digest(raw))
        with assets.zipfile.ZipFile(reader(raw)) as archive:
            self.assertEqual(archive.namelist(), ["NOTICE.txt", "README.md"])
            self.assertEqual(archive.read("README.md"), b"ordinary text")
        (self.repo / "README.md").write_bytes(b"uncommitted")
        self.assertEqual(result, assets.preview(self.repo, self.pin, ["NOTICE.txt", "README.md"]))
        self.assertEqual(result["excluded"], 4)

    def test_preflight(self):
        for names in ([], ["linked"], ["README.md", "public.txt"], ["old.zip"], [".git/config"],
                      ["README.md", "Readme.md"], ["README.md", "readme.md/x"], ["../x"], ["a\\b"],
                      ["untracked"], ["/abs"], ["con"], ["a/.env"]):
            with self.subTest(names=names), self.assertRaises((ValueError, KeyError)):
                assets.preview(self.repo, self.pin, names)

    def test_private_cli(self):
        receipt = self.root / "private.json"
        args = ["preview", self.repo, self.pin]
        bad = self.cli(*args, "public.txt", "--receipt", receipt)
        self.assertNotEqual(bad.returncode, 0)
        self.assertNotIn(b"public.txt", bad.stderr + bad.stdout)
        self.assertNotIn(b"password", bad.stderr + bad.stdout)
        self.assertFalse(receipt.exists())
        self.assertNotEqual(self.cli(*args, "README.md", "--receipt", self.repo / "r").returncode, 0)
        ok = self.cli(*args, "README.md", "--receipt", receipt)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertNotIn(self.pin.encode(), ok.stdout)
        self.assertTrue(json.loads(receipt.read_text())["dry_run"])
        if os.name == "posix":
            self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)
        self.assertNotEqual(self.cli(*args, "NOTICE.txt", "--receipt", receipt).returncode, 0)
        self.assertEqual(set(self.root.iterdir()), {self.repo, receipt})

    def test_fingerprints(self):
        artifact = self.repo / "README.md"
        original = artifact.read_bytes()
        sha = assets.digest(original)
        args = (self.repo, self.pin, "test-v1", artifact)
        result = assets.fingerprint(*args, sha, "README.md")
        self.assertEqual(result["publisher"], assets.UNKNOWN)
        self.assertEqual(assets.compare(result, artifact)["result"], "review")
        self.assertEqual(artifact.read_bytes(), original)
        negative = self.repo / "NOTICE.txt"
        self.assertEqual(assets.compare(result, negative)["result"], "no_exact_match")
        with self.assertRaises(ValueError):
            assets.fingerprint(*args, sha, "NOTICE.txt")
        with self.assertRaises(ValueError):
            assets.compare(result, self.repo / "linked")
        artifact.write_bytes(b"changed release")
        with self.assertRaises(ValueError):
            assets.fingerprint(*args, sha)

    def test_provider_projection(self):
        def request(repo, path, query):
            if path == "":
                return [{"visibility": "public"}]
            if path == "/branches/main":
                return [{"commit": self.before}]
            if path.startswith("/collaborators"):
                return [{"read": 99, "admin": 1}, {"read": 1}]
            raise PermissionError("private error")
        result = assets.observe("test/repository", request)
        self.assertEqual(result["collaborators"], {"read": 100, "admin": 1})
        self.assertEqual(result["teams"], assets.UNKNOWN)
        self.assertNotIn("private error", json.dumps(result))
        with patch.object(assets, "observe", return_value=result):
            first = assets.survey(self.repo, self.pin, "private", "test/repository")
            second = assets.survey(self.repo, self.pin, "private", "test/repository", first)
            self.assertTrue(second["exposure_review"])
            self.assertFalse(second["main_matches"])
            self.assertFalse(second["traffic_access"]["views"])
            self.assertEqual(first["grants"], second["grants"])
            with self.assertRaises(ValueError):
                assets.survey(self.repo, self.pin, "private", "other/repository", first)

    def test_rolling_traffic(self):
        older = dict(timestamp="2026-01-01T00:00:00Z", count=2, uniques=1)
        latest = dict(timestamp="2026-01-15T00:00:00Z", count=3, uniques=2)
        today = dt.date(2026, 1, 15)
        fresh = dict(views=[older, latest, latest], clones=assets.UNKNOWN)
        prior = assets.traffic({}, fresh, today)
        self.assertEqual(prior["views"], {"2026-01-15": latest})
        self.assertEqual(prior, assets.traffic(prior, fresh, today))
        fresh["views"] = [dict(latest, count=5)]
        updated = assets.traffic(prior, fresh, today)
        self.assertEqual(updated["views"]["2026-01-15"]["count"], 5)
        denied = dict(views=assets.UNKNOWN, clones=assets.UNKNOWN)
        self.assertEqual(updated, assets.traffic(updated, denied, today))
        self.assertFalse(assets.traffic(updated, denied, today + dt.timedelta(days=14))["views"])

    def test_false_positives(self):
        self.assertEqual(assets.decoy_lab(), dict(events=4, matches=3, false_positives=2, test_copy=True))


if __name__ == "__main__":
    unittest.main()
