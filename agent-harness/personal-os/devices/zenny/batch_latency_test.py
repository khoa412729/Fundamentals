"""Offline tests for the Windows batch observer and local five-second report."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

import isolation_test as iso
import sustained_test as sustained


def observation(total=5_000_000_000, status="VERIFIED", samples=2, overlap=20):
    intervals = {key: (100_000_000 + i * 10_000_000, 200_000_000 + i * 20_000_000)
                 for i, key in enumerate(iso.TASKS)}
    row = dict(status=status, requestOverlapMs=overlap, effectsVerified=list(iso.TASKS))
    group = SimpleNamespace(samples=samples, overlap=15_000_000 if samples else 0)
    stages = {key: {} for key in intervals}
    row["latency"] = iso.latency(row, 0, total, intervals, stages, group)
    return row


class Latency(unittest.TestCase):
    def test_unrounded_limit_and_all_paths(self):
        timing = observation()["latency"]
        self.assertEqual(timing["local5s"], "MET")
        self.assertEqual(timing["setupMs"], 100)
        self.assertEqual(timing["finishMs"], 4740)
        self.assertEqual(timing["paths"]["edge"], dict(startMs=110, endMs=220, durationMs=110))
        self.assertEqual(observation(5_000_000_001)["latency"]["local5s"], "MISSED")
        for row in (observation(status="PARTIAL"), observation(status="FAILED"),
                    observation(samples=0), observation(overlap=0)):
            self.assertEqual(row["latency"]["local5s"], "UNVERIFIED")

    def test_snapshot_requires_all_handles_and_wait_timeout(self):
        group = iso.ProcessGroup.__new__(iso.ProcessGroup)
        group.kernel = Mock()
        group.handles = dict(zip(iso.TASKS, range(1, 5)))
        group.samples = group.overlap = 0
        group.ready = None
        group.sample()
        group.kernel.WaitForMultipleObjects.assert_not_called()
        group.ready = 100
        group.kernel.WaitForMultipleObjects.side_effect = [258, 1, -1]
        with patch.object(iso.time, "monotonic_ns", side_effect=[500, 600, 700]):
            for _ in range(3):
                group.sample()
        self.assertEqual((group.samples, group.overlap), (1, 400))
        count, handles, all_handles, timeout = group.kernel.WaitForMultipleObjects.call_args.args
        self.assertEqual((count, list(handles), all_handles, timeout), (4, [1, 2, 3, 4], False, 0))
        group.kernel.WaitForSingleObject.return_value = 0
        self.assertTrue(group.wait_edge())
        group.kernel.WaitForSingleObject.assert_called_once_with(group.handles["edge"], 90000)
        group.close()
        self.assertEqual(group.kernel.CloseHandle.call_count, 4)

    def test_summary_does_not_hide_failures_or_echo_receipts(self):
        rows = [observation(n * 500_000_000) for n in range(1, 21)]
        rows += [observation(samples=0), observation(status="FAILED"), observation(status="PARTIAL"),
                 {"status": "VERIFIED", "detail": "private-marker"}]
        stale = observation(6_000_000_000)
        stale["latency"]["local5s"] = "MET"
        rows.append(stale)
        summary = sustained.summarize([json.dumps(r) for r in rows] + [b'{"interrupted":'])
        self.assertEqual(summary["recorded"], 26)
        self.assertEqual((summary["met5s"], summary["missed5s"], summary["unverified"]), (10, 10, 6))
        self.assertEqual(summary["localBatchMs"], dict(p50=5000., p95=9500., maximum=10000.))
        self.assertEqual(summary["pathMs"]["word"]["p95"], 120)
        self.assertFalse(summary["allRecordedMet"])
        self.assertNotIn("private-marker", json.dumps(summary))
        self.assertFalse(sustained.summarize([])["allRecordedMet"])

    def test_series_writes_verified_and_failed_checks_and_obeys_stop(self):
        with tempfile.TemporaryDirectory() as d, patch.object(iso, "run") as run:
            path = Path(d) / "success.jsonl"
            run.return_value = observation()
            self.assertEqual(sustained.exercise(None, None, 0, 1, path), 0)
            self.assertTrue(sustained.summarize(path.read_bytes().splitlines())["allRecordedMet"])
            with self.assertRaises(FileExistsError):
                sustained.exercise(None, None, 0, 1, path)
            run.side_effect = RuntimeError("private-marker")
            failure = path.with_name("failure.jsonl")
            self.assertEqual(sustained.exercise(None, None, 60, 1, failure), 1)
            self.assertNotIn(b"private-marker", failure.read_bytes())
            stopped = path.with_name("stop-now.jsonl")
            stopped.with_suffix(".stop").touch()
            self.assertEqual(sustained.exercise(None, None, 0, 1, stopped), 2)
            self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
