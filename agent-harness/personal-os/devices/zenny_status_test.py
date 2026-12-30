import subprocess
import unittest
from unittest.mock import patch

from zenny_status import probe, summary


class Status(unittest.TestCase):
    def test_matrix(self):
        for verified, live, mode, expected in (
            (True, False, "STOPPED", "OFFLINE"),
            (True, False, "READY", "OFFLINE"),
            (True, True, "READY", "LIVE_READY_REPORTED"),
            (True, True, "STOPPED", "LIVE_HEALTH_UNCONFIRMED"),
            (False, True, "READY", "UNVERIFIED"),
            (True, "false", "READY", "UNVERIFIED"),
            (True, None, None, "UNVERIFIED"),
        ):
            with self.subTest(case=(verified, live, mode)):
                child = dict(status="VERIFIED" if verified else "FAILED",
                             state=dict(live=live, health=dict(state=mode)))
                self.assertEqual(summary({}, child)["worker"], expected)

    def test_scope(self):
        parent = dict(status="VERIFIED", verified_pins=25, notes="PRIVATE")
        result = summary(parent, dict(state="PRIVATE"))
        self.assertTrue(result["parent_verified"])
        self.assertEqual(result["pins"], 25)
        self.assertNotIn("PRIVATE", str(result))
        self.assertEqual(result["worker"], "UNVERIFIED")

    @patch("zenny_status.subprocess.run")
    def test_errors(self, run):
        run.return_value.stdout = b"not JSON"
        self.assertEqual(probe("fixture"), {})
        run.side_effect = subprocess.CalledProcessError(1, "fixture")
        self.assertEqual(probe("fixture"), {})


if __name__ == "__main__":
    unittest.main()
