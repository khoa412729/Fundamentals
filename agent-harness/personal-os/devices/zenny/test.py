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
assert status["version"] == run("native-status")["version"] == run("skill-context")["version"]
print("status", status)
ui = run("ui-test")
assert ui["pages"] == 8 and ui["controls"] >= 8 and ui["dpi"] >= 96 and ui["perMonitorV2"], ui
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

with tempfile.TemporaryDirectory() as t:
    root = Path(t).resolve()
    plan = root / "plan.json"
    stop = root / "plan.json.stop"
    entries = []
    for i in range(8):
        source = root / f"input-{i}"
        source.write_bytes(f"Tiếng Việt {i}".encode())
        entries.append(dict(source=str(source), target=str(root / f"output-{i}"),
                            sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    plan.write_text(json.dumps(entries))
    stop.touch()
    assert run("copy-plan", plan, "3", code=1)["verified"] == 0
    stop.unlink()
    first = Path(entries[0]["source"])
    original = first.read_bytes()
    first.write_bytes(b"changed")
    assert run("copy-plan", plan, "3", code=1)["verified"] == 7
    assert not Path(entries[0]["target"]).exists()
    assert run("inspect-plan", plan, "2", code=1)["verified"] == 7
    first.write_bytes(original)
    resumed = run("copy-plan", plan, "3")
    assert [r["status"] for r in resumed["results"]] == ["COPIED"] + ["ALREADY_MATCHES"] * 7
    assert run("inspect-plan", plan, "2")["verified"] == 8
    for item in entries:
        assert Path(item["target"]).read_bytes() == Path(item["source"]).read_bytes()
    Path(entries[0]["target"]).write_bytes(b"conflict")
    assert run("inspect-plan", plan, "2", code=1)["results"][0]["status"] == "CONFLICT"
    assert run("copy-plan", plan, "2", code=1)["verified"] == 7
    assert Path(entries[0]["target"]).read_bytes() == b"conflict"

# Kill only our worker. A final destination is the independent publish witness.
with tempfile.TemporaryDirectory() as t:
    import time
    root = Path(t).resolve()
    plan = root / "restart.json"
    source = root / "input"
    source.write_bytes(bytes(512 * 1024))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    entries = [dict(source=str(source), target=str(root / str(i)), sha256=digest)
               for i in range(64)]
    plan.write_text(json.dumps(entries))
    with subprocess.Popen([exe, "copy-plan", plan, "1"], stdout=subprocess.PIPE) as worker:
        try:
            deadline = time.monotonic() + 20
            while not (root / "2").exists() and worker.poll() is None:
                assert time.monotonic() < deadline
                time.sleep(.002)
        finally:
            worker.kill()
            worker.wait(timeout=10)
    partial = run("inspect-plan", plan, "3", code=1)["verified"]
    assert 3 <= partial < 64
    resumed = run("copy-plan", plan, "3")
    assert sum(r["status"] == "ALREADY_MATCHES" for r in resumed["results"]) == partial
    assert run("inspect-plan", plan, "3")["verified"] == 64
    assert all(hashlib.sha256(Path(x["target"]).read_bytes()).hexdigest() == digest for x in entries)
    print("PASS process kill", partial, "to 64")
