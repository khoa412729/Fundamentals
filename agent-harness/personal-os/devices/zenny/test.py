"""Run against the built app on Windows without interacting with the user's desktop."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()


def run(*args, code=0):
    p = subprocess.run([exe, *args], capture_output=True)
    if p.returncode != code:
        raise RuntimeError((p.returncode, p.stdout[:200]))
    return json.loads(p.stdout)


status = run("status")
assert status["nativeCopy"]
print("status", status)
assert run("ui-test")["controls"] >= 7
with tempfile.TemporaryDirectory() as t:
    root = Path(t)
    src = root / "Ti\u1ebfng Vi\u1ec7t.txt"
    dst = root / "copy 01.txt"
    data = bytes(range(256)) * 4096
    src.write_bytes(data)
    receipt = run("copy", src, dst)
    assert receipt == dict(status="COPIED", bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    assert dst.read_bytes() == data
    stamp = dst.stat().st_mtime_ns
    assert run("copy", src, dst)["status"] == "ALREADY_MATCHES"
    assert dst.stat().st_mtime_ns == stamp
    src.write_bytes(b"")
    assert run("copy", src, dst, code=1)["status"] == "FAILED"
    assert dst.read_bytes() == data
    dst.unlink()
    assert run("copy", src, dst)["bytes"] == 0
    dst.unlink()
    writers = [subprocess.Popen([exe, "copy", src, dst], stdout=subprocess.PIPE) for _ in range(2)]
    outcomes = sorted(json.loads(p.communicate()[0])["status"] for p in writers)
    assert outcomes == ["ALREADY_MATCHES", "COPIED"]
    assert len(list(root.iterdir())) == 2
    assert run("copy", root / "missing", dst, code=1)["status"] == "FAILED"
print("PASS: dashboard render, Unicode, digest, repeat, conflict, empty, concurrent, missing")
