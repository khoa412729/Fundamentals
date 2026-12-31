"""Local Edge integration. The disposable loopback server is the independent witness."""
import hashlib
import json
import os
import tempfile
import time
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from contextlib import ExitStack


def main():
    exe = Path(sys.argv[1]).resolve()
    saved = []
    committed = threading.Event()
    value = "Ti\u1ebfng Vi\u1ec7t \U0001f680 \u0110\u1eb7ng"
    class Page(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path != "/":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(("""<!doctype html><input id=name><input type=password>
            <input type=checkbox id=box><button id=save>Save</button><button disabled>Other</button>
            <output id=state>""" + ("saved" if saved else "new") + """</output>
            <span id=dup></span><span id=dup></span><span id="a:b"></span>
            <div id=outer style="height:100px;overflow:auto">
              <div style="height:400px"></div>
              <div id=inner style="height:70px;overflow:auto">
                <div style="height:400px"></div>
                <a id=deep href="#clicked">Nested link</a>
              </div>
            </div>
            <div hidden id=hidden></div><div id=position></div>
            <script>
            const outerBox=document.querySelector('#outer'), innerBox=document.querySelector('#inner')
            const originalFocus=document.activeElement
            innerBox.onscroll=outerBox.onscroll=()=>{
              if (innerBox.scrollTop && outerBox.scrollTop && document.activeElement===originalFocus)
                document.querySelector('#position').textContent='scrolled'
            }
            window.onbeforeprint=()=>{
              if (location.hash === '#redirect') history.replaceState(null, '', '#changed')
            }
            document.querySelector('#box').onchange=()=>{
              const button=document.createElement('button');
              button.disabled=true; button.id='ready'; document.body.append(button);
              setTimeout(()=>{ button.disabled=false; button.textContent='ready' }, 120)
            }
            document.querySelector('#save').onclick=async()=>{
              await fetch('/',{method:'POST', body:document.querySelector('#name').value});
              document.querySelector('#state').textContent='saved'
            }
            </script>""").encode())

        def do_POST(self):
            saved.append(self.rfile.read(int(self.headers["Content-Length"])).decode())
            committed.set()
            self.send_response(204)
            self.end_headers()

    with ExitStack() as stack:
        profiles = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        server = stack.enter_context(ThreadingHTTPServer(("127.0.0.1", 0), Page))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        stack.callback(server.shutdown)
        url = "http://127.0.0.1:%d/" % server.server_port
        def launch(mode="browser"):
            p = subprocess.Popen([exe, mode], stdin=-1, stdout=-1, env=dict(os.environ, TEMP=str(profiles), TMP=str(profiles)))
            stack.callback(p.wait)
            stack.callback(p.kill)
            return p

        def send(steps):
            client.stdin.write((json.dumps(steps, ensure_ascii=False)+"\n").encode())
            client.stdin.flush()

        def batch(steps, expected):
            send(steps)
            raw = client.stdout.readline()
            assert value.encode() not in raw and url.encode() not in raw
            response = json.loads(raw)
            states = [r["status"] for r in response["results"]]
            assert states == expected, response
            print(response["ms"], states, flush=True)
            return response["results"]

        navigate = dict(op="open", url=url)
        fill = dict(op="fill", selector="#name", value=value, expected="")
        click = dict(op="click", selector="#save", verify="#state", equals="saved")
        client = launch()
        batch([navigate, fill, fill], ["VERIFIED", "VERIFIED", "ALREADY_MATCHES"])
        def verify_pdf(row, target):
            data = target.read_bytes()
            assert data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")
            assert b"/Type /Page" in data and b"startxref" in data
            assert row["bytes"] == len(data) and row["sha256"] == hashlib.sha256(data).hexdigest()
        pdf = profiles / "Ti\u1ebfng Vi\u1ec7t.pdf"
        export = dict(op="pdf", target=str(pdf))
        batch([dict(export, target="relative.pdf")], ["INVALID_REQUEST"])
        batch([dict(export, target=str(pdf.with_suffix(".txt")))], ["INVALID_REQUEST"])
        pdf.write_bytes(b"keep")
        batch([export, click], ["TARGET_EXISTS"])
        assert pdf.read_bytes() == b"keep"
        pdf.unlink()
        verify_pdf(batch([export], ["VERIFIED"])[0], pdf)
        snapshot = dict(op="snapshot")
        row = batch([dict(snapshot, limit=2)], ["OBSERVED"])[0]
        assert row["truncated"] and len(row["controls"]) == 2
        assert row["controls"][0]["selector"] == "#name"
        assert row["controls"][1]["type"] == "password"
        assert all("value" not in x for x in row["controls"])
        spans = batch([dict(snapshot, selector="span")], ["OBSERVED"])[0]
        assert not spans["truncated"]
        assert [x["selector"] for x in spans["controls"]] == [None, None, r"#a\:b"]
        batch([dict(op="inspect", selector=spans["controls"][-1]["selector"])], ["OBSERVED"])
        batch([dict(snapshot, limit=0), click], ["INVALID_REQUEST"])
        scroll = dict(op="scroll", selector="#deep")
        scrolled = dict(op="check", verify="#position", equals="scrolled", waitMs=2000)
        batch([dict(scroll, selector="#hidden"), click], ["NOT_RENDERED"])
        batch([dict(scroll, selector="#dup"), click], ["NO_UNIQUE_TARGET"])
        moved = batch([scroll, scrolled, scroll], ["VERIFIED", "VERIFIED", "ALREADY_MATCHES"])
        assert moved[0]["x"] > 0 and moved[0]["y"] > 0
        batch([dict(fill, value="wrong"), click], ["STALE"])
        batch([dict(fill, selector="input")], ["NO_UNIQUE_TARGET"])
        batch([dict(fill, selector="input[type=password]")], ["UNSUPPORTED"])
        batch([dict(click, selector="button:disabled")], ["DISABLED"])
        batch([dict(click, expected="other")], ["STALE"])
        batch([dict(click, verify="button")], ["NO_UNIQUE_WITNESS"])
        probe = dict(op="inspect", selector="#box")
        change = dict(op="toggle", selector="#box", checked=True)
        rows = batch([probe, change, change, probe],
                     ["OBSERVED", "VERIFIED", "ALREADY_MATCHES", "OBSERVED"])
        assert rows[0]["checked"] is False and rows[-1]["checked"] is True
        ready = dict(op="wait", selector="#ready", waitMs=3000)
        batch([ready, dict(op="check", verify="#ready", equals="ready", waitMs=0)],
              ["VERIFIED", "VERIFIED"])
        for selector in ("button", "button:disabled", "#absent"):
            batch([dict(ready, selector=selector, waitMs=20), click], ["TIMEOUT"])
        assert not saved
        # Drop the caller without consuming the receipt after a confirmed write.
        send([click])
        assert committed.wait(10) and saved == [value]
        client.kill()
        client.wait()
        client = launch()
        batch([navigate, click, dict(op="check", verify="#state", equals="saved")],
              ["VERIFIED", "ALREADY_MATCHES", "VERIFIED"])
        batch([dict(op="check", verify="output", equals="missing", waitMs=20)], ["TIMEOUT"])
        # Also verify an acknowledged asynchronous effect in a fresh document.
        saved.clear()
        batch([navigate, fill, dict(click, expected="new"), click],
              ["VERIFIED", "VERIFIED", "VERIFIED", "ALREADY_MATCHES"])
        assert saved == [value]
        changed = profiles / "changed.pdf"
        batch([dict(navigate, url=url+"#redirect"), dict(export, target=str(changed))],
              ["VERIFIED", "PAGE_CHANGED"])
        assert not changed.exists()
        client.stdin.close()
        assert client.wait(timeout=20) == 0 and saved == [value]
        saved.clear()
        prior = set(profiles.glob("ZennyBrowser-*"))
        client = launch("mcp")
        def rpc(method, params):
            send(dict(jsonrpc="2.0", id=1, method=method, params=params))
            raw = client.stdout.readline()
            assert value.encode() not in raw and url.encode() not in raw
            return json.loads(raw)["result"]

        rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                               clientInfo=dict(name="edge-test", version="1")))
        send(dict(jsonrpc="2.0", method="notifications/initialized"))
        def edge(steps, expected="VERIFIED"):
            reply = rpc("tools/call", dict(name="zenny_edge", arguments=dict(steps=steps)))
            row = json.loads(reply["content"][0]["text"])
            assert row["status"] == expected and reply["isError"] == (expected != "VERIFIED"), row
            print("edge MCP", row["ms"], [x["status"] for x in row["results"]], flush=True)
            return row["results"]

        check = dict(op="check", verify="#state", equals="saved")
        import ctypes
        user = ctypes.windll.user32
        user.GetForegroundWindow.restype = ctypes.c_void_p
        def endpoints():
            return user.GetForegroundWindow(), user.GetClipboardSequenceNumber()
        before = endpoints()
        start = time.perf_counter()
        rows = edge([navigate, fill, change, probe, ready, click, check])
        elapsed = round((time.perf_counter() - start)*1000)
        after = endpoints()
        print("MCP roundtrip ms, foreground and clipboard endpoints equal", elapsed,
              before[0] == after[0], before[1] == after[1])
        assert len(rows) == 7 and rows[3]["checked"] and saved == [value]
        report = profiles / "report.pdf"
        verify_pdf(edge([dict(export, target=str(report)), check])[0], report)
        assert edge([scroll, scrolled])[0]["status"] == "VERIFIED"
        discovery = edge([snapshot])[0]
        assert any(x["selector"] == "#box" and x["checked"] for x in discovery["controls"])
        assert edge([click])[0]["status"] == "ALREADY_MATCHES"
        assert len(edge([dict(fill, value="wrong"), click], "STALE")) == 1
        assert not rpc("tools/call", dict(name="zenny_edge_close", arguments={}))["isError"]
        assert not set(profiles.glob("ZennyBrowser-*")) - prior
        assert edge([navigate, click, check])[1]["status"] == "ALREADY_MATCHES"
        client.stdin.close()
        assert client.wait(timeout=20) == 0 and saved == [value]
        deadline = time.monotonic() + 15
        while list(profiles.glob("ZennyBrowser-*")) and time.monotonic() < deadline:
            time.sleep(.1)
        assert not list(profiles.glob("ZennyBrowser-*"))
        print("PASS one independent commit, reconnect, UTF-8 and compact receipts")


if __name__ == "__main__":
    main()
