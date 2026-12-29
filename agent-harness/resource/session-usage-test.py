import importlib.util
import json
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

    def test_decreasing_cumulative_is_not_inferred_usage(self):
        self.write("a.jsonl", event(1, 32, 8), event(2, 8, 8))
        result = audit.codex(self.root)
        self.assertEqual(result["coverage"]["decreasing_cumulative_transitions"], 1)
        self.assertEqual(result["latest_cumulative_snapshot"]["usage"], codex_usage(8))
        self.assertIsNone(result["model_calls"])


if __name__ == "__main__":
    unittest.main()
