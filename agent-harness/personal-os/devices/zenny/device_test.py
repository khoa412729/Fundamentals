"""Windows integration test with a disposable worker and no agent.py."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import deployment_audit


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(*args, ok=True):
    p = subprocess.run([exe, *args], capture_output=True, timeout=45,
                       env=dict(os.environ, ZENNY_FIXTURE_MARKER="local test only"))
    assert (p.returncode == 0) == ok, (args[0], p.returncode)
    return json.loads(p.stdout)


with tempfile.TemporaryDirectory(prefix="Zenny independent ") as home:
    root = Path(home).resolve() / "Runtime"
    root.mkdir()
    app = root / "ZennyHarness"
    worker = root / "ZennyUniversalAgent"
    app.mkdir()
    worker.mkdir()
    exe = app / "ZennyHarness.exe"
    py = Path(sys.executable).resolve()
    (app / "python.path").write_bytes(str(py).encode())
    flag = worker / "observed"
    dependency = worker / "sample"
    dependency.write_bytes(b"reviewed input")
    backend = worker / "child_backend.py"
    backend.write_text('''import os, sys, json
from pathlib import Path
assert "ZENNY_FIXTURE_MARKER" not in os.environ
if sys.argv[1:] == ["execute-plan", "test"]:
    print("{")
    sys.exit(1)
if sys.argv[1:] == ["workflow-resume", "uncertain"]:
    print(json.dumps({"status": "BLOCKED_PENDING_RECEIPT_NO_REPLAY"}))
    sys.exit(2)
if sys.argv[1:] == ["status"] and Path(__file__).parent.name.startswith("ZennyHarness.Worker-"):
    print(json.dumps({"status":"VERIFIED","state":{"live":True,"health":{"state":"IDLE"}}}))
    sys.exit(0)
assert sys.argv[1:] == ["status"]
try:
    with Path(__file__).with_name("sample").open("ab"):
        raise AssertionError("dependency left writable during dispatch")
except PermissionError:
    pass
Path(__file__).with_name("observed").touch()
print(json.dumps({"status":"VERIFIED","state":{"live":False,"health":{"state":"STOPPED"}}}))
''', encoding="utf-8")
    parent = worker / "manifest.json"
    parent.write_bytes(json.dumps(dict(pins={str(dependency): digest(dependency)})).encode())
    child = worker / "child-manifest.json"
    child.write_bytes(json.dumps(dict(pins={str(backend): digest(backend)})).encode())
    components = (parent, child, backend)
    pins = " ".join(map(digest, components))
    installer = Path(__file__).with_name("install.ps1").resolve()
    # Match pwsh on CI. A nested Windows PowerShell 5 process there
    # inherits the wrong module search path for Get-FileHash.
    shell = shutil.which("pwsh.exe") or "powershell.exe"
    subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File", installer,
                    "-Directory", app, "-PythonPath", py, "-PythonSha256", digest(py),
                    "-RuntimePins", pins], check=True, timeout=90)
    assert not flag.exists()
    before = digest(exe)
    checked = deployment_audit.audit(app, before, call("native-status")["version"], runtime=True)
    assert checked["status"] == "VERIFIED", checked
    assert checked["runtime"]["profile"] == "INTEGRATED"
    assert checked["runtime"]["child-manifest.jsonFiles"] == dict(total=1, matched=1)
    assert not flag.exists()
    unbound = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File", installer,
                              "-Directory", app], capture_output=True, timeout=90)
    assert unbound.returncode and digest(exe) == before and not flag.exists()
    status = call("status")["agent"]
    assert status["parent_verified"] and status["pins"] == 1 and status["entrypoint"] == "harness"
    assert status["child_query_verified"] and status["worker"] == "OFFLINE" and status["stopped_reported"]
    assert flag.is_file() and call("child", "status")["status"] == "VERIFIED"
    flag.unlink()
    assert call("child", "execute-plan", "test", ok=False)["status"] == "RECONCILE"
    for args in (("child", "start"), ("child", "status", "extra"), ("child", "unknown")):
        call(*args, ok=False)
        assert not flag.exists()
    for path in (*components, dependency):
        old = path.read_bytes()
        path.write_bytes(old + b" ")
        call("child", "status", ok=False)
        assert call("status")["agent"] is None and not flag.exists()
        path.write_bytes(old)
    source = root / "input.tsv"
    packet = root / "packet.json"
    directory = root / "output"
    source.write_bytes("Test\tTiếng Việt".encode())
    previous = Path.cwd()
    try:
        os.chdir(root)
        offer = call("handoff", "prepare", source.name, digest(source), "poco", packet.name)
    finally:
        os.chdir(previous)
    assert offer["packetSha256"] == digest(packet)
    assert call("handoff", "import", packet, digest(packet), "zenny", directory,
                ok=False)["status"] == "WRONG_RECIPIENT"
    assert not directory.exists()
    receipt = call("handoff", "import", packet, digest(packet), "poco", directory)
    assert (directory / "report.tsv").read_bytes() == source.read_bytes()
    assert call("handoff", "ack", packet, digest(packet), directory / "ack.json",
                receipt["ackSha256"])["status"] == "ACKNOWLEDGED"
    assert not flag.exists()
    assert call("child", "workflow-resume", "uncertain", ok=False)["status"] == "BLOCKED_PENDING_RECEIPT_NO_REPLAY"
    assert call("handoff", "verify", packet, digest(packet), "poco", directory)["status"] == "VERIFIED"
    out = root / "exchange"
    first = call("handoff", "send", source, digest(source), "poco", out)
    imported = call("handoff", "accept", out / "packet.json", first["packetSha256"], "poco", root / "received")
    assert call("handoff", "send", source, digest(source), "poco", out, imported["ackSha256"])["status"] == "ACKNOWLEDGED"
    # This fixture uses an external engine and a private queue adapter.
    engine = root / "engine"
    engine.write_bytes(b"synthetic")
    parent.write_bytes(json.dumps(dict(pins={str(engine): digest(engine).upper()})).encode())
    child.write_bytes(json.dumps(dict(pins={str(backend): digest(backend), str(engine): digest(engine).upper()})).encode())
    packer = installer.with_name("pack_worker.py")
    package = json.loads(subprocess.check_output([py, "-I", "-B", "-S", packer, worker, *map(digest, components)]))
    worker.rename(root / "disconnected")
    subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File", installer,
                    "-Directory", app, "-PythonPath", py, "-PythonSha256", digest(py),
                    "-RuntimePins", package["runtimePins"], "-WorkerId", package["workerId"]], check=True, timeout=90)
    checked = deployment_audit.audit(app, digest(exe), call("native-status")["version"], before, runtime=True)
    assert checked["status"] == "VERIFIED" and checked["runtime"]["profile"] == "DEDICATED", checked
    status = call("status")["agent"]
    assert status["worker"] == "LIVE_IDLE_REPORTED" and status["dedicated"] and status["child_pins"] == 2
    assert not status["packaged_engine"]
    engine.write_bytes(b"changed")
    assert call("status")["agent"] is None
    call("child", "status", ok=False)
    # Switch to an engine that can run with all shared source paths gone.
    before = digest(exe)
    worker.mkdir()
    module = root / "queue_cli.py"
    module.write_bytes(b"READY = True")
    backend.write_text("""import json, os, runpy, sys
from pathlib import Path
assert sys.argv[1:] == ["status"]
assert os.environ.get("PYTHONDONTWRITEBYTECODE") == "1"
module = Path(__file__).parent / "engine" / "queue_cli.py"
assert runpy.run_path(str(module))["READY"]
try:
    with module.open("ab"):
        raise AssertionError("engine left writable during dispatch")
except PermissionError:
    pass
print(json.dumps({"status":"VERIFIED","state":{"live":True,"health":{"state":"IDLE"}}}))
""", encoding="utf-8")
    parent.write_bytes(json.dumps(dict(pins={str(module): digest(module)})).encode())
    child.write_bytes(json.dumps(dict(pins={str(backend): digest(backend), str(module): digest(module)})).encode())
    plan = root / "engine-plan.json"
    plan.write_bytes(json.dumps(dict(files={str(module): module.name})).encode())
    package = json.loads(subprocess.check_output([py, "-I", "-B", "-S", packer, worker,
                                                 *map(digest, components), "--engine-map", plan, digest(plan)]))
    assert not any(row["external"] for row in package["dependencies"].values())
    worker.rename(root / "retired")
    module.unlink()
    subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File", installer,
                    "-Directory", app, "-PythonPath", py, "-PythonSha256", digest(py),
                    "-RuntimePins", package["runtimePins"], "-WorkerId", package["workerId"]], check=True, timeout=90)
    private = root / ("ZennyHarness.Worker-" + package["workerId"]) / "engine"
    (private / "apps-job-42").mkdir()
    (private / "apps-job-42" / "output.arbitrary").touch()
    journal = private / "jobs.jsonl"
    journal.write_bytes(b"journal")
    (private / "finish.flag").touch()
    (private / "record.part").touch()
    checked = deployment_audit.audit(app, digest(exe), call("native-status")["version"], before, runtime=True)
    assert checked["status"] == "VERIFIED", checked
    status = call("status")["agent"]
    assert status["packaged_engine"] and status["worker"] == "LIVE_IDLE_REPORTED"
    skill = call("skill-context")["skill"]
    assert skill["available"] and "ZennyHarness.exe" in skill["instructions"]
    assert all(skill["references"][key] for key in ("interaction", "app_cards"))
    assert call("receipts")["counts"] == {"UNAVAILABLE": 1}
    # Migrate a permanent stop once. Both inputs can then go offline.
    old = worker / "jobs" / "archived01"
    old.mkdir(parents=True)
    old_copies = root.parent / "Sandbox" / "zenny-universal-runtime-candidate-v28" / "jobs"
    # The runtime normally lives one directory below the workspace. This
    # test must never write outside its own temporary tree.
    assert root.parent == Path(home).resolve()
    old_copies.mkdir(parents=True)
    (old / "request.json").write_bytes(b'{"id":"archived01","op":"verified_file_copy"}')
    (old / "receipt.json").write_bytes(json.dumps(dict(
        id="archived01", operation="verified_file_copy", status="STOPPED_NO_RETRY",
        backend_exit=1, receipt=dict(status="STOPPED", reason="BACKEND_RECEIPT_MISSING"))).encode())
    expected = dict(source="ARCHIVE", counts=dict(STOPPED_UNCONFIRMED_NO_RETRY=1))
    assert call("import-history") == call("import-history") == expected
    worker.rename(root / "offline-history")
    old_copies.rename(old_copies.with_name("prior"))
    assert call("receipts") == expected
    assert call("status")["agent"]["packaged_engine"]
    assert call("skill-context")["skill"] == skill
    (private / "shadow").mkdir()
    for extra in (private / "shadow" / "__init__.py", private / "shadow.DLL", private / "shadow.pyc"):
        extra.touch()
        call("child", "status", ok=False)
        assert call("status")["agent"] is None
        extra.unlink()
    assert call("child", "status")["status"] == "VERIFIED"
    (private / module.name).write_bytes(b"READY = False")
    call("child", "status", ok=False)
    assert journal.read_bytes() == b"journal"
print("PASS independent runtime, packaged engine, changed bindings, unsupported route and embedded handoff")
