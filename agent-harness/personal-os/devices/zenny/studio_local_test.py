"""Offline tests of the local client, no device or model calls."""
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

import studio_local as local


class LocalTests(unittest.TestCase):
    def test_discovery(self):
        replies = [
            dict(id=1, result=dict(serverInfo={"name": "desktop-commander"})),
            dict(method="notifications/message"),
            dict(id=2, result=dict(tools=[{"name": "get_file_info"}], nextCursor="more")),
            dict(id=3, result=dict(tools=[{"name": n} for n in ("start_process", "read_process_output")])),
            dict(id=4, result=dict(isError=True, content=[]))]
        proc = SimpleNamespace(stdin=io.BytesIO(), stdout=io.BytesIO(
            "".join(json.dumps(row)+"\n" for row in replies).encode()))
        dc = local.Commander(proc)
        self.assertEqual(dc.connect()["tools"], 3)
        self.assertIn(b'"cursor": "more"', proc.stdin.getvalue())
        with self.assertRaises(RuntimeError):
            dc.call("get_file_info", path="x")

    def test_pins(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, "file")
            f.write_bytes(b"")
            binding = dict(exe=dict(path=str(f), sha256=local.hashlib.sha256(b"").hexdigest()))
            self.assertEqual(local.checked(binding, "exe"), f)
            f.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                local.checked(binding, "exe")

    def test_pid_and_untrusted_data(self):
        dc = Mock()
        dc.call.side_effect = ["Process started with PID 124", "Process completed with exit code 1"]
        with self.assertRaises(RuntimeError):
            local.art(dc, "a'b.exe", "0"*64, ["recall", "';Injected;$()"])
        command = dc.call.call_args_list[0].kwargs["command"]
        self.assertIn("'a''b.exe'", command)
        self.assertNotIn("Injected", command)
        self.assertEqual(dc.call.call_count, 2)
        dc.call.assert_called_with("read_process_output", pid=124, timeout_ms=3000)

    def test_ambiguous_disposition(self):
        run = Mock(side_effect=[dict(job="a"*32, status="PLANNED", intentSha256="test"),
                                dict(job="a"*32, status="BUSY")])
        with patch("sys.stderr", io.StringIO()), self.assertRaises(RuntimeError):
            local.workflow(run, ["render", "wet"])
        self.assertEqual(run.call_count, 2)

    def test_identity(self):
        run = Mock(return_value={"job": "../wrong", "status": "PLANNED"})
        with self.assertRaises(ValueError):
            local.workflow(run, ["render", "wet"])
        run.assert_called_once_with(["study", "wet"])


if __name__ == "__main__":
    unittest.main()
