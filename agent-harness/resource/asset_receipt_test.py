"""Local dry runs and aggregate-only GitHub fixtures. Never contact a provider."""
import concurrent.futures
import datetime as dt
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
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

    def office_fixture(self, extension="docx", parts=None, body=""):
        path = self.root / ("synthetic-private." + extension)
        if extension == "docx":
            main, root, kind = "word/document.xml", "document", "wordprocessingml.document"
        else:
            main, root, kind = "xl/workbook.xml", "workbook", "spreadsheetml.sheet"
        schema = "http://schemas.openxmlformats.org/"
        mime = "application/vnd.openxmlformats-officedocument." + kind + ".main+xml"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as package:
            package.writestr("[Content_Types].xml",
                             f'<Types xmlns="{schema}package/2006/content-types">'
                             f'<Override PartName="/{main}" ContentType="{mime}"/></Types>')
            package.writestr("_rels/.rels",
                             f'<Relationships xmlns="{schema}package/2006/relationships">'
                             f'<Relationship Id="rId1" Type="{schema}officeDocument/2006/relationships/officeDocument" '
                             f'Target="{main}"/></Relationships>')
            package.writestr(main, f'<{root} xmlns="{schema}{kind.split(".")[0]}/2006/main">{body}</{root}>')
            for part, value in (parts or {}).items():
                package.writestr(part, value)
        return path, assets.file_digest(path)

    def test_office_private_review_changed_original(self):
        path, pin = self.office_fixture(body="<body/>")
        initial = assets.office_preflight(path, pin)
        self.assertEqual(initial["signals"], {})
        self.assertFalse(initial["publication_authorized"])
        path, current = self.office_fixture(parts={
            "docProps/core.xml": "<core><creator>synthetic-private</creator><revision>9</revision></core>",
            "word/comments.xml": "<comments>synthetic-private</comments>",
            "word/embeddings/synthetic-private.bin": b"opaque",
            "word/_rels/document.xml.rels": '<Relationships><Relationship TargetMode="External" '
                'Target="https://synthetic-private.invalid/"/></Relationships>',
        }, body="<body><ins/><del/><vanish/></body>")
        receipt = self.root / "review.json"
        for expected, output in [(pin, receipt), (current, self.repo / "review.json")]:
            failed = self.cli("office", path, "--expected", expected, "--receipt", output)
            self.assertNotEqual(failed.returncode, 0)
            self.assertFalse(output.exists())
            self.assertNotIn(b"synthetic-private", failed.stdout + failed.stderr)
        args = ("office", path, "--expected", current, "--receipt", receipt)
        saved = self.cli(*args)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        self.assertNotIn(b"synthetic-private", receipt.read_bytes() + saved.stdout + saved.stderr)
        result = json.loads(receipt.read_text())
        self.assertEqual(result["document_sha256"], current)
        self.assertEqual(assets.file_digest(path), current)
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(result["content_screening"], "unverified")
        self.assertEqual(result["signals"], dict(comments_parts=1, embedded_parts=1, revision_marks=2,
                                                opaque_parts=1, author_metadata=1, revision_metadata=1,
                                                external_relationships=1, hidden_text_marks=1))
        self.assertNotEqual(self.cli(*args).returncode, 0)

    def test_office_sheet_and_budget(self):
        path, pin = self.office_fixture("xlsx", {
            "xl/worksheets/sheet1.xml": '<worksheet><row hidden="1"/><col hidden="true"/></worksheet>',
            "xl/threadedComments/comment1.xml": "<comments/>",
            "xl/externalLinks/externalLink1.xml": "<externalLink/>",
            "xl/revisions/revisionLog1.xml": "<revisions/>",
            "xl/vbaProject.bin": b"synthetic",
        }, '<sheets><sheet/><sheet state="hidden"/><sheet state="veryHidden"/></sheets>')
        result = assets.office_preflight(path, pin)
        self.assertEqual(result["signals"], dict(comments_parts=1, external_links_parts=1, revision_history_parts=1,
                                                hidden_sheets=2, hidden_rows_or_column_ranges=2,
                                                active_content_parts=1, opaque_parts=1))
        self.assertEqual(assets.office_preflight(path, pin, result["xml_bytes"]), result)
        with self.assertRaises(ValueError):
            assets.office_preflight(path, pin, result["xml_bytes"] - 1)
        renamed = path.rename(path.with_suffix(".docx"))
        with self.assertRaises(ValueError):
            assets.office_preflight(renamed, pin)

    def test_office_rejects_ambiguous_or_unsafe_parts(self):
        for part, sample in [("../private.xml", "<p/>"), ("WORD/Document.xml", "<document/>"),
                             ("word/notes.xml", "<broken>"),
                             ("word/comments.xml", '<!DOCTYPE doc [<!ENTITY test "private">]><doc>&test;</doc>')]:
            with self.subTest(part=part):
                path, pin = self.office_fixture(parts={part: sample})
                with self.assertRaises(ValueError):
                    assets.office_preflight(path, pin)
        path, pin = self.office_fixture()
        link = self.root / "linked.docx"
        link.symlink_to(path)
        with self.assertRaises(ValueError):
            assets.office_preflight(link, pin)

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

    def test_private_history_triage(self):
        self.git("replace", "-d", self.pin)
        (self.repo / "public.txt").unlink()
        (self.repo / "sample.txt").write_text("hidden@example.invalid")
        (self.repo / "spec.txt").write_text("hidden@example.invalid.more")
        (self.repo / "ordinary.txt").write_text("hidden@example.invalid.more")
        (self.repo / "opaque").write_bytes(b"\x89PNG\r\n\x1a\n")
        (self.repo / "unknown").write_bytes(b"\x00\x00\xff")
        self.git("add", "-A")
        self.git("commit", "-qm", "review")
        pin = self.git("rev-parse", "HEAD")
        cache = {}
        prior = assets.history(self.repo, pin, cache)
        reviewed = assets.history(self.repo, pin, cache, triage=True)
        self.assertEqual(prior["verdicts"], reviewed["verdicts"])
        self.assertEqual(reviewed["reused"], reviewed["unique_blobs"] - 5)
        self.assertFalse(reviewed["publication_authorized"])
        current = reviewed["triage"]["current"]
        self.assertEqual(current["BLOCKED"], {"reserved_address_only": 1, "address_pattern": 1})
        self.assertEqual(current["blocked_provenance"], {"mixed_alias": 1, "all_test_named": 1})
        self.assertEqual(current["UNSUPPORTED"], {"image": 1, "unknown": 1, "name_signal": 1})
        self.assertEqual(reviewed["triage"]["history_only"]["BLOCKED"], {"credential_pattern": 1})
        receipt = self.root / "aggregate.json"
        result = self.cli("history", self.repo, pin, "--triage", "--receipt", receipt)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(receipt.read_text())["triage"], reviewed["triage"])
        for private in (b"hidden@", b"ordinary.txt", b"public.txt", b"XXXXXXXXX"):
            self.assertNotIn(private, receipt.read_bytes() + result.stdout + result.stderr)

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

    def test_versions_and_bulk_edits(self):
        names = ["README.md", "checkpoint.json"] + [f"bài/{i}.txt" for i in range(15)]
        (self.repo / "bài").mkdir()
        snapshots = []
        for version in (1, 2):
            expected = {name: f"Bài {i}, bản {version}\r\n".encode() for i, name in enumerate(names)}
            expected["checkpoint.json"] = json.dumps({"revision": version, "sent": False}).encode()
            for name, data in expected.items():
                (self.repo / name).write_bytes(data)
            package = self.root / f"v{version}.zip"
            proof = assets.backup(self.repo, names, [], package)
            self.assertEqual(proof["selected"], len(names))
            self.assertFalse(proof["encrypted"])
            snapshots.append((package, proof["archive_sha256"], expected))
        for name in names:
            (self.repo / name).write_text("unrelated bulk change")
        self.repo.rename(self.root / "unavailable")
        for package, anchor, expected in snapshots:
            target = self.root / package.stem
            self.assertEqual(assets.restore(package, anchor, target)["status"], "tree_verified")
            for name, data in expected.items():
                self.assertEqual((target / name).read_bytes(), data)
            self.assertFalse(json.loads((target / "checkpoint.json").read_text())["sent"])
            self.assertFalse((target / "notes.txt").exists())
            (target / "README.md").write_text("later edits")
            with self.assertRaises(ValueError):
                assets.restore(package, anchor, target, verify_only=True)
            with self.assertRaises(FileExistsError):
                assets.restore(package, anchor, target)
            self.assertEqual((target / "README.md").read_text(), "later edits")
        self.assertEqual((self.root / "unavailable" / "README.md").read_text(), "unrelated bulk change")

    def test_interruption_and_lost_ack(self):
        package = self.root / "snapshot.zip"
        names = ["README.md", "NOTICE.txt"]
        anchor = assets.backup(self.repo, names, [], package)["archive_sha256"]
        target = self.root / "partial"
        create = assets.create_private

        def interrupted(path, data):
            if path.name == "README.md":
                raise OSError
            create(path, data)

        with patch.object(assets, "create_private", side_effect=interrupted):
            with self.assertRaises(OSError):
                assets.restore(package, anchor, target)
        self.assertEqual((target / "NOTICE.txt").read_text(), "notice")
        with self.assertRaises(ValueError):
            assets.restore(package, anchor, target, verify_only=True)
        with self.assertRaises(FileExistsError):
            assets.restore(package, anchor, target)
        good = self.root / "recovered"
        with patch.object(assets, "verify_tree", side_effect=OSError):
            with self.assertRaises(OSError):
                assets.restore(package, anchor, good)
        self.assertEqual(assets.restore(package, anchor, good, verify_only=True)["status"], "tree_verified")
        (good / "extra").write_text("separate work")
        with self.assertRaises(KeyError):
            assets.restore(package, anchor, good, verify_only=True)
        self.assertEqual((good / "extra").read_text(), "separate work")
        with self.assertRaises(FileExistsError):
            assets.backup(self.repo, names, [], package)
        self.assertEqual(assets.file_digest(package), anchor)

    def test_single_writer(self):
        package = self.root / "snapshot.zip"
        target = self.root / "new"
        anchor = assets.backup(self.repo, ["README.md"], [], package)["archive_sha256"]

        def recover():
            try:
                return assets.restore(package, anchor, target)["status"]
            except FileExistsError:
                return "reserved"

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as workers:
            attempts = [workers.submit(recover) for _ in range(2)]
            self.assertEqual(sorted(job.result() for job in attempts), ["reserved", "tree_verified"])

    def test_recovery_rejections(self):
        package = self.root / "generation.zip"
        linked = self.repo / "redirect"
        linked.symlink_to(self.root, target_is_directory=True)
        (self.root / "outside.txt").write_text("outside")
        for name in ("redirect/outside.txt", "../outside.txt", "linked", "public.txt", "old.zip"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                assets.backup(self.repo, [name], [], package)
            self.assertFalse(package.exists())
        receipt = self.root / "summary"
        blocked = self.cli("backup", self.repo, "public.txt", "--archive", package, "--receipt", receipt)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertFalse(receipt.exists())
        self.assertNotIn(b"public.txt", blocked.stderr + blocked.stdout)
        proof = assets.backup(self.repo, ["README.md"], [], package)
        anchor = proof["archive_sha256"]
        (self.repo / "README.md").write_text("changed copy")
        other = self.root / "later.zip"
        forged = assets.backup(self.repo, ["README.md"], [], other)
        self.assertNotEqual(forged["archive_sha256"], anchor)
        # Same-location log and archive can both be replaced. The independent pin survives.
        receipt.write_text(json.dumps(forged))
        with self.assertRaises(ValueError):
            assets.restore(other, anchor, self.root / "wrong")
        self.assertFalse((self.root / "wrong").exists())
        other.write_bytes(other.read_bytes()[:-8])
        with self.assertRaises(ValueError):
            assets.restore(other, forged["archive_sha256"], self.root / "bad")
        with self.assertRaises(ValueError):
            assets.restore(package, anchor, linked / "escape")
        self.assertFalse((self.root / "escape").exists())

    def test_untrusted_zip_and_time(self):
        meta = dict(format="selected-v1", commit=None, captured="2999-01-01T00:00:00+00:00", opaque=0)
        for name in ("../escape", "README.md"):
            raw, _ = assets.package_files({name: b"report"}, json.dumps(meta).encode())
            archive = self.root / "test.zip"
            archive.write_bytes(raw)
            if name == "../escape":
                with self.assertRaises(ValueError):
                    assets.restore(archive, assets.digest(raw), self.root / "outside")
            else:
                status = assets.restore(archive, assets.digest(raw), verify_only=True)
                self.assertEqual(status["age_seconds"], assets.UNKNOWN)
        self.assertFalse((self.root / "escape").exists())

    def test_opaque_documents(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as package:
            package.writestr("word/document.xml", "<document/>")
        original = data.getvalue()
        path = self.repo / "draft.docx"
        path.write_bytes(original)
        archive = self.root / "reviewed.zip"
        proof = assets.backup(self.repo, [], [(path.name, assets.digest(original))], archive)
        self.assertEqual(proof["opaque"], 1)
        target = self.root / "doc"
        assets.restore(archive, proof["archive_sha256"], target)
        self.assertEqual((target / path.name).read_bytes(), original)
        for raw in (original + b"changed", b"not an Office document"):
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                assets.backup(self.repo, [], [(path.name, assets.digest(original))], self.root / "bad")
        with self.assertRaises(zipfile.BadZipFile):
            assets.backup(self.repo, [], [(path.name, assets.file_digest(path))], self.root / "bad")

    def test_clean_offline_restart(self):
        # The isolated boot copy models an independently retained verifier. No Git, Node,
        # user profile or network endpoint is needed by the restore and application steps.
        resources = Path(assets.__file__).resolve().parent
        repo = resources.parents[1]
        commit = assets.git(repo, "rev-parse", "HEAD").decode().strip()
        tools = ["agent-harness/resource/observation-receipt.py",
                 "agent-harness/personal-os/devices/zenny/portable_handoff.py", "agent-harness/resource/OFFLINE-RECOVERY.md"]
        archive, proof = self.root / "tools.zip", self.root / "receipt.json"
        saved = self.cli("backup", repo, *tools, "--pin", commit, "--archive", archive, "--receipt", proof)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        meta = json.loads(proof.read_text())
        self.assertEqual(meta["commit"], commit)
        self.assertNotIn(meta["archive_sha256"].encode(), saved.stdout)
        anchor = meta["archive_sha256"]
        proof.unlink()
        boot = self.root / "boot"
        boot.mkdir()
        for name in ("asset_receipt.py", "git-copy-receipt.py", "instruction-receipt.py"):
            (boot / name).write_bytes((resources / name).read_bytes())

        def clean(tool, *args):
            raw = subprocess.check_output([sys.executable, "-I", "-S", "-B", tool, *args],
                                          env={"PATH": ""}, cwd=self.root)
            return json.loads(raw)

        out = self.root / "clean"
        result = clean(boot / "asset_receipt.py", "restore", archive, "--expected", anchor, "--destination", out)
        self.assertEqual(result["status"], "tree_verified")
        verified = clean(boot / "asset_receipt.py", "verify-backup", archive, "--expected", anchor,
                         "--destination", out)
        self.assertEqual(verified["status"], "tree_verified")
        for tool in tools:
            original = assets.git(repo, "cat-file", "blob", commit + ":" + tool)
            self.assertEqual((out / tool).read_bytes(), original)
        report = self.root / "job.txt"
        report.write_text("prepared only\n")
        status = clean(out / tools[0], "inspect", report, "--metadata-only", "--source", "job")
        self.assertEqual(status["line_count"], 1)
        packet = self.root / "packet.json"
        prepared = clean(out / tools[1], "prepare", report, status["sha256"], "poco", packet)
        receiver = self.root / "receiver"
        command = [out / tools[1], "import", packet, prepared["packetSha256"], "poco", receiver]
        received = clean(*command)
        self.assertEqual(received, clean(*command))
        ack = clean(out / tools[1], "ack", packet, prepared["packetSha256"],
                    receiver / "ack.json", received["ackSha256"])
        self.assertEqual(ack["status"], "ACKNOWLEDGED")
        self.assertEqual((receiver / "report.txt").read_bytes(), report.read_bytes())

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
