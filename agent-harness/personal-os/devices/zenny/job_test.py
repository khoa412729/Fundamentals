"""Disconnect the launching MCP process and independently reconcile its output."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import time

exe = Path(sys.argv[1]).resolve()


def rpc(name, fields):
    messages = [
        dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
            capabilities={}, clientInfo=dict(name="job", version="1"))),
        dict(method="notifications/initialized"),
        dict(id=2, method="tools/call", params=dict(name="zenny_" + name, arguments=fields))]
    wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
    data = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=30)
    result = json.loads(data.splitlines()[-1])["result"]
    assert not result["isError"], result
    return json.loads(result["content"][0]["text"])


with tempfile.TemporaryDirectory(prefix="Job handoff ") as temp:
    root = Path(temp).resolve()
    src = root / "report.txt"
    src.write_bytes("Kiểm tra".encode())
    fields = dict(source=str(src), directory=str(root), format="pdf",
                  sha256=hashlib.sha256(src.read_bytes()).hexdigest())
    start = rpc("bundle_start", fields)
    assert start["status"] == "STARTED"
    job = start["job"]
    query = dict(directory=str(root), job=job)
    seen = []
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        row = json.loads(subprocess.check_output([exe, "bundle-status", root, job]))
        seen.append(row["status"])
        if seen[-1] not in ("UNKNOWN", "RUNNING"):
            break
        time.sleep(.08)
    assert seen[-1] == "VERIFIED", seen
    assert "RUNNING" in seen, "No overlap observed between disconnected client and worker"
    assert rpc("bundle_status", query)["pdf"] == "PUBLISHED"
    assert rpc("bundle_stop", query)["status"] == "VERIFIED"
    assert not (root / ("zh-" + job + ".stop")).exists()
    assert (root / "report.pdf").read_bytes().startswith(b"%PDF-")
    assert rpc("inspect_bundle", fields)["pdf"] == "MATCH"
    (root / "report.pdf").write_bytes(b"external edit")
    assert rpc("bundle_status", query)["status"] == "VERIFIED"
    assert json.loads(subprocess.run([exe, "inspect-bundle", src, root, fields["sha256"], "pdf"],
                                    capture_output=True).stdout)["pdf"] == "CONFLICT"
    lost = "1" * 32
    (root / ("zh-" + lost + ".run")).touch()
    assert rpc("bundle_status", dict(directory=str(root), job=lost))["status"] == "RECONCILE"
    print("PASS disconnected report worker, historical receipt and independent inspection", sorted(set(seen)))

with tempfile.TemporaryDirectory(prefix="Synthetic receipts ") as temp:
    root = Path(temp).resolve()
    job = "b" * 32
    fields = dict(directory=str(root), job=job)
    base = root / ("zh-" + job)
    fake = "SYNTHETIC_CREDENTIAL_NEVER_RETURN"
    for field in ("status", "phase", "effect", "error", "desktop", "html", "pdf", "docx",
                  "xlsx", "planHash", "parentJob", "ms", "checkedStep", "steps"):
        row = dict(status="VERIFIED")
        row[field] = fake
        base.with_suffix(".json").write_text(json.dumps(row))
        assert rpc("bundle_status", fields) == dict(status="RECONCILE", job=job)
    base.with_suffix(".json").write_text(json.dumps(dict(status="VERIFIED", notes=fake)))
    assert rpc("bundle_status", fields) == dict(status="VERIFIED", job=job)
    base.with_suffix(".json").unlink()
    base.with_suffix(".progress").write_text(json.dumps(dict(steps=2, completed=0, planHash=fake)))
    assert rpc("bundle_status", fields) == dict(status="RECONCILE", job=job)
    print("PASS typed receipt and progress projections")
