"""Detached Edge desktop batch with independent HTTP readback."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

exe = Path(sys.argv[1]).resolve()
writes = []
slow, release = threading.Event(), threading.Event()


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/slow":
            slow.set()
            release.wait(8)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"""<!doctype html><textarea></textarea>
            <button>Save</button><output>new</output><script>
            document.querySelector('button').onclick=async()=>{
                await fetch('/',{method:'POST',body:document.querySelector('textarea').value})
                document.querySelector('output').textContent='saved'
            }</script>""")

    def do_POST(self):
        writes.append(self.rfile.read(int(self.headers["Content-Length"])).decode())
        self.send_response(204)
        self.end_headers()


def call(*args):
    return json.loads(subprocess.check_output([exe, *args], timeout=30))


def run(steps, expected, stale=False, mcp=False, cancel=False):
    source = root / "batch.json"
    source.write_bytes(json.dumps(steps, ensure_ascii=False, indent=2).encode())
    digest = "0"*64 if stale else hashlib.sha256(source.read_bytes()).hexdigest()
    if mcp:
        fields = dict(source=str(source), directory=str(root), sha256=digest)
        messages = [dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
                    capabilities={}, clientInfo=dict(name="desktop-browser", version="1"))),
                    dict(method="notifications/initialized"),
                    dict(id=2, method="tools/call", params=dict(name="zenny_desktop_browser", arguments=fields))]
        wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
        data = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=30)
        reply = json.loads(data.splitlines()[-1])["result"]
        assert not reply["isError"], reply
        started = json.loads(reply["content"][0]["text"])
    else:
        started = call("desktop-browser", source, root, digest)
    assert started["status"] == "STARTED", started
    deadline = time.monotonic() + 75
    while time.monotonic() < deadline:
        row = call("bundle-status", root, started["job"])
        if cancel and slow.is_set() and row.get("completed") == 0 and row["status"] == "RUNNING":
            assert call("bundle-stop", root, started["job"])["status"] == "STOP_REQUESTED"
            release.set()
            cancel = False
        if row["status"] not in ("RUNNING", "UNKNOWN", "STOP_REQUESTED"):
            break
        time.sleep(.1)
    print(row, flush=True)
    assert row["status"] == expected and row["desktop"] == started["desktop"]
    if not stale:
        assert row["steps"] == len(steps) and row["edgeThreads"] > 0
    receipt = (root / ("zh-" + started["job"] + ".json")).read_text(encoding="utf-8")
    assert value not in receipt and url not in receipt
    return row["completed"]


with tempfile.TemporaryDirectory(prefix="Desktop browser ") as folder, ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    root = Path(folder).resolve()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/" % server.server_port
    value = "Tiếng Việt 001"
    steps = [dict(op="open", url=url), dict(op="fill", selector="textarea", value=value),
             dict(op="click", selector="button", verify="output", expected="new", equals="saved"),
             dict(op="check", verify="output", equals="saved")]
    assert run(steps, "STALE", stale=True) == 0
    assert run([steps[0], dict(steps[1], expected="wrong"), steps[2]], "STALE") == 1
    # Hold navigation at a loopback endpoint until the stop is acknowledged.
    assert run([dict(steps[0], url=url + "slow"), *steps[1:]], "STOPPED", cancel=True) == 1
    assert not writes
    assert run(steps, "VERIFIED", mcp=True) == len(steps)
    assert writes == [value]
    server.shutdown()
    print("PASS detached desktop browser, pinned input, partial completion and independent POST")
