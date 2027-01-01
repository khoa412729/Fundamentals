"""Hand off one synthetic PDF across fresh Windows stdio clients.

Run python -B handoff_test.py EXE with the trusted build. Requires Node and
Edge. No model, registered client, external destination or Office application.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wire(client, name, fields, calls=1):
    messages = [
        dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
             capabilities={}, clientInfo=dict(name=client, version="1"))),
        dict(method="notifications/initialized"),
        dict(id=2, method="tools/list", params={}),
    ]
    for index in range(calls):
        messages.append(dict(id=index + 3, method="tools/call",
                             params=dict(name="zenny_" + name, arguments=fields)))
    return b"".join((json.dumps(dict(jsonrpc="2.0", **m)) + "\n").encode() for m in messages)


def client(command, role, name, fields, *expected_errors):
    """Each call opens a new connection. Only a replay shares the same process."""
    request = wire(role, name, fields, len(expected_errors))
    reply = subprocess.check_output(command, input=request, timeout=30)
    rows = [json.loads(line) for line in reply.splitlines()]
    assert [row["id"] for row in rows] == list(range(1, len(expected_errors) + 3))
    assert rows[0]["result"]["protocolVersion"] == "2025-06-18"
    if command[1] != "mcp":
        tool, = rows[1]["result"]["tools"]
        assert tool["name"] == "zenny_" + name and not tool["inputSchema"]["properties"]
    results = []
    for row, failed in zip(rows[2:], expected_errors):
        result = row["result"]
        assert result["isError"] == failed, role
        results.append(json.loads(result["content"][0]["text"]))
    return results


def lose_copy_reply(command, target):
    # Leave the pipe open. Terminate only our launcher after publication
    # without consuming any response, including a possibly buffered success.
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        try:
            child.stdin.write(wire("sender", "run_task", {}))
            child.stdin.flush()
            deadline = time.monotonic() + 20
            while not target.exists():
                if child.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError("Copy target never appeared")
                time.sleep(.01)
        finally:
            child.kill()
            child.wait(timeout=10)


def run(exe, root):
    source = root / "lesson.txt"
    output = root / "export"
    output.mkdir()
    body = "Bài tập\nTính tổng 18 + 24.".encode()
    source.write_bytes(body)
    fields = dict(source=str(source), directory=str(output), sha256=digest(body), format="pdf")
    started, = client([exe, "mcp"], "exporter", "bundle_start", fields, False)
    assert started["status"] == "STARTED"
    query = dict(directory=str(output), job=started["job"])

    def status():
        row, = client([exe, "mcp"], "observer", "bundle_status", query, False)
        assert row["job"] == query["job"]
        return row

    deadline = time.monotonic() + 60
    history = status()
    while history["status"] in ("UNKNOWN", "RUNNING"):
        if time.monotonic() >= deadline:
            raise TimeoutError("PDF worker did not finish")
        time.sleep(.1)
        history = status()
    assert history["status"] == "VERIFIED" and history["pdf"] == "PUBLISHED", history

    report = [exe, "mcp-report", source, output, fields["sha256"], "pdf"]
    checked, = client(report, "reviewer", "inspect_bundle", {}, False)
    assert checked["status"] == "VERIFIED" and checked["html"] == checked["pdf"] == "MATCH"
    pdf = output / "report.pdf"
    data = pdf.read_bytes()
    pin = digest(data)
    receipt = output / "report.pdf.sha256"
    job = output / ("zh-" + query["job"] + ".json")
    job_pin = digest(job.read_bytes())
    assert data.startswith(b"%PDF-") and receipt.read_text() == pin

    # Carry the observed digest independently of the mutable export directory.
    target = root / "local handout.pdf"
    entry = dict(source=str(pdf), target=str(target), sha256=pin)
    manifest = root / "copy.json"
    plan = json.dumps(dict(operation="copy", **entry)).encode()
    manifest.write_bytes(plan)
    command = [exe, "mcp-task", manifest, digest(plan)]
    lose_copy_reply(command, target)
    stamp = target.stat().st_mtime_ns
    inspection = root / "inspect.json"
    inspection.write_bytes(json.dumps([entry]).encode())
    observed = subprocess.check_output([exe, "inspect-plan", inspection, "1"], timeout=15)
    assert json.loads(observed) == dict(verified=1, results=[dict(status="MATCH")])
    assert digest(target.read_bytes()) == pin

    # Explicit retry of this disposable local copy only, after reconciliation.
    # Consumption is per process. A fresh server can accept the same plan.
    retry, replay = client(command, "receiver", "run_task", {}, False, True)
    assert retry["status"] == "VERIFIED" and replay["status"] == "RECONCILE"
    assert target.stat().st_mtime_ns == stamp and target.read_bytes() == data

    # A historical success must not authorize copying later edits.
    pdf.write_bytes(b"changed after handoff")
    assert status() == history and digest(job.read_bytes()) == job_pin
    conflict, = client(report, "reviewer", "inspect_bundle", {}, True)
    assert conflict["status"] == "RECONCILE" and conflict["pdf"] == "CONFLICT"
    stale, = client(command, "receiver", "run_task", {}, True)
    assert stale["status"] == "UNVERIFIED"
    assert source.read_bytes() == body and receipt.read_text() == pin
    assert target.stat().st_mtime_ns == stamp and target.read_bytes() == data
    print("PASS fresh stdio handoff, lost copy reply, pinned readback, replay and changed export")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Zenny handoff ") as temp:
        run(Path(sys.argv[1]).resolve(strict=True), Path(temp).resolve())
