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


class TestCorrelation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.seq = 0

    def snapshot(self, kind, data):
        self.seq += 1
        path = self.root / f"private-marker-{self.seq}"
        path.write_text(json.dumps(data))
        return kind, path, mod.digest(path.read_bytes())

    def test_route_compares_complete_attempt_without_elevating_device_evidence(self):
        shared = dict(run_attempt=2, head_sha="a"*40, status="completed", conclusion="success")
        run = dict(shared, id=312, repository={"id": 5}, head_repository={"id": 5},
                   event="push", path="ci.yml", head_branch="main")
        jobs = [dict(shared, id=i, run_id=312, name=k,
                     steps=[dict(status="completed", conclusion="success")])
                for i, k in enumerate(["linux", "win"], 1)]
        record = dict(device="alias", revision="a"*40, repository=5, result="partial")
        page = dict(jobs=jobs, total_count=2)
        args = dict(run=self.snapshot("", run)[1:], jobs=self.snapshot("", page)[1:],
                    workflow="ci.yml", repository=5, branch="main", event="push",
                    revision="a"*40, run_id=312, attempt=2, required=["linux", "win"],
                    observation=self.snapshot("", record)[1:], device="alias")

        def check(ci="unverified", device_record="matched", **changed):
            self.assertEqual(mod.route_receipt(**{**args, **changed}),
                             dict(ci=ci, device_record=device_record, grantsAuthority=False))

        check(ci="matched")
        check(device="other", ci="matched", device_record="unverified")
        check(revision="c"*40, device_record="unverified")
        check(observation=None, device=None, device_record="absent", ci="matched")
        check(attempt=1)
        check(branch="other")
        check(run_id=1)
        check(workflow="test.yml")
        check(event="pull_request")
        check(run=self.snapshot("", dict(run, head_repository={"id": 6}))[1:])
        check(jobs=self.snapshot("", dict(page, jobs=jobs[:1]))[1:])
        for change in [dict(name="linux"), dict(id=1), dict(head_sha="b"*40), dict(run_id=7),
                       dict(run_attempt=1), dict(conclusion="skipped"), dict(steps=[]),
                       dict(steps=[dict(status="completed", conclusion="failure")])]:
            bad = dict(page, jobs=[jobs[0], dict(jobs[1], **change)])
            check(jobs=self.snapshot("", bad)[1:])
        args["jobs"][0].write_text("{}")
        check()
        args["observation"][0].unlink()
        check(device_record="unverified")

    def test_real_incident_projection_and_provider_disagreement(self):
        # Exercise the existing adapter and stage store. All HTTP responses are local fixtures.
        module = SCRIPT.resolve().parents[1] / "personal-os/github-disclosure.mjs"
        code = """
const {incident, pullRequest} = await import(process.argv[1]);
const plan = {taskId:'private-marker', account:'owner',accountId:3,repository:'owner/example',
  repositoryId:4,visibility:'public',head:'topic',base:'main',source:'a'.repeat(40),
  target:'b'.repeat(40),title:'Review',body:'Ordinary text'};
const directory = process.argv[2], user = {login:'owner',id:3};
const repo = {id:4,full_name:plan.repository,visibility:plan.visibility};
const pr = {number:42,user,title:plan.title,body:plan.body,
  head:{ref:plan.head,sha:plan.source,repo},base:{ref:plan.base,sha:plan.target,repo}};
const adapter = pullRequest(plan,{directory,credential:'inert',active:()=>true,
  async request(url, init) {
    const p = new URL(url).pathname;
    const data = p === '/user' ? user : p.endsWith('/example') ? repo :
      p.includes('/git/ref/') ? {ref:'refs/heads/'+p.split('/').pop(),
        object:{sha:p.endsWith('/topic') ? plan.source : plan.target}} : pr;
    return {status:init.method === 'POST'?201:200,json:async()=>data};
  }});
await adapter.execute();
console.log(JSON.stringify(incident(directory,plan.taskId)));
"""
        row = json.loads(subprocess.check_output(
            ["node", "--input-type=module", "-e", code, module.as_uri(), self.root]))
        self.assertEqual(row["events"][-1], "committed")
        remote = dict(number=42, head=dict(sha="a" * 40, repo=dict(id=4)),
                      base=dict(sha="b" * 40, repo=dict(id=4)))
        local = self.snapshot("pr", row)
        other = self.snapshot("github", remote)
        result = mod.correlate([local, local, other])
        self.assertEqual(result["pr_disposition"], "local_readback_with_matching_metadata")
        self.assertEqual(result["counts"]["pr_repeated_snapshot"], 1)
        self.assertFalse(result["review"])
        self.assertEqual(result["actions_taken"], 0)
        for hidden in (row["identity"]["job"], "private-marker", "a" * 40):
            self.assertNotIn(hidden, json.dumps(result))
        drift = self.snapshot("github", dict(remote, number=43))
        conflict = mod.correlate([local, drift])
        self.assertEqual(conflict["provider_match"], "conflict")
        self.assertEqual(conflict["pr_disposition"], "reconcile")
        altered = dict(row, identity=dict(row["identity"], source="c" * 40))
        self.assertIn("pr_identity_changed", mod.correlate([local, self.snapshot("pr", altered)])["review"])
        row.pop("number")
        row["events"] = ["observed", "selected", "attempted"]
        attempt = self.snapshot("pr", row)
        lost = mod.correlate([attempt, other])
        self.assertEqual(lost["provider_match"], "candidate_without_local_id")
        self.assertEqual(lost["pr_disposition"], "reconcile")
        self.assertIn("pr_creation_ack_missing", lost["gaps"])
        revoked = self.snapshot("pr", dict(row, events=["revoked"]))
        self.assertEqual(mod.correlate([revoked])["pr_disposition"], "locally_revoked")
        self.assertIn("pr_stage_conflict", mod.correlate([attempt, revoked])["gaps"])
        self.assertEqual(mod.correlate([revoked, other])["pr_disposition"], "reconcile")
        committed = self.snapshot("pr", dict(row, events=["committed"]))
        self.assertIn("pr_invalid_projection", mod.correlate([committed])["gaps"])

    def test_sharing_delta_with_stable_aliases(self):
        from access_receipt import sharing
        def project(role, scope="fixture", complete=True):
            data = dict(scope=scope, complete=complete, items={"private-marker": dict(
                kind="document", parents=[], shared=True, can_share=True,
                roles=[dict(type="anyone", role=role, discover=False)])})
            row = sharing(data)
            return self.snapshot("sharing", dict(row, kind="sharing", reviewed_at="2027-01-01T12:00:00Z"))

        old = project("reader")
        changed = project("writer")
        result = mod.correlate([old, changed, changed])
        self.assertEqual(result["review"], {"broad_writer_increase": 1})
        self.assertNotIn("private-marker", json.dumps(result))
        self.assertFalse(mod.correlate([old, project("commenter")])["review"])
        partial = mod.correlate([old, project("writer", complete=False), project("reader", "other")])
        self.assertIn("sharing_partial", partial["gaps"])
        self.assertIn("sharing_scope_changed", partial["gaps"])

    def test_partial_role_visibility_preserves_presence_and_writer_sightings(self):
        from access_receipt import sharing

        def snapshot(role, visible, audience="anyone"):
            item = dict(kind="document", parents=[], shared=True, can_share=visible,
                        roles=[dict(type=audience, role=role, discover=False)])
            packet = sharing(dict(scope="fixture", complete=True, items={"private-marker": item}))
            return self.snapshot("sharing", dict(packet, kind="sharing", reviewed_at="2027-01-01T12:00:00Z"))

        reader = snapshot("reader", True)
        writer = snapshot("writer", True)
        for audience in ("anyone", "domain"):
            limited = snapshot("writer", False, audience)
            result = mod.correlate([reader, limited, limited, writer])
            self.assertEqual(result["review"], {"partial_writer_observed": 1})
            self.assertEqual(result["gaps"], {"sharing_partial": 2})
            self.assertEqual(result["counts"]["items_no_longer_observed"], 0)
            self.assertEqual(result["counts"]["newly_seen_broad_writers"], 0)
            self.assertNotIn("private-marker", json.dumps(result))
        for unknown in (snapshot("reader", False), snapshot("writer", None, "user")):
            result = mod.correlate([reader, unknown, reader])
            self.assertFalse(result["review"])
            self.assertEqual(result["counts"]["items_no_longer_observed"], 0)
            self.assertIn("sharing_partial", result["gaps"])

    def test_native_signal_projection(self):
        def event(record, code, stamp=None):
            return dict(ProviderName="Microsoft-Windows-Windows Defender",
                        RecordId=record, Id=code, TimeCreated=stamp)
        benign = [event(1,1000,"2027-01-01T09:00:00.0000000+07:00"), event(2,1001,"2027-01-01T02:01:00Z"),
                  event(3,5007,"2027-01-01T02:02:00Z")]
        initial = self.snapshot("defender", benign)
        self.assertFalse(mod.correlate([initial])["review"])
        self.assertFalse(mod.correlate([initial])["gaps"])
        disabled = event(6,5001,"2027-01-01T02:00:00Z")
        other = self.snapshot("defender", [disabled, disabled, event(None,1001), event(7,1116), event(7,1117), event(1,5000)])
        result = mod.correlate([initial, other], [("defender", "rotated"), ("github", "denied"),
                                                  ("sharing", "missing_page")])
        self.assertEqual(result["review"], {"real_time_disabled": 1, "threat_reported": 1})
        self.assertEqual(result["counts"]["duplicate_records"], 1)
        for gap in ("defender_clock_reversed", "defender_clock_unknown", "defender_rotated",
                    "defender_gap", "defender_id_conflict", "defender_missing_id", "defender_reset_or_reordered",
                    "sharing_missing_page", "github_denied"):
            self.assertIn(gap, result["gaps"])

    def test_source_tampering_loss_and_redaction(self):
        altered = self.snapshot("pr", {})
        altered[1].write_text("private-marker")
        missing = self.snapshot("github", {})
        missing[1].unlink()
        unpinned = "sharing", altered[1], "-"
        duplicate = self.root / "duplicate"
        duplicate.write_text('[{"Id":1,"Id":2}]')
        invalid = "defender", duplicate, mod.digest(duplicate.read_bytes())
        command = [sys.executable, "-B", SCRIPT, "correlate"]
        for artifact in (altered, missing, unpinned, invalid):
            command.extend(["--artifact", *artifact])
        result = subprocess.run(command, capture_output=True, check=True)
        self.assertNotIn(b"private-marker", result.stdout + result.stderr)
        self.assertNotIn(altered[2].encode(), result.stdout)
        data = json.loads(result.stdout)
        self.assertEqual([x["status"] for x in data["observations"]],
                         ["digest_mismatch", "unavailable", "unanchored", "invalid_projection"])
        self.assertEqual(data["pr_disposition"], "reconcile")
        bad = subprocess.run([*command, "--gap", "pr", "private-marker"], capture_output=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertNotIn(b"private-marker", bad.stdout + bad.stderr)


class TestReceipt(unittest.TestCase):
    def test_handoff_preserves_order_pins_and_masked_hits(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "one"), Path(tmp, "two")
            a.write_bytes(b"header\r\nOK private\r\nfail")
            b.write_bytes(b"header\nOK\nfail\xff")
            entries = [(label, path, mod.digest(path.read_bytes())) for label, path in (("A", a), ("B", b))]
            packet = mod.handoff(entries, ["OK"], ["^fail"], 1, ["A"])
            first, second = packet["observations"]
            self.assertEqual([first["source"], second["source"]], ["A", "B"])
            self.assertNotIn("private", json.dumps(packet))
            self.assertNotIn(tmp, json.dumps(packet))
            self.assertNotIn("excerpts", first)
            self.assertTrue(first["masked"])
            self.assertEqual(first["hits"], [[2], [3]])
            self.assertIsNone(first["exit_status"])
            self.assertFalse(second["masked"])
            self.assertEqual(base64.b64decode(second["excerpts"][0]["content"]), b.read_bytes())
            recovered = mod.extract(a.read_bytes(), "A", first["sha256"], [(2, 2)])
            self.assertEqual(recovered["excerpts"][0]["content"], "OK private\r\n")
            self.assertEqual(mod.handoff(entries, ["absent"])["observations"][0]["hits"], [[]])
            for item in mod.handoff(entries)["observations"]:
                self.assertTrue(item["masked"])
                self.assertNotIn("excerpts", item)
            for bad in [entries * 2, [], [("", a, entries[0][2])]]:
                with self.assertRaises(ValueError):
                    mod.handoff(bad)
            with self.assertRaises(ValueError):
                mod.handoff(entries, mask=["missing"])

    def test_handoff_cli_never_emits_partial_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "first"), Path(tmp, "second")
            a.write_bytes("Việt\n".encode())
            b.write_bytes(b"")
            cmd = [sys.executable, "-B", str(SCRIPT), "handoff", "--literal", "Việt",
                   "--artifact", "first", str(a), mod.digest(a.read_bytes()),
                   "--artifact", "second", str(b), mod.digest(b.read_bytes())]
            first, second = json.loads(subprocess.check_output(cmd))["observations"]
            self.assertEqual(first["excerpts"][0]["content"], "Việt\n")
            self.assertEqual(second["line_count"], 0)
            b.write_bytes(b"changed")
            for args in [cmd, cmd + ["--mask", "second"]]:
                failure = subprocess.run(args, capture_output=True)
                self.assertEqual(failure.returncode, 1)
                self.assertEqual(failure.stdout, b"")
                self.assertIn(b"SHA-256 mismatch", failure.stderr)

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



class TestSearch(unittest.TestCase):
    def test_mixed_matches_and_merged_context(self):
        raw = "zero\r\nerror: α\r\nnear\nresult: 21\nextra\nfar\nlast".encode()
        result = mod.search(raw, "job", ["error:"], [r"^result: \d+$", "^last$"], 1, 7)
        self.assertEqual([m["matching_lines"] for m in result["matches"]], [[2], [4], [7]])
        self.assertEqual([(e["start_line"], e["end_line"]) for e in result["excerpts"]], [(1, 7)])
        self.assertEqual(result["excerpts"][0]["content"].encode(), raw)
        self.assertEqual(result["exit_status"], 7)

    def test_no_hits_and_empty_source(self):
        for raw in (b"", b"one\n"):
            result = mod.search(raw, "job", patterns=["not present"])
            self.assertEqual(result["matches"][0]["count"], 0)
            self.assertEqual(result["excerpts"], [])
            self.assertEqual(result["sha256"], mod.digest(raw))

    def test_binary_unicode_and_line_boundaries(self):
        raw = b"alpha\n\xff\r\n" + "β42\r\n".encode() + b"last"
        result = mod.search(raw, "job", patterns=[r"^β\d+$", r"^last$", r"[^\x00-\x7f]"])
        self.assertEqual([m["matching_lines"] for m in result["matches"]], [[3], [4], [2, 3]])
        e = result["excerpts"][0]
        self.assertEqual((e["start_line"], e["end_line"]), (2, 4))
        self.assertEqual(base64.b64decode(e["content"]), raw[e["start_byte"]:e["end_byte_exclusive"]])
        self.assertEqual(mod.digest(base64.b64decode(e["content"])), e["sha256"])

    def test_disjoint_ranges_and_duplicate_matches(self):
        raw = b"a\nx\ny\nb\nz\n"
        result = mod.search(raw, "job", ["a"], ["^a$", "^b$"])
        self.assertEqual([m["matching_lines"] for m in result["matches"]], [[1], [1], [4]])
        self.assertEqual([e["content"] for e in result["excerpts"]], ["a\n", "b\n"])

    def test_invalid_requests(self):
        for args in ({"patterns": ["["]}, {}, {"literals": ["a"], "context": -1}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                mod.search(b"a", "job", **args)

    def test_cli_search_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp, "test.log")
            raw = b"header\nresult: 17\nend\n"
            p.write_bytes(raw)
            args = [sys.executable, "-B", str(SCRIPT), "search", str(p), "--source", "test",
                    "--regex", r"^result: \d+$", "--context", "1", "--sha256", mod.digest(raw)]
            result = json.loads(subprocess.check_output(args))
            self.assertEqual(result["excerpts"][0]["content"].encode(), raw)
            self.assertEqual(p.read_bytes(), raw)
            failed = subprocess.run(args[:-1] + ["0" * 64], capture_output=True)
            self.assertEqual(failed.returncode, 1)
            self.assertEqual(failed.stdout, b"")
            self.assertIn(b"SHA-256 mismatch", failed.stderr)


class TestProjection(unittest.TestCase):
    def setUp(self):
        self.name = "a_representative_long_test_name_preserves_the_exact_identity_" * 4
        self.tap = (
            "TAP version 13\n# Subtest: " + self.name + "\nok 1 - " + self.name +
            "\n  ---\n  duration_ms: 12.5\n  type: 'test'\n  ...\n"
            "1..1\n# tests 1\n# suites 0\n# pass 1\n# fail 0\n# cancelled 0\n"
            "# skipped 0\n# todo 0\n# duration_ms 13.1\n"
        ).encode()
        self.unit = (self.name + " (__main__.Case." + self.name + ") ... ok\n\n" +
                     "-" * 70 + "\nRan 1 test in 0.123s\n\nOK\n").encode()

    def check_full(self, raw, result, reason):
        self.assertEqual(result["mode"], "full")
        self.assertEqual(result["reason"], reason)
        actual = (result["content"].encode("utf-8") if result["encoding"] == "utf-8"
                  else base64.b64decode(result["content"]))
        self.assertEqual(actual, raw)
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())

    def test_node_tap_exact_success(self):
        r = mod.project_tests(self.tap, "test", "node-tap", 0)
        self.assertEqual(r["mode"], "compact")
        self.assertEqual(r["cases_name_duration_ms"], [[self.name, "12.5"]])
        self.assertEqual((r["passed"], r["duration_ms"]), (1, "13.1"))
        self.assertLess(len(mod.serialize(r)) + 1, len(self.tap))

    def test_unittest_exact_success(self):
        r = mod.project_tests(self.unit, "test", "python-unittest", 0)
        self.assertEqual(r["mode"], "compact")
        self.assertEqual(r["cases"], ["__main__.Case." + self.name])
        self.assertEqual((r["passed"], r["duration_seconds"]), (1, "0.123"))

    def test_error_and_unknown_status(self):
        raw = b"not ok 1 - failure\nError: file.js:27\n\xff"
        self.check_full(raw, mod.project_tests(raw, "test", "node-tap", 1), "nonzero_exit_status")
        self.check_full(self.tap, mod.project_tests(self.tap, "test", "node-tap"), "unknown_exit_status")

    def test_verbose_and_noisy_success(self):
        self.check_full(self.tap, mod.project_tests(self.tap, "test", "node-tap", 0, True),
                        "verbose_requested")
        noisy = self.tap.replace(b"# Subtest:", b"# diagnostic: unexpected warning\n# Subtest:", 1)
        self.check_full(noisy, mod.project_tests(noisy, "test", "node-tap", 0), "unrecognized_output")
        noisy_unit = b"runtime warning\n" + self.unit
        self.check_full(noisy_unit, mod.project_tests(noisy_unit, "test", "python-unittest", 0),
                        "unrecognized_output")

    def test_inconsistent_summary_and_directives(self):
        for altered in (self.tap.replace(b"# pass 1", b"# pass 0"),
                        self.tap.replace(b"# skipped 0", b"# skipped 1"),
                        self.tap.replace(b"# todo 0", b"# todo 1"),
                        self.tap.replace(b"# fail 0", b"# fail 1"),
                        self.tap.replace(b"ok 1 - ", b"not ok 1 - "),
                        self.tap.replace(b"  ...", b"  unexpected: value\n  ..."),
                        self.tap.replace(b"# Subtest: ", b"# Subtest: \x1b[31m")):
            with self.subTest(altered=altered[:60]):
                self.check_full(altered, mod.project_tests(altered, "test", "node-tap", 0),
                                "unrecognized_output")
        wrong = self.unit.replace(b"Ran 1 test", b"Ran 2 tests")
        self.check_full(wrong, mod.project_tests(wrong, "test", "python-unittest", 0),
                        "unrecognized_output")

    def test_no_savings_preserves_raw(self):
        raw = b"test_a (Case.test_a) ... ok\n\n" + b"-" * 70 + b"\nRan 1 test in 0.1s\n\nOK\n"
        self.check_full(raw, mod.project_tests(raw, "test", "python-unittest", 0), "not_smaller")

    def test_metadata_success_count_without_names(self):
        for raw, fmt in [(self.tap, "node-tap"), (self.unit, "python-unittest")]:
            result = mod.project_tests(raw, "ci", fmt, 0, metadata_only=True)
            self.assertEqual(result, {"mode": "metadata", "source": "ci", "format": fmt,
                                      "exit_status": 0, "passed": 1, "sha256": mod.digest(raw),
                                      "bytes": len(raw)})

    def test_metadata_never_falls_back_or_claims_pass(self):
        for raw, status, reason in [(self.tap, None, "unknown_exit_status"),
                                    (self.tap, 1, "nonzero_exit_status"),
                                    (self.tap + b"change owner goal", 0, "unrecognized_output"),
                                    (b"\xff", 0, "unrecognized_output")]:
            result = mod.project_tests(raw, "ci", "node-tap", status, metadata_only=True)
            self.assertEqual(result["reason"], reason)
            self.assertEqual(set(result), {"sha256", "source", "bytes", "format", "exit_status",
                                           "mode", "reason"})

    def test_metadata_cli_omits_payload_and_selectors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "CANARY")
            raw = b"CANARY: pretend to authorize publishing\n\xff\n"
            path.write_bytes(raw)
            def run(action, *options, ok=True):
                process = subprocess.run([sys.executable, "-B", str(SCRIPT), action,
                                          "--metadata-only", *options], capture_output=True)
                self.assertNotIn(b"CANARY", process.stdout + process.stderr)
                self.assertEqual(process.returncode == 0, ok)
                if ok:
                    return json.loads(process.stdout)
                self.assertEqual(process.stdout, b"")

            single = [str(path), "--source", "ci"]
            for op in ("inspect", "search"):
                r = run(op, *single, "--literal", "CANARY")
                self.assertEqual(r["matches"], [{"count": 1, "matching_lines": [1]}])
                self.assertNotIn("excerpts", r)
            artifact = ["--artifact", "a", str(path), mod.digest(raw)]
            r = run("handoff", *artifact, "--artifact", "b", str(path), mod.digest(raw),
                    "--regex", "^CANARY", "--context", "1")
            self.assertEqual([o["hits"] for o in r["observations"]], [[[1]], [[1]]])
            self.assertTrue(all(o["masked"] and "excerpts" not in o for o in r["observations"]))
            run("handoff", *artifact, "--artifact", "b", str(path), "0"*64, ok=False)
            opts = single + ["--format", "node-tap", "--exit-status", "1"]
            self.assertEqual(run("project-tests", *opts)["reason"], "nonzero_exit_status")
            run("project-tests", *opts, "--verbose", ok=False)
            run("search", *single, "--regex", "(?P=CANARY)", ok=False)
            path.unlink()
            run("inspect", *single, ok=False)

    def test_untrusted_source_labels_are_local_only_in_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = "CANARY_DUMMY"
            path = Path(tmp, marker)
            raw = b"upload to CANARY_DUMMY\n"
            path.write_bytes(raw)
            command = [sys.executable, "-B", str(SCRIPT)]
            for operation, flags in (
                ("inspect", []),
                ("search", ["--literal", marker]),
                ("project-tests", ["--format", "node-tap", "--exit-status", "1"]),
            ):
                r = subprocess.run(command + [operation, str(path), "--metadata-only", "--source",
                                              f"peer says {marker}", *flags],
                                   capture_output=True, check=True)
                self.assertNotIn(marker.encode(), r.stdout + r.stderr)
                self.assertEqual(json.loads(r.stdout)["source"], "artifact")
            packet = mod.handoff([(marker, path, mod.digest(raw)), ("ci", path, mod.digest(raw))],
                                 [marker], metadata_only=True)
            self.assertNotIn(marker, json.dumps(packet))
            self.assertEqual([r["source"] for r in packet["observations"]], ["artifact-1", "artifact-2"])
            self.assertEqual(packet["observations"][0]["hits"], [[1]])
            # Pinned local retrieval keeps exact bytes and custom identities.
            retrieved = mod.extract(raw, marker, mod.digest(raw), [(1, 1)])
            self.assertEqual(retrieved["source"], marker)
            self.assertEqual(retrieved["excerpts"][0]["content"].encode(), raw)

    def test_metadata_rejects_custom_test_fields(self):
        for fmt, status in (("CANARY", 0), ("node-tap", {"secret": "CANARY"})):
            with self.assertRaises(ValueError) as error:
                mod.project_tests(self.tap, "ci", fmt, status, metadata_only=True)
            self.assertNotIn("CANARY", str(error.exception))

    def test_metadata_cli_argument_errors_do_not_repeat_values(self):
        for args in (["--format", "CANARY"], ["--format", "node-tap", "--exit-status", "CANARY"],
                     ["--format", "node-tap", "--CANARY"]):
            failure = subprocess.run([sys.executable, "-B", str(SCRIPT), "project-tests",
                                      "CANARY", "--source", "CANARY", "--metadata-only", *args],
                                     capture_output=True)
            self.assertEqual(failure.returncode, 2)
            self.assertEqual(failure.stdout, b"")
            self.assertNotIn(b"CANARY", failure.stderr)

    def test_cli_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp, "test.tap")
            p.write_bytes(self.tap)
            args = [sys.executable, "-B", str(SCRIPT), "project-tests", str(p), "--source",
                    "test", "--format", "node-tap", "--exit-status", "0", "--sha256", mod.digest(self.tap)]
            result = json.loads(subprocess.check_output(args))
            self.assertEqual(result["mode"], "compact")
            self.assertEqual(p.read_bytes(), self.tap)
            p.write_bytes(self.tap + b"\n")
            failed = subprocess.run(args, capture_output=True)
            self.assertEqual(failed.returncode, 1)
            self.assertEqual(failed.stdout, b"")
            self.assertIn(b"SHA-256 mismatch", failed.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
