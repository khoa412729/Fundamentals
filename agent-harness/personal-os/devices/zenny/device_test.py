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
    root = Path(home).resolve()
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
print("PASS independent runtime, changed bindings, unsupported route and embedded handoff")
