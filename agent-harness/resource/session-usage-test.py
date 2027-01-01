import importlib.util
import json
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("session_usage", Path(__file__).with_name("session-usage.py"))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def t(i):
    return f"2026-12-29T00:00:{i:02d}Z"


def codex_usage(n):
    return dict(zip(audit.CODEX, (n, n//2, n//4, n//8, n+n//4)))


def event(i, total, last=None):
    return {"timestamp": t(i), "type": "event_msg", "payload": {"type": "token_count", "info": {
        "total_token_usage": codex_usage(total),
        "last_token_usage": codex_usage(last) if last is not None else None,
    }, "rate_limits": {"secret": "do not emit"}}}


def claude_usage(n):
    return dict(zip(audit.CLAUDE, (n, n*2, n*3, n*4)))


def message(i, ident, n, stop="end_turn", session="session-private"):
    return {"timestamp": t(i), "type": "assistant", "sessionId": session,
            "message": {"id": ident, "model": "test", "usage": claude_usage(n),
                        "stop_reason": stop, "content": [{"text": "private body"}]}}


class UsageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, *values):
        with (self.root/name).open("w", encoding="utf-8") as f:
            for value in values:
                f.write((json.dumps(value) if not isinstance(value, str) else value)+"\n")

    def test_codex_duplicate_cumulative_and_cross_file_session(self):
        meta = {"type": "session_meta", "payload": {"id": "private-codex-id"}}
        self.write("a.jsonl", meta, event(1, 8, 8), event(2, 8, 8), "invalid")
        self.write("b.jsonl", meta, event(3, 32, 24), event(4, 32), {"type": "event_msg", "payload": {"type": "token_count"}})
        result = audit.codex(self.root)
        self.assertEqual(result["sessions_with_usage"], 1)
        self.assertEqual(result["coverage"]["distinct_cumulative_snapshots"], 2)
        self.assertEqual(result["coverage"]["repeated_cumulative_snapshots"], 2)
        self.assertEqual(result["coverage"]["invalid_json"], 1)
        self.assertEqual(result["latest_cumulative_snapshot"]["usage"], codex_usage(32))
        self.assertEqual(result["paired_last_usage"]["first_observed_sum"], {**codex_usage(8), "cache_write_input_tokens": None})
        self.assertEqual(result["paired_last_usage"]["latest_observed_sum"], {**codex_usage(24), "cache_write_input_tokens": None})
        self.assertIsNone(result["model_calls"])
        for secret in ("private-codex-id", "do not emit", str(self.root)):
            self.assertNotIn(secret, json.dumps(result))

    def test_codex_window_is_snapshot_not_delta(self):
        self.write("a.jsonl", event(1, 8, 8), event(2, 32, 24), event(3, 64, 32))
        result = audit.codex(self.root, audit.timestamp(t(2)), audit.timestamp(t(3)))
        self.assertEqual(result["coverage"]["events_in_window"], 1)
        self.assertEqual(result["latest_cumulative_snapshot"]["usage"], codex_usage(32))
        self.assertEqual(result["paired_last_usage"]["sessions_with_pairs"], 0)

    def test_claude_latest_complete_and_incomplete_messages(self):
        self.write("a.jsonl", message(1, "a", 1, None), message(2, "a", 2),
                   message(3, "b", 3), message(4, "c", 4, None))
        self.write("b.jsonl", message(1, "a", 1), message(5, "d", 5),
                   message(6, "d", 6, None))
        result = audit.claude(self.root)
        self.assertEqual(result["completed_messages"], 2)
        self.assertEqual(result["coverage"]["repeated_message_rows"], 3)
        self.assertEqual(result["coverage"]["provisional_messages"], 2)
        self.assertEqual(result["completed_usage_totals"], claude_usage(5))
        self.assertEqual(result["paired_completed_messages"]["first_observed_sum"], claude_usage(2))
        self.assertEqual(result["paired_completed_messages"]["latest_observed_sum"], claude_usage(3))
        self.assertNotIn("private", json.dumps(result))
        self.assertIsNone(result["model_calls"])

    def test_claude_only_skips_codex_and_preserves_window(self):
        from unittest.mock import patch
        import io
        self.write("a.jsonl", message(1, "a", 3), message(2, "a", 5), message(3, "b", 7))
        args = ["session-usage.py", "--claude-only", "--claude-root", str(self.root),
                "--since", t(2), "--until", t(3)]
        with patch.object(sys, "argv", args), patch.object(sys, "stdout", io.StringIO()) as output, \
                patch.object(audit, "codex", side_effect=AssertionError("unexpected Codex scan")):
            audit.main()
        result = json.loads(output.getvalue())
        self.assertEqual(set(result), {"scope", "claude"})
        self.assertEqual(result["claude"]["completed_usage_totals"], claude_usage(5))
        self.assertNotIn("private", output.getvalue())

    def test_first_parent_separate_from_sidechains_and_resume(self):
        self.write("parent.jsonl", {**message(1, "worker", 7), "isSidechain": True},
                   message(2, "a", 1, None), message(3, "a", 2), message(5, "b", 8))
        self.write("singleton.jsonl", message(4, "c", 3, session="other-private"))
        (self.root/"subagents").mkdir()
        self.write("subagents/agent.jsonl", message(1, "worker2", 4))
        result = audit.claude(self.root, starts=True)
        self.assertEqual([x["logical_input"] for x in result["first_observed"]], [12, 18])
        self.assertEqual(result["first_observed"][0]["output_tokens"], 8)
        self.assertEqual(result["sidechain_usage"], claude_usage(11))
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn(str(self.root), json.dumps(result))
        cli = subprocess.check_output([sys.executable, audit.__file__, "--claude-starts",
                                       "--claude-root", str(self.root), "--since", t(3), "--until", t(5)])
        data = json.loads(cli)["claude_starts"]
        self.assertEqual([x["logical_input"] for x in data["first_observed"]], [18])
        self.assertIsNone(data["sidechain_usage"])

    def test_no_substitution_for_unresolved_start(self):
        missing = message(1, "a", 3)
        del missing["message"]["usage"]
        self.write("a.jsonl", missing, message(2, "b", 2), message(3, "c", 4, None, "other"))
        result = audit.claude(self.root, starts=True)
        self.assertEqual(result["first_observed"], [])
        self.assertEqual(result["coverage"]["unresolved_first_messages"], 2)

    def test_claude_window_after_dedup(self):
        self.write("a.jsonl", message(1, "a", 1), message(3, "a", 3), message(2, "b", 2))
        result = audit.claude(self.root, None, audit.timestamp(t(3)))
        self.assertEqual(result["completed_messages"], 1)
        self.assertEqual(result["completed_usage_totals"], claude_usage(2))

    def test_unknown_missing_and_invalid_fields(self):
        a = message(1, "a", 1)
        del a["message"]["usage"]["cache_read_input_tokens"]
        b = message(2, "b", 2)
        b["message"]["usage"]["input_tokens"] = True
        self.write("a.jsonl", a, b)
        result = audit.claude(self.root)
        self.assertEqual(result["coverage"]["incomplete_usage_messages"], 2)
        self.assertIsNone(result["completed_usage_totals"])
        self.assertIsNone(audit.codex(self.root/"missing")["latest_cumulative_snapshot"])
        self.assertFalse(audit.codex(self.root/"missing")["root_available"])

    def test_optional_cache_write_is_observed_not_assumed(self):
        a, b = event(1, 8, 8), event(2, 32, 24)
        for r, n in ((a, 2), (b, 4)):
            r["payload"]["info"]["total_token_usage"]["cache_write_input_tokens"] = n
            r["payload"]["info"]["last_token_usage"]["cache_write_input_tokens"] = n
        self.write("a.jsonl", a, b)
        result = audit.codex(self.root)
        self.assertEqual(result["coverage"]["last_cache_write_observed"], 2)
        self.assertEqual(result["paired_last_usage"]["latest_observed_sum"]["cache_write_input_tokens"], 4)
        self.assertEqual(result["latest_cumulative_snapshot"]["usage"]["cache_write_input_tokens"], 4)

    def tool(self, i, ident, value, result=False, custom=True, name="exec"):
        family = "custom_tool" if custom else "function"
        kind = family + ("_call_output" if result else "_call")
        payload = {"type": kind, "call_id": ident}
        if result:
            payload["output"] = value
        else:
            payload["name"] = name
            payload["input" if custom else "arguments"] = value
        return {"timestamp": t(i), "type": "response_item", "payload": payload}

    def test_codex_tool_pairs_repeats_and_private_payloads(self):
        meta = {"type": "session_meta", "payload": {"id": "private-id"}}
        req = self.tool(1, "private-call", "private-argument")
        res = self.tool(2, "private-call", [{"type": "text", "text": "private-output"}], result=True)
        self.write("a.jsonl", meta, req, res,
                   self.tool(3, "b", "private-argument"), self.tool(4, "b", res["payload"]["output"], result=True),
                   self.tool(5, "c", "private-argument"), self.tool(6, "c", "different", result=True),
                   {"type": "event_msg", "payload": {"type": "exec_command_end", "call_id": "private-call"}})
        self.write("b.jsonl", meta, req, res)
        other = {"type": "session_meta", "payload": {"id": "other-session"}}
        self.write("c.jsonl", other, req, res)
        d = audit.codex_tools(self.root)
        ranked = audit.codex_tools(self.root, largest=2)
        top = ranked.pop("largest_results")
        self.assertEqual(ranked, d)
        self.assertEqual([r["output_payload_bytes"] for r in top],
                         [d["totals"]["largest_output_payload_bytes"]] * 2)
        self.assertNotIn("private", json.dumps(top))
        self.assertEqual(d["totals"]["calls"], 4)
        self.assertEqual(d["totals"]["paired_result_identities"], 4)
        self.assertEqual(d["totals"]["repeated_exact_input_calls"], 2)
        self.assertEqual(d["totals"]["repeated_exact_input_output_calls"], 1)
        self.assertEqual(d["totals"]["input_payload_bytes"], 4 * len("private-argument"))
        raw = json.dumps(res["payload"]["output"], sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True).encode("ascii")
        self.assertEqual(d["totals"]["output_payload_bytes"], 3 * len(raw) + len("different"))
        self.assertEqual(d["coverage"]["repeated_request_rows"], 1)
        self.assertEqual(d["coverage"]["repeated_result_rows"], 1)
        self.assertEqual(d["sessions_with_calls"], 2)
        for secret in ("private", "other-session", str(self.root)):
            self.assertNotIn(secret, json.dumps(d))
        self.assertIsNone(d["provider_model_calls"])
        self.assertIsNone(d["underlying_tool_calls"])

    def test_output_bytes_without_largest(self):
        self.write("a.jsonl", self.tool(1, "a", "x"), self.tool(2, "a", "abc", result=True),
                   self.tool(3, "b", "x"), self.tool(4, "b", "abc", result=True),
                   self.tool(5, "c", "x", name="other"), self.tool(6, "c", "xy", result=True),
                   self.tool(7, "d", "x", name="missing"))
        report = audit.codex_tools(self.root)
        self.assertEqual(report["totals"]["output_bytes_without_largest"], 5)
        self.assertEqual({r["name"]: r["output_bytes_without_largest"] for r in report["tools"]},
                         {"exec": 3, "other": 0, "missing": None})

    def test_output_bytes_without_largest_unmeasured(self):
        self.write("a.jsonl", self.tool(1, "a", "x"))
        self.assertIsNone(audit.codex_tools(self.root)["totals"]["output_bytes_without_largest"])

    def test_tool_window_and_incomplete_pairs(self):
        self.write("a.jsonl", self.tool(1, "a", "x"), self.tool(3, "a", "y", result=True),
                   self.tool(2, "b", "z"), self.tool(2, "orphan", "x", result=True),
                   self.tool(4, "outside", "x"))
        d = audit.codex_tools(self.root, audit.timestamp(t(1)), audit.timestamp(t(3)))
        self.assertEqual(d["totals"]["calls"], 2)
        self.assertEqual(d["totals"]["paired_result_identities"], 1)
        self.assertEqual(d["coverage"]["paired_results_outside_window"], 1)
        self.assertEqual(d["coverage"]["orphan_result_identities_in_window"], 1)
        self.assertEqual(d["coverage"]["missing_result_identities"], 1)
        self.assertEqual(d["coverage"]["file_identity_fallbacks"], 1)

    def test_tool_conflicting_identities_and_missing_payload(self):
        a = self.tool(1, "a", "x")
        b = self.tool(2, "b", "", custom=False, name="wait")
        del b["payload"]["arguments"]
        r = self.tool(3, "b", "", result=True, custom=False)
        del r["payload"]["output"]
        self.write("a.jsonl", a, self.tool(2, "a", "changed"),
                   b, r, self.tool(4, "c", "x"), self.tool(5, "c", "y", result=True),
                   self.tool(6, "c", "z", result=True), self.tool(7, None, "x"))
        d = audit.codex_tools(self.root)
        self.assertEqual(d["totals"]["calls"], 2)
        self.assertEqual(d["totals"]["calls_with_output"], 0)
        self.assertIsNone(d["totals"]["output_payload_bytes"])
        self.assertEqual(d["coverage"]["conflicting_request_identities"], 1)
        self.assertEqual(d["coverage"]["conflicting_result_identities"], 1)
        self.assertEqual(d["coverage"]["missing_input_payloads"], 1)
        self.assertEqual(d["coverage"]["missing_output_payloads"], 1)
        self.assertEqual(d["coverage"]["unorderable_or_unidentified_rows"], 1)

    def test_codex_tools_only_cli(self):
        self.write("a.jsonl", self.tool(1, "a", "x"), self.tool(2, "a", "y", result=True))
        result = subprocess.check_output([sys.executable, "-B", str(Path(__file__).with_name("session-usage.py")),
                                          "--codex-root", str(self.root),
                                          "--claude-root", str(self.root), "--codex-tools"])
        d = json.loads(result)
        self.assertEqual(set(d), {"scope", "codex_tools"})
        self.assertEqual(d["codex_tools"]["totals"]["calls"], 1)
        self.assertEqual(d["codex_tools"]["totals"]["output_payload_bytes"], 1)

    def test_decreasing_cumulative_is_not_inferred_usage(self):
        self.write("a.jsonl", event(1, 32, 8), event(2, 8, 8))
        result = audit.codex(self.root)
        self.assertEqual(result["coverage"]["decreasing_cumulative_transitions"], 1)
        self.assertEqual(result["latest_cumulative_snapshot"]["usage"], codex_usage(8))
        self.assertIsNone(result["model_calls"])


    def write_turns(self, name, values, sid="private-session"):
        self.write(name, {"type": "session_meta", "payload": {"id": sid}}, *values)

    @staticmethod
    def boundary(i, kind, ident):
        return {"timestamp": t(i), "type": "event_msg", "payload": {
            "type": kind, "turn_id": ident, "root_turn_id": ident, "duration_ms": 42,
            "last_agent_message": "private-answer"}}

    @staticmethod
    def context(i, ident):
        return {"timestamp": t(i), "type": "turn_context", "payload": {
            "turn_id": ident, "model": "test-model", "effort": "high", "cwd": "/private-path"}}

    def complete_turn(self, start, ident, total, last):
        return [self.boundary(start, "task_started", ident), self.context(start+1, ident),
                event(start+2, total, last), self.boundary(start+3, "task_complete", ident)]

    def test_turn_profile_deltas_markers_and_private_tool_pairs(self):
        first = self.complete_turn(1, "a", 8, 8)
        marker = {"type": "compacted", "payload": {"message": "private"}}
        call = self.tool(6, "private-id", "é", custom=False)
        result = self.tool(6, "private-id", "😀", result=True, custom=False)
        self.write_turns("a.jsonl", [*first, marker, self.boundary(5, "task_started", "b"),
                         self.context(6, "b"), call, call, result, result,
                         event(7, 24, 16), marker, event(8, 24, 16), event(9, 32, 8),
                         self.boundary(10, "task_complete", "b")])
        plain = audit.codex_turns(self.root)["turns"][0]
        self.assertNotIn("input_samples", plain)
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("session-usage.py")),
               "--codex-root", str(self.root), "--codex-turns", "--turn-profile", "--since", t(5)]
        raw = subprocess.check_output(cmd)
        self.assertNotIn(b"private", raw)
        turn, = json.loads(raw)["codex_turns"]["turns"]
        self.assertEqual(turn["tool_totals"], dict(calls=1, input_payload_bytes=2, output_payload_bytes=4))
        self.assertEqual((turn["compacted_rows_at_start"], turn["compacted_rows_at_end"]), (1, 2))
        self.assertEqual(turn["input_samples"], [
            dict(compacted_rows_before=1, input_tokens=16, cached_input_tokens=8, noncached_input_tokens=8),
            dict(compacted_rows_before=2, input_tokens=8, cached_input_tokens=4, noncached_input_tokens=4)])

    def limit_turn(self):
        rows = self.complete_turn(1, "a", 8, 8)
        rows[2]["payload"]["rate_limits"] = {
            "limit_id": "codex", "primary": {"window_minutes": 300, "used_percent": 100.0,
                                             "resets_at": int(audit.timestamp(t(20)).timestamp())}}
        rows[-1]["payload"]["error"] = {"codex_error_info": "usage_limit_exceeded",
                                        "message": "private error"}
        return rows

    def test_limit_reports_first_restart_even_if_interrupted(self):
        failed = self.limit_turn()
        self.write_turns("a.jsonl", failed + [self.boundary(25, "task_started", "b"),
                         self.context(26, "b"), *self.complete_turn(30, "c", 16, 8)])
        first, later = audit.codex_turns(self.root, profile=True)["turns"]
        self.assertEqual(first["usage_limit"], dict(window_minutes=300, reported_reset_in_ms=16000,
                                                    next_start_gap_ms=21000))
        self.assertIn("overlapping_turn", later["issues"])
        self.assertIsNone(later["usage_delta"])
        self.assertNotIn("private", json.dumps(first))
        self.assertNotIn("usage_limit", audit.codex_turns(self.root)["turns"][0])
        group = next(g for g in audit.codex_turn_summary(self.root, profile=True)["groups"]
                     if g["terminal"] == "error_reported")
        self.assertEqual((group["usage_limit_events"], group["limits_with_next_start"]), (1, 1))
        self.assertNotIn("next_start_gap_ms", group)
        window, = audit.codex_turns(self.root, until=audit.timestamp(t(25)), profile=True)["turns"]
        self.assertIsNone(window["usage_limit"]["next_start_gap_ms"])

    def test_limit_keeps_latest_codex_meter_separate(self):
        for name in ("premium", "codex"):
            with self.subTest(name=name):
                rows = self.limit_turn()
                rows.insert(-1, {"timestamp": t(3), "type": "event_msg", "payload": {
                    "type": "token_count", "rate_limits": {"limit_id": name}}})
                self.write_turns("a.jsonl", rows)
                record, = audit.codex_turns(self.root, profile=True)["turns"]
                expected = {"next_start_gap_ms": None}
                if name == "premium":
                    expected.update(window_minutes=300, reported_reset_in_ms=16000)
                self.assertEqual(record["usage_limit"], expected)

    def test_limit_requires_explicit_code_and_valid_boundary(self):
        for kind in ("meter", "text", "wrong_id", "aborted"):
            with self.subTest(kind=kind):
                rows = self.limit_turn()
                p = rows[-1]["payload"]
                if kind == "meter":
                    del p["error"]
                elif kind == "text":
                    p["error"] = {"message": "usage_limit_exceeded"}
                elif kind == "wrong_id":
                    p["turn_id"] = "unrelated"
                else:
                    p["type"] = "turn_aborted"
                self.write_turns("a.jsonl", rows)
                self.assertNotIn("usage_limit", audit.codex_turns(self.root, profile=True)["turns"][0])

    def test_limit_ambiguous_meter_and_broken_restart_stay_unknown(self):
        for kind in ("two", "foreign", "expired", "invalid", "missing"):
            with self.subTest(kind=kind):
                failed = self.limit_turn()
                meter = failed[2]["payload"]["rate_limits"]
                if kind == "two":
                    meter["secondary"] = meter["primary"]
                elif kind == "foreign":
                    meter["limit_id"] = "other"
                elif kind == "expired":
                    meter["primary"]["resets_at"] = 1
                elif kind == "invalid":
                    meter["primary"]["resets_at"] = 10**40
                else:
                    meter.clear()
                self.write_turns("a.jsonl", failed + [self.boundary(5, "task_complete", "lost"),
                                 *self.complete_turn(6, "b", 16, 8)])
                first = audit.codex_turns(self.root, profile=True)["turns"][0]
                self.assertEqual(first["usage_limit"], {"next_start_gap_ms": None})

    def test_profile_gap_uses_previous_terminal_even_outside_window(self):
        first = self.complete_turn(1, "a", 8, 8)
        first[-1]["timestamp"] = "2026-12-27T07:00:04.999999+07:00"
        # The earlier turn must also precede its rewritten end.
        for row in first[:-1]:
            row["timestamp"] = row["timestamp"].replace("12-29", "12-27")
        second = self.complete_turn(5, "b", 16, 8)
        second[0]["timestamp"] = "2026-12-29T00:00:05.001Z"
        self.write_turns("a.jsonl", first + second)
        turns = audit.codex_turns(self.root, profile=True)["turns"]
        self.assertIsNone(turns[0]["previous_turn_gap_ms"])
        self.assertEqual(turns[1]["previous_turn_gap_ms"], 172800001)
        selected, = audit.codex_turns(self.root, since=audit.timestamp(t(5)), profile=True)["turns"]
        self.assertEqual(selected, turns[1])
        self.assertNotIn("previous_turn_gap_ms", audit.codex_turns(self.root)["turns"][1])

    def test_profile_gap_never_bridges_broken_boundaries(self):
        for kind in ("orphan", "overlap", "reversed", "wrong_id"):
            with self.subTest(kind=kind):
                first = self.complete_turn(1, "a", 8, 8)
                second = self.complete_turn(6, "b", 16, 8)
                if kind == "orphan":
                    first.append(self.boundary(5, "task_complete", "other"))
                elif kind == "overlap":
                    first.append(self.boundary(5, "task_started", "other"))
                elif kind == "reversed":
                    second[0]["timestamp"] = t(3)
                else:
                    first[-1]["payload"]["turn_id"] = "other"
                self.write_turns("a.jsonl", first + second)
                turns = audit.codex_turns(self.root, profile=True)["turns"]
                self.assertIsNone(turns[-1]["previous_turn_gap_ms"])

    def test_profile_gap_zero_and_abort_do_not_require_usage(self):
        abort = [self.boundary(4, "task_started", "b"), self.context(5, "b"),
                 self.boundary(6, "turn_aborted", "b")]
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 8, 8) + abort
                         + self.complete_turn(9, "c", 16, 8))
        first, stopped, last = audit.codex_turns(self.root, profile=True)["turns"]
        self.assertIsNone(first["previous_turn_gap_ms"])
        self.assertEqual(stopped["previous_turn_gap_ms"], 0)
        self.assertIsNone(stopped["usage_delta"])
        self.assertEqual(last["previous_turn_gap_ms"], 3000)
        self.assertEqual(last["usage_delta"]["input_tokens"], 8)

    def test_gap_recovers_after_orphan_without_crossing_sessions(self):
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 8, 8) + [
            self.boundary(6, "task_complete", "unmatched"),
            *self.complete_turn(9, "b", 16, 8), *self.complete_turn(28, "c", 24, 8)])
        self.write_turns("b.jsonl", self.complete_turn(40, "d", 8, 8), "other-session")
        profile = audit.codex_turns(self.root, profile=True)
        gaps = {r["start_utc"]: r["previous_turn_gap_ms"] for r in profile["turns"]}
        self.assertEqual(gaps, {audit.timestamp(t(i)).isoformat(): gap
                                for i, gap in [(1, None), (9, None), (28, 16000), (40, None)]})
        self.assertNotIn("previous_turn_gap_ms", json.dumps(audit.codex_turn_summary(self.root, profile=True)))

    def test_manual_compaction_keeps_unknown_cost_and_next_baseline(self):
        # POCO app-server emitted a nonzero last total with unchanged cumulative
        # counters at the compact marker. Never charge it to the following turn.
        compact = self.complete_turn(5, "compact", 8, 0)
        compact[2]["payload"]["info"]["last_token_usage"]["total_tokens"] = 20874
        compact.insert(2, {"type": "compacted", "payload": {}})
        self.write_turns("a.jsonl", self.complete_turn(1, "before", 8, 8)
                         + compact + self.complete_turn(9, "after", 24, 16))
        report = audit.codex_turns(self.root, profile=True)
        _, marker, following = report["turns"]
        self.assertIsNone(marker["usage_delta"])
        self.assertIn("no_distinct_usage_snapshot", marker["issues"])
        self.assertEqual(following["input_samples"][0]["compacted_rows_before"], 1)
        self.assertEqual(following["usage_delta"]["input_tokens"], 16)
        self.assertEqual(report["reconciled_usage_sum"]["total_tokens"], 30)

    def test_turn_profile_unknowns_and_reused_call_ids(self):
        call = self.tool(3, "x", "a")
        result = self.tool(3, "x", "b", result=True)
        turns = []
        for i, items in enumerate([[call, result], [call, result], [self.tool(11, "y", "a")],
                                   [self.tool(15, "z", "a"), self.tool(15, "z", "b"),
                                    self.tool(15, "z", "c", result=True)], []]):
            turn = self.complete_turn(i*4+1, str(i), 8*(i+1), 8 if i != 4 else 16)
            turn[-1:-1] = items
            turns.extend(turn)
        self.write_turns("a.jsonl", turns)
        records = audit.codex_turns(self.root, profile=True)["turns"]
        self.assertEqual([r["tool_totals"] for r in records], [None]*5)
        self.assertIsNone(records[-1]["input_samples"])
        self.assertEqual(records[0]["usage_delta"]["input_tokens"], 8)

    def test_answer_window_skips_unselected_text_but_retains_baseline(self):
        seen = []

        class Encoder:
            def encode_ordinary(self, text):
                seen.append(text)
                return text.split()

        turns = self.complete_turn(1, "a", 8, 8) + self.complete_turn(5, "b", 24, 16)
        turns[3]["payload"]["last_agent_message"] = "earlier"
        self.write_turns("a.jsonl", turns)
        record, = audit.codex_turns(self.root, since=audit.timestamp(t(5)),
                                    encoder=Encoder(), profile=True)["turns"]
        self.assertEqual(seen, ["private-answer"])
        self.assertEqual(record["usage_delta"]["input_tokens"], 16)
        self.assertEqual(record["tool_totals"]["calls"], 0)

    def test_final_answer_measurement(self):
        class Encoder:
            encode_ordinary = staticmethod(str.split)

        turns = []
        for i, terminal in enumerate(["Xin chào", None, "different", None]):
            rows = self.complete_turn(1 + i*5, str(i), 8*(i+1), 8)
            rows[-1]["payload"]["last_agent_message"] = terminal
            for phase in (["commentary", "final_answer"] if i < 3 else ["commentary"]):
                rows.insert(-1, {"type": "response_item", "payload": {
                    "type": "message", "role": "assistant", "phase": phase,
                    "content": [{"type": "output_text", "text":
                                 "Xin chào" if phase == "final_answer" else "private note"}]}})
            turns.extend(rows)
        self.write_turns("a.jsonl", turns)
        result = audit.codex_turns(self.root, encoder=Encoder())["turns"]
        self.assertEqual([r["final_answer_tokens"] for r in result], [2, 2, None, None])
        self.assertEqual(result[0]["final_answer_chars"], 8)
        self.assertNotIn("Xin", json.dumps(result))
        self.assertNotIn("final_answer_tokens", audit.codex_turns(self.root)["turns"][0])

    def test_turn_delta_not_cumulative_and_window(self):
        a, b = "private-turn-a", "private-turn-b"
        self.write_turns("a.jsonl", [
            self.boundary(1, "task_started", a), self.context(2, a),
            event(3, 8, 8), event(4, 8, 8), event(5, 16, 8),
            self.boundary(6, "task_complete", a),
            *self.complete_turn(7, b, 32, 16)])
        report = audit.codex_turns(self.root)
        self.assertEqual(report["reconciled_turns"], 2)
        first, second = report["turns"]
        self.assertEqual(first["baseline_origin"], "inferred_zero_from_first_snapshot")
        self.assertEqual(second["baseline_origin"], "observed_prior_cumulative")
        self.assertEqual(first["repeated_snapshots"], 1)
        self.assertEqual(first["usage_delta"]["input_tokens"], 16)
        self.assertEqual(second["usage_delta"]["input_tokens"], 16)
        self.assertEqual(second["usage_delta"]["noncached_input_tokens"], 8)
        self.assertEqual(report["reconciled_usage_sum"]["input_tokens"], 32)
        self.assertIsNone(report["reconciled_usage_sum"]["cache_write_input_tokens"])
        for secret in (a, b, "private-session", "private-answer", "/private-path"):
            self.assertNotIn(secret, json.dumps(report))
        later = audit.codex_turns(self.root, audit.timestamp(t(7)), audit.timestamp(t(11)))
        self.assertEqual(later["reconciled_turns"], 1)
        self.assertEqual(later["reconciled_usage_sum"]["input_tokens"], 16)

    def test_unknown_baseline_and_mismatched_delta(self):
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 32, 8)
                         + self.complete_turn(5, "b", 64, 8))
        r = audit.codex_turns(self.root)
        self.assertEqual(r["reconciled_turns"], 0)
        self.assertIn("unknown_baseline", r["turns"][0]["issues"])
        self.assertIn("delta_last_usage_mismatch", r["turns"][1]["issues"])
        self.assertIsNone(r["reconciled_usage_sum"])

    def test_turn_decrease_and_optional_unknown(self):
        first = event(3, 32, 32)
        for key in ("last_token_usage", "total_token_usage"):
            first["payload"]["info"][key]["cache_write_input_tokens"] = 5
        self.write_turns("a.jsonl", [self.boundary(1, "task_started", "a"), self.context(2, "a"),
                                     first, self.boundary(4, "task_complete", "a"),
                                     *self.complete_turn(5, "b", 16, 16)])
        r = audit.codex_turns(self.root)
        self.assertEqual(r["turns"][0]["usage_delta"]["cache_write_input_tokens"], 5)
        self.assertIsNone(r["turns"][1]["usage_delta"])
        self.assertIn("decrease_or_unreconciled_delta", r["turns"][1]["issues"])

    def test_missing_context_boundary_and_unterminated(self):
        self.write_turns("a.jsonl", [
            self.boundary(1, "task_started", "a"), event(2, 8, 8),
            self.boundary(3, "task_complete", "b"),
            self.boundary(4, "task_started", "c"), self.context(5, "c"), event(6, 16, 8)])
        r = audit.codex_turns(self.root)
        self.assertEqual(r["reconciled_turns"], 0)
        self.assertIn("invalid_terminal_boundary", r["turns"][0]["issues"])
        self.assertIn("missing_turn_context", r["turns"][0]["issues"])
        self.assertEqual(r["coverage"]["unterminated_turns"], 1)

    def test_missing_info_does_not_reuse_stale_baseline(self):
        self.write_turns("a.jsonl", [
            self.boundary(1, "task_started", "a"), self.context(2, "a"), event(3, 8, 8),
            {"timestamp": t(4), "type": "event_msg", "payload": {"type": "token_count"}},
            self.boundary(5, "task_complete", "a"),
            *self.complete_turn(6, "b", 16, 8)])
        r = audit.codex_turns(self.root)
        self.assertEqual(r["reconciled_turns"], 0)
        self.assertIn("missing_or_invalid_cumulative", r["turns"][0]["issues"])
        self.assertIn("unknown_baseline", r["turns"][1]["issues"])

    def test_duplicate_session_files_excluded(self):
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 8, 8))
        self.write_turns("b.jsonl", self.complete_turn(5, "b", 16, 8))
        r = audit.codex_turns(self.root)
        self.assertEqual(r["terminal_turns_in_window"], 0)
        self.assertEqual(r["coverage"]["files_excluded_untrusted_or_duplicate_session"], 2)

    def test_turn_summary_groups_totals_and_window(self):
        second = self.complete_turn(5, "b", 24, 16)
        second[1]["payload"]["effort"] = "low"
        second[-1]["payload"]["duration_ms"] = 50
        third = self.complete_turn(9, "c", 32, 8)
        third[1]["payload"]["model"] = "other"
        third[-1]["payload"]["type"] = "turn_aborted"
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 8, 8) + second + third)
        self.write_turns("b.jsonl", self.complete_turn(1, "d", 8, 8), "other-session")
        report = audit.codex_turn_summary(self.root)
        self.assertNotIn("turns", report)
        self.assertEqual(report["reconciled_turns"], 4)
        groups = {(r["model"], r["effort"], r["position"], r["terminal"]): r
                  for r in report["groups"]}
        first = groups[("test-model", "high", "first_recorded", "completed")]
        self.assertEqual(first["terminal_turns"], 2)
        self.assertEqual(first["reconciled_usage_sum"]["input_tokens"], 16)
        self.assertIsNone(first["reconciled_usage_sum"]["cache_write_input_tokens"])
        self.assertEqual(first["reported_duration_ms_sum"], 84)
        self.assertEqual(first["duration_observations"], 2)
        low = groups[("test-model", "low", "later_recorded", "completed")]
        self.assertEqual(low["duration_observations"], 1)
        self.assertEqual(low["reported_duration_ms_sum"], 50)
        self.assertEqual(low["reconciled_usage_sum"]["input_tokens"], 16)
        self.assertIn(("other", "high", "later_recorded", "aborted"), groups)
        for field in audit.CODEX + ("noncached_input_tokens",):
            self.assertEqual(sum(r["reconciled_usage_sum"][field] for r in groups.values()),
                             report["reconciled_usage_sum"][field])
        later = audit.codex_turn_summary(self.root, audit.timestamp(t(5)), audit.timestamp(t(9)))
        self.assertEqual(later["reconciled_usage_sum"]["input_tokens"], 16)
        self.assertEqual(later["groups"][0]["position"], "later_recorded")

    @staticmethod
    def response(ident, key, n, total):
        return {"type": "token_usage_record", "payload": {
            "thread_id": "private-session", "session_id": "private-session",
            "turn_id": ident, "root_turn_id": ident, "response_id": key,
            "usage": codex_usage(n), "thread_token_usage": codex_usage(total)}}

    @staticmethod
    def marker(response):
        return {"type": "compacted", "payload": {
            "compaction_response_id": response["payload"]["response_id"],
            "latest_token_usage_record": dict(response["payload"]), "message": "private"}}

    def test_inline_compaction_cost_is_separate_from_ordinary_deltas(self):
        a = self.response("a", "private-1", 8, 8)
        b = self.response("a", "private-2", 32, 40)
        c = self.response("a", "private-3", 16, 56)
        d = self.response("a", "private-4", 24, 80)
        self.write_turns("a.jsonl", [self.boundary(1, "task_started", "a"), self.context(2, "a"),
                         a, event(3, 8, 8), b, self.marker(b), event(4, 8, 0),
                         c, event(5, 24, 16), d, self.marker(d), event(6, 24, 0),
                         self.boundary(7, "task_complete", "a")])
        r = audit.codex_turn_summary(self.root, profile=True)
        data = r["groups"][0]["cache_comparisons"]
        self.assertEqual((data["markers_with_usage"], data["paired_markers"]), (2, 1))
        self.assertEqual(data["compaction_usage_sum"], dict(codex_usage(56), noncached_input_tokens=28))
        self.assertEqual(r["reconciled_usage_sum"]["input_tokens"], 24)
        self.assertNotIn("private", json.dumps(r))
        self.assertNotIn("compaction_usage", json.dumps(audit.codex_turns(self.root)))

    def test_manual_response_verified_without_charging_later_turn(self):
        first = self.complete_turn(1, "a", 8, 8)
        first.insert(2, self.response("a", "private-a", 8, 8))
        compact = self.complete_turn(5, "b", 8, 0)
        b = self.response("b", "private-b", 32, 40)
        compact[2:2] = [b, self.marker(b)]
        self.write_turns("a.jsonl", first + compact + self.complete_turn(9, "c", 24, 16))
        turn, later = audit.codex_turns(self.root, since=audit.timestamp(t(5)), profile=True)["turns"]
        self.assertIsNone(turn["usage_delta"])
        self.assertEqual(turn["compaction_usage"]["input_tokens"], 32)
        self.assertEqual(later["usage_delta"]["input_tokens"], 16)
        self.assertIsNone(later["compaction_usage"])
        self.assertIsNone(later["entry_crosses_compaction"])

    def test_untrusted_compact_responses_stay_unknown(self):
        for kind in ("duplicate", "marker", "turn", "session", "counter", "ordinary", "embedded",
                     "duplicate_marker", "no_response"):
            with self.subTest(kind=kind):
                a = self.response("a", "one", 8, 8)
                b = self.response("a", "two", 16, 24)
                if kind == "duplicate":
                    b["payload"]["response_id"] = "one"
                elif kind in ("turn", "session"):
                    b["payload"][kind + "_id"] = "other"
                elif kind == "counter":
                    b["payload"]["thread_token_usage"] = codex_usage(32)
                marker = self.marker(b)
                if kind == "marker":
                    marker["payload"]["compaction_response_id"] = "one"
                elif kind == "embedded":
                    marker["payload"]["latest_token_usage_record"] = {}
                n = 16 if kind == "ordinary" else 8
                self.write_turns("a.jsonl", [self.boundary(1, "task_started", "a"), self.context(2, "a"),
                                 a, event(3, n, n), *([] if kind == "no_response" else [b]),
                                 marker, *([marker] if kind == "duplicate_marker" else []),
                                 self.boundary(5, "task_complete", "a")])
                turn, = audit.codex_turns(self.root, profile=True)["turns"]
                self.assertIsNone(turn["compaction_usage"])

    def test_summary_pairs_only_a_single_inline_marker(self):
        marker = {"type": "compacted", "payload": {"message": "private"}}
        self.write_turns("a.jsonl", [marker, self.boundary(1, "task_started", "a"),
                         self.context(2, "a"), event(3, 8, 8), marker, event(4, 8, 0),
                         event(5, 24, 16), marker, marker, event(6, 48, 24), marker,
                         self.boundary(7, "task_complete", "a"), marker,
                         *self.complete_turn(8, "b", 80, 32)])
        report = audit.codex_turn_summary(self.root, profile=True)
        first, later = [g["cache_comparisons"] for g in report["groups"]]
        self.assertEqual((first["in_turn_markers"], first["paired_markers"]), (4, 1))
        self.assertEqual(first["before_sum"], dict(input_tokens=8, cached_input_tokens=4,
                                                  noncached_input_tokens=4))
        self.assertEqual(first["after_sum"]["input_tokens"], 16)
        self.assertEqual(later["in_turn_markers"], 0)
        self.assertIsNone(later["before_sum"])
        self.assertNotIn("entry_by_gap", first)
        self.assertNotIn("private", json.dumps(report))

    def test_summary_gap_buckets_first_input_only(self):
        self.write_turns("a.jsonl", [*self.complete_turn(1, "a", 8, 8),
                         self.boundary(4, "task_started", "b"), self.context(5, "b"),
                         event(6, 24, 16), event(7, 48, 24), self.boundary(8, "task_complete", "b"),
                         *self.complete_turn(10, "c", 56, 8), *self.complete_turn(16, "d", 88, 32),
                         *self.complete_turn(24, "e", 128, 40)])
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("session-usage.py")),
               "--codex-root", str(self.root), "--codex-turn-summary", "--turn-profile",
               "--since", t(7), "--gap-seconds", "2", "5"]
        group, = json.loads(subprocess.check_output(cmd))["codex_turn_summary"]["groups"]
        data = group["cache_comparisons"]
        self.assertEqual(data["unbucketed_turns"], 0)
        buckets = data["entry_by_gap"]
        self.assertEqual([(b["min_seconds_inclusive"], b["max_seconds_exclusive"],
                           b["observations"], b["first_input_sum"]["input_tokens"],
                           b["min_noncached"], b["max_noncached"]) for b in buckets],
                         [(0, 2, 1, 16, 8, 8), (2, 5, 2, 40, 4, 16), (5, None, 1, 40, 20, 20)])
        self.assertEqual(group["reconciled_usage_sum"]["input_tokens"], 120)

    def test_gap_splits_intervening_markers_even_outside_window(self):
        marker = {"type": "compacted", "payload": {}}
        first = self.complete_turn(1, "a", 8, 8)
        early = self.complete_turn(13, "d", 32, 8)
        early.insert(2, marker)
        self.write_turns("one.jsonl", first + [marker] + self.complete_turn(5, "b", 16, 8)
                         + self.complete_turn(9, "c", 24, 8) + early)
        g, = audit.codex_turn_summary(self.root, since=audit.timestamp(t(5)),
                                      profile=True, gap_seconds=[2])["groups"]
        buckets = g["cache_comparisons"]["entry_by_gap"]
        self.assertEqual({b["entry_crosses_compaction"]: b["observations"] for b in buckets},
                         {True: 2, False: 1})
        self.assertEqual(g["cache_comparisons"]["paired_markers"], 0)

    def test_summary_preserves_missing_gap_and_compact_cost(self):
        compact = self.complete_turn(5, "compact", 8, 0)
        compact.insert(2, {"type": "compacted", "payload": {}})
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 8, 8) + compact)
        groups = audit.codex_turn_summary(self.root, profile=True, gap_seconds=[1])["groups"]
        for g in groups:
            data = g["cache_comparisons"]
            self.assertEqual(data["unbucketed_turns"], 1)
            self.assertEqual(data["entry_by_gap"], [])
            self.assertIsNone(data["after_sum"])
        self.assertEqual(groups[1]["cache_comparisons"]["in_turn_markers"], 1)
        self.assertIsNone(groups[1]["reconciled_usage_sum"])

    def test_gap_cli_checks_boundaries_and_mode(self):
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("session-usage.py")),
               "--codex-root", str(self.root)]
        for mode, bounds in [(["--codex-turns", "--turn-profile"], ["1"]),
                             (["--codex-turn-summary"], ["1"]),
                             (["--codex-turn-summary", "--turn-profile"], ["0"]),
                             (["--codex-turn-summary", "--turn-profile"], ["2", "2"]),
                             (["--codex-turn-summary", "--turn-profile"], ["2", "1"])]:
            with self.subTest(bounds=bounds, mode=mode):
                r = subprocess.run(cmd + mode + ["--gap-seconds"] + bounds, capture_output=True)
                self.assertEqual(r.returncode, 2)
                self.assertIn(b"error: --gap-seconds", r.stderr)

    def test_profile_summary_separates_coverage_and_preserves_unknowns(self):
        class Encoder:
            name = "test"
            encode_ordinary = staticmethod(str.split)

        first = self.complete_turn(1, "x", 8, 8)
        first[-1]["payload"]["last_agent_message"] = "Xin chào"
        first[-1:-1] = [self.tool(3, "one", "é"), self.tool(3, "one", "😀", result=True),
                        {"type": "compacted", "payload": {"message": "private"}}]
        second = self.complete_turn(1, "y", 8, 8)
        second[-1]["payload"]["last_agent_message"] = None
        second.insert(-1, self.tool(3, "missing", "unknown"))
        later = self.complete_turn(5, "z", 16, 8)
        later[-1]["payload"]["last_agent_message"] = None
        self.write_turns("one.jsonl", first + later, "one")
        self.write_turns("two.jsonl", second, "two")
        report = audit.codex_turn_summary(self.root, encoder=Encoder(), profile=True)
        self.assertEqual(report["final_answer_encoding"], "test")
        a, b = report["groups"]
        self.assertEqual(a["terminal_turns"], 2)
        self.assertEqual(a["answer_observations"], 1)
        self.assertEqual(a["observed_answer_sum"], dict(final_answer_tokens=2, final_answer_chars=8))
        self.assertEqual(a["tool_observations"], 1)
        self.assertEqual(a["observed_tool_sum"], dict(calls=1, input_payload_bytes=2, output_payload_bytes=4))
        self.assertEqual(a["turns_with_compacted_rows"], 1)
        self.assertEqual(b["turns_with_compacted_rows"], 0)
        self.assertIsNone(b["observed_answer_sum"])
        self.assertEqual(b["observed_tool_sum"]["calls"], 0)
        for field in ("private", "Xin", "input_samples", "start_utc"):
            self.assertNotIn(field, json.dumps(report))
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("session-usage.py")),
               "--codex-root", str(self.root), "--codex-turn-summary", "--turn-profile"]
        group = json.loads(subprocess.check_output(cmd))["codex_turn_summary"]["groups"][0]
        self.assertEqual(group["observed_tool_sum"], a["observed_tool_sum"])
        self.assertNotIn("observed_answer_sum", group)

    def test_turn_summary_unresolved_and_cli(self):
        bad = self.complete_turn(5, "b", 16, 8)
        bad[1]["payload"]["turn_id"] = "wrong-id"
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 8, 8) + bad)
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("session-usage.py")),
               "--codex-root", str(self.root), "--codex-turn-summary"]
        r = json.loads(subprocess.check_output(cmd))
        self.assertNotIn("claude", r)
        summary = r["codex_turn_summary"]
        self.assertEqual(summary["reconciled_turns"], 1)
        self.assertEqual(summary["unreconciled_turns"], 1)
        unknown = next(g for g in summary["groups"] if g["model"] is None)
        self.assertIsNone(unknown["effort"])
        self.assertIsNone(unknown["reconciled_usage_sum"])
        self.assertEqual(unknown["issues"]["context_boundary_mismatch"], 1)
        self.assertIsNone(summary["subscription_allowance"])
        for secret in ("private-session", "/private-path", "wrong-id"):
            self.assertNotIn(secret, json.dumps(r))

    def test_turn_cli_no_claude(self):
        self.write_turns("a.jsonl", self.complete_turn(1, "a", 8, 8))
        command = [sys.executable, "-B", str(Path(__file__).with_name("session-usage.py")),
                   "--codex-root", str(self.root), "--codex-turns"]
        r = json.loads(subprocess.check_output(command))
        self.assertNotIn("claude", r)
        self.assertEqual(r["codex_turns"]["reconciled_turns"], 1)


if __name__ == "__main__":
    unittest.main()
