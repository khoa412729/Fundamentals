"""A pinned file selection is separate from submission. Verify bytes over HTTP."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

received = []


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"""<!doctype html><input type=file id=one><input type=file multiple id=many>
            <input type=file disabled id=blocked><input type=file id=clear onchange="this.value=''">
            <button>Send</button><output>new</output><script>
            document.querySelector('button').onclick=async()=>{
              const selected=document.querySelector('#one').files[0]
              await fetch('/',{method:'POST',body:selected})
              document.querySelector('output').textContent='sent'
            }</script>""")

    def do_POST(self):
        received.append(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(204)
        self.end_headers()


with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    source = Path(folder).resolve() / "Tiếng Việt 001.bin"
    payload = bytes(range(256)) + "Dữ liệu".encode()
    source.write_bytes(payload)
    url = "http://127.0.0.1:%d/" % server.server_port
    attach = dict(op="upload", selector="#one", source=str(source), sha256=hashlib.sha256(payload).hexdigest())
    submit = dict(op="click", selector="button", verify="output", expected="new", equals="sent")
    with subprocess.Popen([Path(sys.argv[1]).resolve(), "browser"], stdin=-1, stdout=-1) as child:
        def batch(steps, status):
            child.stdin.write((json.dumps(steps)+"\n").encode())
            child.stdin.flush()
            line = child.stdout.readline()
            assert source.name.encode() not in line and url.encode() not in line
            row = json.loads(line)
            assert row["status"] == status and len(row["results"]) == 1, row
            print(status, row["ms"], flush=True)
            return row["results"][0]

        batch([dict(op="open", url=url)], "VERIFIED")
        batch([dict(attach, source="relative.bin"), submit], "INVALID_REQUEST")
        batch([dict(attach, sha256="0"*64), submit], "STALE")
        batch([dict(attach, selector="input"), submit], "NO_UNIQUE_TARGET")
        batch([dict(attach, selector="#many"), submit], "UNSUPPORTED")
        batch([dict(attach, selector="#blocked"), submit], "DISABLED")
        batch([dict(attach, selector="#clear"), submit], "RECONCILE")
        row = batch([attach], "VERIFIED")
        assert row["bytes"] == len(payload) and row["sha256"] == attach["sha256"]
        batch([attach, submit], "STALE")
        assert not received
        source.write_bytes(b"later change")
        batch([submit], "VERIFIED")
        assert received == [payload]
        child.stdin.close()
        assert child.wait(timeout=20) == 0
    server.shutdown()
    print("PASS pinned bytes, exact single upload and independent HTTP readback")
