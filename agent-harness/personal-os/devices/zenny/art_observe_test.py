"""Offline Art Studio estimator and observer tests. No Windows or live agent."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import art_observe as art

JOB = "a" * 32
STUDIES = Path(__file__).resolve().parent / "studies"


class Monitor:
    def __init__(self):
        self.pids = set()
        self.events = dict(owned=0, unknown=0, preExisting=0)
        self.clipboard = "NO_CHANGE_OBSERVED"
        self.endpoints = True

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def summary(self, begin, end):
        return dict(foreground=self.events, foregroundEndpointsEqual=self.endpoints,
                    clipboardSequenceDelta=0, clipboardUpdates=0, clipboardObservation=self.clipboard,
                    activityChanges=1, detail="private-marker")


class Measurement(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.exe = Path(tmp.name) / "fixture.exe"
        self.exe.write_bytes(b"unexecutable test fixture")
        self.pin = art.digest(self.exe)
        self.plan = STUDIES / "physical_paint.json"
        self.plan_pin = art.digest(self.plan)
        self.record = dict(job=JOB, plan=self.plan_pin, png="e" * 64, journal="c" * 64,
                           status="EXPORTED", backend="PHYSICAL_PAINT", strokes=1000,
                           resources=dict(cpuMs=64, elapsedMs=75, peakBytes=321, pid=19),
                           detail="private-marker")
        self.seen = Monitor()
        for name, value in (("Monitor", self.seen), ("invoke", None)):
            target = patch.object(art, name, return_value=value)
            setattr(self, name, target.start())
            self.addCleanup(target.stop)
        self.invoke.side_effect = [{"job": JOB}, self.record, self.record.copy()]

    def fresh(self, **kwargs):
        return art.observe(self.exe, self.pin, run=[self.plan, self.plan_pin], **kwargs)

    def commands(self):
        return [call.args[2] for call in self.invoke.call_args_list]

    def test_one_plan_one_run_one_readback(self):
        result = self.fresh()
        self.assertEqual(self.commands(), ["plan", "run", "export"])
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["strokes"], 1000)
        self.assertEqual(result["worker"], dict(cpuMs=64, elapsedMs=75, peakBytes=321))
        self.assertEqual(result["isolation"]["verdict"], "NO_CHANGE_OBSERVED")
        self.assertEqual(set(result["usage"].values()), {"UNKNOWN"})
        self.assertNotIn("private-marker", json.dumps(result))
        self.assertNotIn("pid", json.dumps(result))

    def test_unattributed_foreground_and_clipboard(self):
        self.seen.events["unknown"] = 1
        result = self.fresh()
        self.assertEqual(result["status"], "PARTIAL")
        self.assertTrue(result["exportVerified"])
        for name in ("unknown", "preExisting", "owned"):
            m = Monitor()
            m.events[name] = 1
            self.assertNotEqual(art.changes(m, 0, 1)["verdict"], "NO_CHANGE_OBSERVED")
        for state in ("UNAVAILABLE", "CHANGE_OR_COUNTER_TRANSITION"):
            m = Monitor()
            m.clipboard = state
            self.assertNotEqual(art.changes(m, 0, 1)["verdict"], "NO_CHANGE_OBSERVED")

    def test_lost_run_reply_never_retries(self):
        self.seen.events["unknown"] = 1
        self.invoke.side_effect = [{"job": JOB}, IOError("private-marker")]
        result = self.fresh()
        self.assertEqual(result["status"], "RECONCILE")
        self.assertEqual(result["job"], JOB)
        self.assertEqual(result["isolation"]["verdict"], "UNATTRIBUTED_CHANGE")
        self.assertFalse(result["exportVerified"])
        self.assertNotIn("private-marker", json.dumps(result))
        self.assertEqual(self.commands(), ["plan", "run"])

    def test_different_export_never_accepted(self):
        self.invoke.side_effect = [{"job": JOB}, self.record, dict(self.record, png="0" * 64)]
        result = self.fresh()
        self.assertEqual(result["status"], "RECONCILE")
        self.assertFalse(result["exportVerified"])
        self.assertEqual(self.commands(), ["plan", "run", "export"])

    def test_explicit_inspect_only(self):
        self.record["resources"].update(cpuMs=None, peakBytes=0, foregroundChanges=2, clipboardChanged=True)
        self.invoke.side_effect = [self.record]
        result = art.observe(self.exe, self.pin, inspect=JOB, inputs=0, quota=.5)
        self.assertEqual(self.commands(), ["export"])
        self.Monitor.assert_not_called()
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["isolation"], "UNKNOWN")
        self.assertEqual(result["recordedChanges"], dict(foregroundChanges=2, clipboardChanged=True))
        self.assertEqual(result["worker"]["peakBytes"], "UNKNOWN")
        self.assertEqual(result["worker"]["cpuMs"], "UNKNOWN")
        self.assertEqual(result["usage"], dict(source="CALLER_REPORTED", inputTokens=0,
                                                outputTokens="UNKNOWN", quotaUsedPct=.5))

    def test_no_dispatch_for_unpinned_or_nonlocal_work(self):
        for path, pin in ((self.plan, "0" * 64),
                          (STUDIES / "krita_native.json", art.digest(STUDIES / "krita_native.json"))):
            self.assertEqual(art.observe(self.exe, self.pin, run=(path, pin))["status"], "FAILED")
        for bad in (dict(inputs=-1), dict(outputs=True), dict(quota=101), dict(quota=float("nan"))):
            self.assertEqual(self.fresh(**bad)["status"], "FAILED")
        self.exe.write_bytes(b"drift")
        self.assertEqual(self.fresh()["status"], "FAILED")
        self.invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
