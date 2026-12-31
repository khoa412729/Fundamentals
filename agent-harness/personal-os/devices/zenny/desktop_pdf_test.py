"""Two independent headless reports. Require matching Edge browser threads."""
from concurrent.futures import ThreadPoolExecutor
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

exe = Path(sys.argv[1]).resolve()
user = ctypes.windll.user32
user.GetForegroundWindow.restype = ctypes.c_void_p


def call(*args):
    return json.loads(subprocess.check_output([exe, *args], timeout=30))


def report(i):
    with tempfile.TemporaryDirectory(prefix="Desktop PDF ") as d:
        root = Path(d).resolve()
        src = root / "input.txt"
        src.write_bytes(("Báo cáo " + str(i)).encode())
        args = [src, root, hashlib.sha256(src.read_bytes()).hexdigest()]
        if i == 1:
            started = call("desktop-pdf", *args)
        else:
            fields = dict(source=str(src), directory=str(root), sha256=args[2])
            messages = [dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
                        capabilities={}, clientInfo=dict(name="isolation", version="1"))),
                        dict(method="notifications/initialized"),
                        dict(id=2, method="tools/call", params=dict(name="zenny_desktop_pdf", arguments=fields))]
            wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
            data = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=30)
            reply = json.loads(data.splitlines()[-1])["result"]
            assert not reply["isError"], reply
            started = json.loads(reply["content"][0]["text"])
        assert started["status"] == "STARTED"
        end = time.monotonic() + 75
        while time.monotonic() < end:
            row = call("bundle-status", root, started["job"])
            if row["status"] not in ("RUNNING", "UNKNOWN"):
                break
            time.sleep(.08)
        print(row, flush=True)
        assert row["status"] == "VERIFIED" and row["desktop"] == started["desktop"]
        assert row["edgeThreads"] > 0 and row["pdf"] == "PUBLISHED"
        assert call("inspect-bundle", *args, "pdf")["pdf"] == "MATCH"
        pdf = (root / "report.pdf").read_bytes()
        assert pdf.startswith(b"%PDF-")
        return row["desktop"], hashlib.sha256(pdf).digest()


before = user.GetForegroundWindow(), user.GetClipboardSequenceNumber()
with ThreadPoolExecutor(2) as pool:
    a, b = pool.map(report, (1, 2))
assert a[0] != b[0] and a[1] != b[1]
print("PASS distinct desktops and PDF hashes, foreground and clipboard endpoints",
      user.GetForegroundWindow() == before[0], user.GetClipboardSequenceNumber() == before[1])
