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


if __name__ == "__main__":
    unittest.main()
