"""Disposable package checks offline and full side-by-side upgrade on Windows."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from deployment_audit import audit, NOTICES
from runtime_audit import metadata


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(path):
    return {p.relative_to(path): (digest(p), p.stat().st_mtime_ns) for p in path.rglob("*") if p.is_file()}


def run(root):
    here = Path(__file__).resolve().parent
    python = Path(sys.executable).resolve()
    worker_id = "a" * 64
    worker = root / ("ZennyHarness.Worker-" + worker_id)
    engine = worker / "engine"
    engine.mkdir(parents=True)
    module = engine / "queue.py"
    module.write_bytes(b"raise AssertionError('no execution')")
    (engine / "jobs.jsonl").write_bytes(b"existing session data")
    parent, child, backend = [worker / name for name in ("manifest.json", "child-manifest.json", "child_backend.py")]
    backend.write_bytes(b'from pathlib import Path\nPath(__file__).with_name("observed").touch()')
    for path, files in ((parent, [module]), (child, [module, backend])):
        path.write_bytes(json.dumps({"pins": {str(f): digest(f) for f in files}}).encode())
    pins = [digest(p) for p in (parent, child, backend)]
    expected = snapshot(worker)
    old = root / "Current"
    new = root / "New build"

    def preflight(ok):
        cmd = [python, "-I", "-B", "-S", here / "provision_audit.py", new, worker_id,
               python, digest(python), *pins]
        result = subprocess.run(cmd, capture_output=True, timeout=30)
        assert result.returncode == int(not ok) and not result.stderr
        assert (json.loads(result.stdout)["status"] == "VERIFIED") == ok
        assert str(root.name).encode() not in result.stdout and not new.exists()

    preflight(True)
    extra = engine / "shadow.py"
    extra.touch()
    preflight(False)
    extra.unlink()
    assert snapshot(worker) == expected
    print("PASS isolated worker preflight without code execution")
    if os.name != "nt":
        return

    shell = shutil.which("pwsh.exe") or "powershell.exe"

    def provision(target, options, ok=False):
        command = """
$ErrorActionPreference = 'Stop'
$row = [Console]::In.ReadToEnd() | ConvertFrom-Json
$params = @{}
foreach ($item in $row.options.PSObject.Properties) { $params[$item.Name] = $item.Value }
$script = $row.script
& $script -Directory $row.directory @params | ConvertTo-Json -Depth 6 -Compress
"""
        data = dict(script=here / "provision.ps1", options=options, directory=target)
        result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", command],
                                input=json.dumps(data, default=str).encode(), capture_output=True, timeout=120)
        assert (result.returncode == 0) == ok, (target.name, result.returncode, result.stderr[-500:])
        assert not list(root.glob(".zh-provision-*"))
        if ok:
            row = json.loads(result.stdout)
            assert row["status"] == "VERIFIED" and row["worker"] == "NOT_QUERIED"
            assert row["sha256"].lower() == digest(target / "ZennyHarness.exe")
            return row

    config = dict(PythonPath=python, PythonSha256=digest(python), WorkerId=worker_id, RuntimePins=" ".join(pins))
    provision(old, dict(config, PythonSha256="0" * 64))
    assert not old.exists()
    first = provision(old, config, True)
    assert first["rollback"] == "NOT_APPLICABLE"
    image = old / "ZennyHarness.exe"
    binding = dict(SourceExe=image, ExpectedSha256=digest(image))
    notices = "notices-" + digest(image).upper()
    earlier = old / notices / NOTICES[-1]
    earlier.write_bytes(b"attribution from prior release")
    original = snapshot(old)
    provision(new, dict(binding, ExpectedSha256="0" * 64))
    cfg = old / "python.path"
    saved = cfg.read_bytes()
    cfg.write_bytes(b"C:\\wrong.exe")
    provision(new, binding)
    cfg.write_bytes(saved)
    os.utime(cfg, ns=(cfg.stat().st_atime_ns, original[Path("python.path")][1]))
    missing = engine / "missing"
    module.rename(missing)
    provision(new, binding)
    missing.rename(module)
    assert not new.exists() and snapshot(old) == original
    second = provision(new, binding, True)
    assert second["rollback"] == "VERIFIED" and second["previous"].lower() == digest(image)
    current = new / "ZennyHarness.exe"
    assert metadata(current)["pins"] == metadata(image)["pins"]
    assert audit(new, digest(current), second["version"], digest(image), True, first["version"])["status"] == "VERIFIED"
    assert (new / notices / earlier.name).read_bytes() == earlier.read_bytes()
    installed = snapshot(new)
    provision(new, binding)
    assert snapshot(new) == installed and snapshot(old) == original and snapshot(worker) == expected
    subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File", here / "install.ps1",
                    "-Directory", new, "-Rollback", "-ExpectedSha256", digest(image)], check=True, timeout=90)
    assert digest(current) == digest(image) and snapshot(worker) == expected and snapshot(old) == original
    print("PASS bootstrap, drift rejection, no replacement, trusted side-by-side install and rollback")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Zenny provisioning ") as temp:
        run(Path(temp).resolve())
