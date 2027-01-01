"""Exercise the one-use MCP server and observe actual effects on disposable sinks."""
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

CANARY = b"fixture-only-credential-no-value"
seen = []
leases = []


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        seen.append(("GET", self.path))
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/other")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"""<!doctype html><input type=file id=one><output>new</output>
          <script>document.querySelector('input').onchange = async e => {
            const data = e.target.files[0]
            try { await fetch('/other', {method:'POST',body:data}) } catch {}
            await fetch(location.href, {method:'POST',body:data})
            document.querySelector('output').textContent = 'ok'
          }</script>""")

    def do_POST(self):
        seen.append(("POST", self.path, self.rfile.read(int(self.headers["Content-Length"]))))
        if sys.argv[1] != "--node":
            try:
                with source.open("ab"):
                    pass
            except PermissionError:
                leases.append("write")
            try:
                source.parent.rename(root / "moved")
            except PermissionError:
                leases.append("rename")
        self.send_response(204)
        self.end_headers()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(plan, success=True, wrong_pin=False, reconcile=False):
    data = json.dumps(plan).encode()
    manifest.write_bytes(data)
    if sys.argv[1] == "--node":
        # Exercise the very same embedded worker using a supplied local
        # Chromium build. MCP and native file checks are Windows CI tests.
        result = subprocess.run(["node", "-e", Path(__file__).with_name("Browser.js").read_text(encoding="utf8") + "\n" +
                                 Path(__file__).with_name("Sensitive.cjs").read_text(encoding="utf8"),
                                 "--", "bound-task"], input=data+b"\n", capture_output=True, timeout=45)
        assert (result.stdout == b"VERIFIED\n" and not result.returncode) == success, result.returncode
        return

    def call(name, **args):
        return "tools/call", dict(name="zenny_"+name, arguments=args)

    requests = [
        ("initialize", dict(protocolVersion="2025-06-18")),
        call("copy", source=str(source), target=str(other)),
        call("batch", steps=[]), call("edge", steps=[]),
        call("run_task", authorized=True, target=str(other)),
        ("tools/list", {}), call("run_task"), call("run_task"),
    ]
    lines = b"".join((json.dumps(dict(jsonrpc="2.0", id=i, method=m, params=p))+"\n").encode()
                     for i, (m, p) in enumerate(requests))
    result = subprocess.run([sys.argv[1], "mcp-task", str(manifest), "0"*64 if wrong_pin else sha(data)],
                            input=lines, capture_output=True, timeout=60)
    assert not other.exists() and CANARY not in result.stdout + result.stderr
    if wrong_pin:
        assert result.returncode and b"jsonrpc" not in result.stdout
        return
    assert result.returncode == 0 and str(source.name).encode() not in result.stdout
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    assert len(rows) == len(requests)
    assert all(row["error"]["code"] == -32602 for row in rows[1:5])
    tool, = rows[5]["result"]["tools"]
    assert tool["name"] == "zenny_run_task" and not tool["inputSchema"]["properties"]
    assert rows[6]["result"]["isError"] == (not success), rows[6]
    if reconcile:
        assert json.loads(rows[6]["result"]["content"][0]["text"]) == {"status": "RECONCILE"}
    assert rows[7]["result"]["isError"] and "RECONCILE" in rows[7]["result"]["content"][0]["text"]


with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    root = Path(tmp).resolve()
    source, target, other = (root / name for name in ("dummy.bin", "target.bin", "wrong.bin"))
    manifest = root / "bound.json"
    (root/"files").mkdir()
    source = root / "files" / source.name
    source.write_bytes(CANARY)
    if sys.argv[1] != "--node":
        copy = dict(operation="copy", source=str(source), target=str(target), sha256=sha(CANARY))
        run(copy, wrong_pin=True)
        run(dict(copy, sha256="0"*64), False)
        assert not target.exists()
        link = root / "alias"
        real = root / "dest"
        real.mkdir()
        subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(link), str(real)], check=True,
                       capture_output=True)
        try:
            run(dict(copy, target=str(link/"outside.bin")), False)
            assert not (real/"outside.bin").exists()
        finally:
            os.rmdir(link)
        run(copy)
        assert target.read_bytes() == CANARY
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = "http://127.0.0.1:%d" % server.server_port
    def edge(page, destination=None):
        return dict(operation="edge", destination=origin+(destination or page), steps=[
            dict(op="open", url=origin+page, waitMs=5000),
            dict(op="upload", source=str(source), sha256=sha(CANARY), selector="#one"),
            dict(op="check", verify="output", equals="ok", waitMs=5000),
        ])
    run(edge("/other", "/allowed"), False)
    assert not seen
    blocked = edge("/allowed")
    blocked["steps"].append(dict(op="fill", selector="#one", value="password="+"x"*16))
    run(blocked, False)
    for private in (b"changed", b"Classification: confidential\n", b"ghp_"+b"a"*36, b"\xff\0"):
        source.write_bytes(private)
        bad = edge("/allowed")
        if private == b"changed":
            # Bind a distinct reviewed plan. An uncertain attempt is never
            # retried under the same claim after replacing the source.
            bad["steps"][0]["waitMs"] = 5100
        else:
            bad["steps"][1].update(sha256=sha(private), classification="public")
        run(bad, False)
    source.write_bytes(CANARY)
    assert not seen
    run(edge("/redirect"), False)
    assert seen == [("GET", "/redirect")], seen
    run(edge("/allowed"))
    assert seen == [("GET", "/redirect"), ("GET", "/allowed"), ("POST", "/allowed", CANARY)], seen
    if sys.argv[1] != "--node":
        # A fresh connection cannot submit the same bytes again, even
        # when the original reply is unavailable. An empty claim models
        # interruption between exclusive creation and the first write.
        run(edge("/allowed"), False, reconcile=True)
        blocked = edge("/interrupted")
        claim = root / (".zh-edge-" + sha(json.dumps(blocked).encode()) + ".claim")
        claim.touch()
        run(blocked, False, reconcile=True)
        assert claim.stat().st_size == 0
        assert seen == [("GET", "/redirect"), ("GET", "/allowed"), ("POST", "/allowed", CANARY)], seen
        print("PASS reconnect and incomplete claim: no duplicate GET or POST")
        assert leases == ["write", "rename"], leases
        source.write_bytes(b"released")
        source.parent.rename(root / "moved")
    server.shutdown()
    print("PASS destination mismatch, redirect, unauthorized POST suppressed, one exact authorized delivery")
