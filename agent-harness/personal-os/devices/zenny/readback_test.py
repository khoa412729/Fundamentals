"""The POST commits but the client never receives confirmation."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import uuid

exe = Path(sys.argv[1]).resolve()
requests = []
commits = set()
duplicate = False
token = uuid.uuid4().hex


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        if self.path == "/receipt":
            body = "".join("<output>" + key + "</output>" for key in commits)
            self.wfile.write((body * (2 if duplicate else 1)).encode())
        else:
            self.wfile.write(("""<button onclick="fetch('/%s',{method:'POST'})">Save</button>
                <output>pending</output>""" % token).encode())

    def do_POST(self):
        # A transport retry can reach this endpoint even with one UI click.
        key = self.path[1:]
        requests.append(key)
        commits.add(key)
        self.close_connection = True


def call(*args):
    return json.loads(subprocess.check_output([exe, *args], timeout=25))


def wait(job):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        row = call("bundle-status", root, job)
        if row["status"] not in ("UNKNOWN", "RUNNING"):
            print(row, flush=True)
            return row
        time.sleep(.1)
    raise TimeoutError()


with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    root = Path(folder).resolve()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/" % server.server_port
    source = root / "actions.json"
    steps = [dict(op="open", url=url),
             dict(op="click", selector="button", verify="output", equals="saved", waitMs=1200,
                  witness=dict(url=url + "receipt", verify="output", equals=token))]
    source.write_bytes(json.dumps(steps).encode())
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    job = call("desktop-browser", source, root, digest)["job"]
    parent = wait(job)
    assert parent["status"] == "RECONCILE" and parent["completed"] == 1 and commits == {token}, len(commits)
    attempts = len(requests)
    assert attempts >= 1 and set(requests) == commits
    fields = dict(source=str(source), directory=str(root), sha256=digest, job=job)
    messages = [dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
                capabilities={}, clientInfo=dict(name="readback", version="1"))),
                dict(method="notifications/initialized"),
                dict(id=2, method="tools/call", params=dict(name="zenny_desktop_readback", arguments=fields))]
    wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
    reply = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=30)
    result = json.loads(reply.splitlines()[-1])["result"]
    assert not result["isError"]
    check = wait(json.loads(result["content"][0]["text"])["job"])
    assert check["parentJob"] == job and check["desktop"] != parent["desktop"]
    assert check["checkedStep"] == 2 and check["effect"] == "MATCH" and check["status"] == "VERIFIED"
    assert token not in json.dumps(check) and url not in json.dumps(check)
    duplicate = True
    ambiguous = wait(call("desktop-readback", source, root, digest, job)["job"])
    assert ambiguous["status"] == "DUPLICATE_WITNESS" and ambiguous["effect"] == "AMBIGUOUS"
    assert len(requests) == attempts
    source.write_bytes(source.read_bytes() + b" ")
    other = hashlib.sha256(source.read_bytes()).hexdigest()
    stale = wait(call("desktop-readback", source, root, other, job)["job"])
    assert stale["effect"] == "UNCONFIRMED" and stale["status"] != "VERIFIED"
    assert commits == {token} and wait(job) == parent
    server.shutdown()
    print("PASS lost POST reply, independent readback, changed plan rejected, one commit, HTTP attempts", attempts)
