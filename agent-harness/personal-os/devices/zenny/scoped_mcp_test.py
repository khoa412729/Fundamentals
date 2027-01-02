"""Windows stdio integration. With no arguments install an offline disposable
worker. Pass the trusted installed EXE to query child status, test a synthetic
local transfer and create one new dry Art job. Never control a live workflow.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def disposable(root):
    app, worker = root / "Harness", root / "ZennyUniversalAgent"
    app.mkdir()
    worker.mkdir()
    py = Path(sys.executable).resolve()
    (app / "python.path").write_bytes(str(py).encode())
    backend = worker / "child_backend.py"
    backend.write_bytes(b'''import json, sys
from pathlib import Path
op = sys.argv[1]
row = dict(status="VERIFIED", private="DO_NOT_RETURN", state={"live":True,"health":{"state":"IDLE"}})
if op in ("workflow-start", "execute-adaptive", "execute-interaction"):
    source = Path(sys.argv[2])
    assert source.read_bytes() == b"{}"
    try:
        with source.open("ab"):
            raise AssertionError("unlocked source")
    except PermissionError:
        pass
    with (source.parent / op).open("ab") as f:
        f.write(b"1")
elif op in ("workflow-status", "workflow-resume"):
    assert (Path(sys.argv[2]) / "recipe.json").read_bytes() == b"{}"
    if op == "workflow-resume":
        print(json.dumps(dict(status="BLOCKED_PENDING_RECEIPT_NO_REPLAY")))
        sys.exit(2)
    row.update(status="COMPLETE", verified_steps=4, stages=2, state_sha256="1"*64)
    if (Path(sys.argv[2]) / "wait").exists():
        row.update(status="PLAN_REQUIRED", continuation="CHECKPOINT_WAIT_SESSION")
elif op == "reliability-status":
    row.update(status="BLOCKED" if (Path(__file__).parent/"offline.flag").exists() else "READY", snapshot={"live":True,"identity_ok":True,"heartbeat_age":5.01,
               "lease_remaining":230.1,"pending_jobs":0,"health":{"state":"IDLE","token":"DO_NOT_RETURN"}})
else:
    assert op == "status"
print(json.dumps(row))
''')
    parent, child = (worker / s for s in ("manifest.json", "child-manifest.json"))
    for path in parent, child:
        path.write_bytes(json.dumps(dict(pins={str(backend): sha(backend)})).encode())
    subprocess.run([shutil.which("pwsh.exe") or "powershell.exe", "-NoProfile", "-NonInteractive",
                    "-File", Path(__file__).resolve().with_name("install.ps1"),
                    "-Directory", app, "-PythonPath", py, "-PythonSha256", sha(py),
                    "-RuntimePins", " ".join(map(sha, (parent, child, backend)))],
                   check=True, timeout=90)
    return app / "ZennyHarness.exe"


def request(index, method, **params):
    msg = dict(jsonrpc="2.0", method=method, params=params)
    if index is not None:
        msg["id"] = index
    return json.dumps(msg).encode() + b"\n"


initialize = request(1, "initialize", protocolVersion="2025-06-18")


def test(exe, root, synthetic):
    plan = root / "scope.json"

    def scoped(args, status, *, read=False, failed=False, bad_pin=False, discovery=False):
        plan.write_bytes(json.dumps(list(map(str, args))).encode())
        name = ("zenny_" + "_".join(args[:2])).replace("-", "_")
        calls = (initialize + request(2, "tools/call", name="zenny_copy", arguments={}) +
                 request(3, "tools/call", name=name, arguments={"target": str(root)}) +
                 request(4, "tools/call", name="zenny_batch", arguments={"steps": []}) +
                 request(None, "tools/call", name=name, arguments={}) +
                 request(5, "tools/list"))
        if not discovery:
            calls += request(6, "tools/call", name=name, arguments={})
            calls += request(7, "tools/call", name=name, arguments={})
        pin = "0"*64 if bad_pin else sha(plan)
        p = subprocess.run([exe, "mcp-scoped", plan, pin], input=calls, capture_output=True, timeout=90)
        assert b"DO_NOT_RETURN" not in p.stdout and b"private-source" not in p.stdout
        if status is None:
            assert p.returncode and b"jsonrpc" not in p.stdout
            return
        assert p.returncode == 0
        rows = [json.loads(line) for line in p.stdout.splitlines()]
        assert [r["id"] for r in rows] == list(range(1, 6 if discovery else 8))
        assert all(r["error"]["code"] == -32602 for r in rows[1:4])
        tool, = rows[4]["result"]["tools"]
        assert tool["name"] == name and not tool["inputSchema"]["properties"]
        assert tool["annotations"]["readOnlyHint"] == read
        if discovery:
            return
        for row, expected in zip(rows[5:], [status, status if read else "RECONCILE"]):
            result = row["result"]
            data = json.loads(result["content"][0]["text"])
            assert data["status"] == expected and result["isError"] == (failed or expected == "RECONCILE"), (name, data)
        return json.loads(rows[5]["result"]["content"][0]["text"])

    scoped(["child", "start"], None)
    scoped(["child", "status"], None, bad_pin=True)
    scoped(["child", "status", "ignored"], None)
    scoped(["art", "run", "../", "0"*64], None)
    scoped(["child", "execute-adaptive", "relative.json", "0"*64], None)
    scoped(["child", "workflow-resume", root], None)
    scoped(["child", "status"], "VERIFIED", read=True)
    if synthetic:
        check = [exe, "child", "reliability-status"]
        assert json.loads(subprocess.check_output(check, timeout=30))["status"]=="READY"
        offline = root / "ZennyUniversalAgent" / "offline.flag"
        offline.touch()
        try:
            blocked = subprocess.run(check, capture_output=True, timeout=30)
            assert blocked.returncode==1 and json.loads(blocked.stdout)["status"]=="BLOCKED"
        finally:
            offline.unlink()
        observed = scoped(["child", "reliability-status"], "READY", read=True)
        assert observed["health"] == "IDLE" and observed["heartbeat_age"] == 5.01
        requests = initialize + request(2, "tools/call", name="zenny_receipts", arguments={})
        out = subprocess.check_output([exe, "mcp"], input=requests, timeout=30)
        assert json.loads(out.splitlines()[1])["result"]["isError"]
        source = root / "spec.json"
        source.write_bytes(b"{}")
        scoped(["child", "workflow-start", source, "0"*64], "RECONCILE")
        assert not (root / "workflow-start").exists()
        for op in ("workflow-start", "execute-adaptive", "execute-interaction"):
            action = ["child", op, source, sha(source)]
            scoped(action, "VERIFIED")
            scoped(action, "RECONCILE")
            assert (root / op).read_bytes() == b"1"
        recipe = root / "recipe.json"
        recipe.write_bytes(b"{}")
        (root / "state.json").write_bytes(b"{}")
        inspect = ["child", "workflow-status", root, sha(recipe)]
        progress = scoped(inspect, "COMPLETE", read=True)
        assert progress == dict(status="COMPLETE", verified_steps=4, stages=2, state_sha256="1"*64)
        (root / "wait").touch()
        pending = scoped(inspect, "PLAN_REQUIRED", read=True, failed=True)
        assert pending["continuation"] == "CHECKPOINT_WAIT_SESSION"
        scoped(["child", "workflow-resume", root, sha(recipe)], "BLOCKED_PENDING_RECEIPT_NO_REPLAY", failed=True)
    source, packet, target = root / "private-source.txt", root / "packet.json", root / "output"
    source.write_bytes(b"DO_NOT_RETURN")
    action = ["handoff", "prepare", source, sha(source), "poco", packet]
    scoped(action, "PREPARED", discovery=True)
    assert not packet.exists()
    response = scoped(action, "PREPARED")
    assert response["packetSha256"] == sha(packet)
    stamp = packet.stat().st_mtime_ns
    scoped(action, "RECONCILE")
    assert packet.stat().st_mtime_ns == stamp
    receive = [packet, sha(packet), "poco", target]
    response = scoped(["handoff", "import", *receive], "IMPORTED")
    assert (target / "report.txt").read_bytes() == source.read_bytes()
    assert response["ackSha256"] == sha(target / "ack.json")
    scoped(["handoff", "verify", *receive], "VERIFIED", read=True)
    scoped(["handoff", "ack", packet, sha(packet), target / "ack.json", response["ackSha256"]],
           "ACKNOWLEDGED", read=True)
    (target / "report.txt").write_bytes(b"conflict")
    scoped(["handoff", "verify", *receive], "CONFLICT", read=True, failed=True)
    sender = root / "sender"
    sender.mkdir()
    send = ["handoff", "send", source, sha(source), "poco", sender]
    scoped([*send, "0"*64], "MISSING_CLAIM", read=True, failed=True)
    assert not any(sender.iterdir())
    offer = scoped(send, "PREPARED")
    inbox = root / "inbox"
    inbox.mkdir()
    incoming = inbox / "packet.json"
    incoming.write_bytes((sender / "packet.json").read_bytes())
    accept = ["handoff", "accept", incoming, offer["packetSha256"], "poco", root / "received"]
    ack = scoped(accept, "IMPORTED")["ackSha256"]
    assert sha(inbox / "ack.json") == ack
    scoped([*send, ack], "PENDING_ACK", read=True, failed=True)
    (sender / "ack.json").write_bytes((inbox / "ack.json").read_bytes())
    before = {file: (file.stat().st_mtime_ns, sha(file)) for file in sender.iterdir()}
    scoped([*send, ack], "ACKNOWLEDGED", read=True)
    assert before == {file: (file.stat().st_mtime_ns, sha(file)) for file in sender.iterdir()}
    art = Path(__file__).resolve().with_name("studies") / "bristle.json"
    job = json.loads(subprocess.check_output([exe, "art", "plan", art, sha(art)], timeout=20))["job"]
    output = Path(os.environ["LOCALAPPDATA"]) / "ZennyHarnessArt" / job
    intent = sha(output / "intent.json")
    scoped(["art", "status", job, intent], "PLANNED", read=True)
    scoped(["art", "run", job, "0" * 64], "RECONCILE")
    assert not (output / "claimed").exists()
    result = scoped(["art", "run", job, intent], "EXPORTED")
    assert result["job"] == job and result["png"] == sha(output / "final.png")
    assert scoped(["art", "export", job, intent], "EXPORTED", read=True)["png"] == result["png"]
    if synthetic:
        flight = art.with_name("flight.json")
        def full(name, **fields):
            packet = (initialize + request(None, "notifications/initialized") +
                      request(2, "tools/call", name="zenny_art_"+name, arguments=fields))
            response = subprocess.check_output([exe, "mcp"], input=packet, timeout=30)
            row = json.loads(response.splitlines()[-1])["result"]
            assert not row["isError"], row
            return row["content"]
        args = dict(source=str(flight), sha256=sha(flight))
        game = json.loads(full("prepare", **args)[0]["text"])["job"]
        folder = output.parent / game
        pin = sha(folder / "intent.json")
        assert scoped(["art", "run", game, pin], "EXPORTED")["job"] == game
        text, image = full("picture", job=game)
        assert image["type"] == "image" and json.loads(text["text"])["previewKind"] == "level-layout"
        source = root / "lesson.json"
        source.write_text(json.dumps(dict(project=game, observation="Keep the relay silhouettes.")))
        full("note", job=game, source=str(source), sha256=sha(source))
        assert json.loads(full("recall", query=game)[0]["text"])["results"][0]["job"] == game
        plate = folder / "final.png"
        derived = json.loads(full("plate", image=str(plate), imageSha256=sha(plate), **args)[0]["text"])["job"]
        assert sha(output.parent / derived / "render.png") == sha(plate)
        (folder / "project/flight.gd").write_bytes(b"changed")
        scoped(["art", "export", game, pin], "UNVERIFIED", read=True, failed=True)
    print("PASS scoped MCP, restricted calls, no replay, local handoff and dry Art", "fixture" if synthetic else "installed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Scoped MCP ") as directory:
        root = Path(directory).resolve()
        synthetic = len(sys.argv) == 1
        test(disposable(root) if synthetic else Path(sys.argv[1]).resolve(strict=True), root, synthetic)
