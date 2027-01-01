"""Edge on Windows CI, add --word on an Office device. Only disposable files."""
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from xml.etree import ElementTree
import zipfile

exe = Path(sys.argv[1]).resolve()
word = "--word" in sys.argv
user = ctypes.windll.user32
user.GetForegroundWindow.restype = ctypes.c_void_p


def endpoints():
    return user.GetForegroundWindow(), user.GetClipboardSequenceNumber()


def run(*args, code=0):
    p = subprocess.run([exe, *args], capture_output=True, timeout=90)
    result = json.loads(p.stdout)
    assert p.returncode == code, result
    return result


def bound_report(args, expected):
    # Exercise the actual process. The client cannot change the binding or
    # dispatch other tools directly, even before tools/list.
    def call(name, **fields):
        return ("tools/call", dict(name="zenny_" + name, arguments=fields))

    requests = [
        ("initialize", dict(protocolVersion="2025-06-18")),
        call("status"), call("batch", steps=[]), call("bundle", **dict(zip(
            ("source", "directory", "sha256", "format"), map(str, args)))),
        call("inspect_bundle", directory="elsewhere"),
        ("tools/list", {}), call("inspect_bundle"),
    ]
    data = b"".join((json.dumps(dict(id=i, jsonrpc="2.0", method=m, params=p)) + "\n").encode()
                    for i, (m, p) in enumerate(requests))
    result = subprocess.run([exe, "mcp-report", *args], input=data, capture_output=True,
                            timeout=30, check=True)
    rows = list(map(json.loads, result.stdout.splitlines()))
    assert [row["id"] for row in rows] == list(range(len(requests)))
    assert all(row["error"]["code"] == -32602 for row in rows[1:5])
    tool, = rows[5]["result"]["tools"]
    assert tool["name"] == "zenny_inspect_bundle" and tool["annotations"]["readOnlyHint"]
    assert not tool["inputSchema"]["properties"]
    receipt = rows[6]["result"]
    assert receipt["isError"] == (expected["status"] != "VERIFIED")
    assert json.loads(receipt["content"][0]["text"]) == expected


# No Office or browser should start. A stop marker lets valid preflight
# reach HTML, but cannot hide an invalid source or permit partial exports.
with tempfile.TemporaryDirectory(prefix="Zenny preflight ") as temp:
    root = Path(temp).resolve()
    for suffix, mode, data, error in [
        (".txt", "both", "bad\fpage", "InvalidDocumentText"),
        (".tsv", "office", "bad\x01row", "InvalidDocumentText"),
        (".csv", "both", "sha,status", "OfficeRequiresTxtOrTsv"),
        (".CSV", "office", "sha,status", "OfficeRequiresTxtOrTsv"),
        (".txt", "office", "a" * 32766 + "😀", "ExcelCellLimit"),
        (".txt", "office", "\ufeff\ufeff" + "x" * 32767, "ExcelCellLimit"),
        (".tsv", "office", "ok\r\n" + "\t" * 16384, "ExcelColumnLimit"),
        (".txt", "office", "\n" * 1048576 + "x", "ExcelRowLimit"),
    ]:
        src = root / ("history" + suffix)
        src.write_bytes(data.encode())
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        job = root / "job"
        job.mkdir(exist_ok=True)
        (job / "stop").touch()
        row = run("bundle", src, job, digest, mode, code=1)
        assert row == {"status": "INVALID_INPUT", "phase": "preflight", "error": error}, row
        assert list(job.iterdir()) == [job / "stop"]
    assert run("bundle", src, job, "0" * 64, "office", code=1)["status"] == "STALE"

    src = root / "boundary.TXT"
    src.write_bytes(("\ufeff" + "a" * 32767 + "\r\n" + "\t" * 16383 + "\r").encode())
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    assert run("bundle", src, job, digest, "office", code=1)["status"] == "STOPPED"
    alias = root / "history.TsV"
    alias.write_bytes(src.read_bytes())
    legacy = [alias, job, digest, "office"]
    assert run("bundle", *legacy, code=1)["status"] == "STOPPED"
    missing = run("inspect-bundle", *legacy, code=1)
    assert missing["xlsx"] == "MISSING"
    bound_report(legacy, missing)
    assert not (job / "report.pdf").exists()
    both = root / "both"
    both.mkdir()
    (both / "stop").touch()
    assert run("bundle", alias, both, digest, "both", code=1)["status"] == "STOPPED"
    csv = root / "alias.csv"
    csv.write_bytes(src.read_bytes())
    assert run("inspect-bundle", csv, job, digest, "office", code=1)["xlsx"] == "MISSING"
    assert run("bundle", csv, job, digest, "office", code=1)["error"] == "OfficeRequiresTxtOrTsv"
    pdf_job = root / "pdf"
    pdf_job.mkdir()
    (pdf_job / "stop").touch()
    assert run("bundle", csv, pdf_job, digest, "pdf", code=1)["status"] == "STOPPED"
    # Synthetic historic receipts test hash reuse only, never open the files.
    (job / "stop").unlink()
    for ext in ("pdf", "docx", "xlsx"):
        (job / ("report." + ext)).write_bytes(b"historic")
        (job / ("report." + ext + ".sha256")).write_text(hashlib.sha256(b"historic").hexdigest())
    assert run("bundle", *legacy)["status"] == "VERIFIED"
    assert run("inspect-bundle", csv, job, digest, "office")["status"] == "VERIFIED"
    bound_report(legacy, run("inspect-bundle", *legacy))
    print("PASS Office TSV input preflight, limits, stale pin and legacy recovery")


with tempfile.TemporaryDirectory(prefix="Zenny docs ") as temp:
    root = Path(temp).resolve()
    src = root / "Tiếng Việt.txt"
    content = "Báo cáo Zenny\nĐã kiểm tra <script> & dữ liệu."
    src.write_text(content, encoding="utf-8")
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    args = [src, root, digest, "both" if word else "pdf"]
    pdf = root / "report.pdf"
    doc = root / "report.docx"
    stop = root / "stop"
    before = endpoints()
    stop.touch()
    assert run("bundle", *args, code=1)["status"] == "STOPPED"
    assert not pdf.exists()
    stop.unlink()
    if word:
        # Request cancellation while Edge is working, before Word is started.
        (root / "report.html").unlink()
        with subprocess.Popen([exe, "bundle", *args], stdout=subprocess.PIPE) as p:
            deadline = time.monotonic() + 30
            while not (root / "report.html").exists() and p.poll() is None:
                assert time.monotonic() < deadline
                time.sleep(.002)
            time.sleep(.1)
            stop.touch()
            result = json.loads(p.communicate(timeout=60)[0])
            assert result["status"] == "STOPPED" and pdf.exists() and not doc.exists(), result
        stop.unlink()
        prior = pdf.stat().st_mtime_ns
        assert run("inspect-bundle", *args, code=1)["docx"] == "MISSING"
    result = run("bundle", *args)
    print("published", result, flush=True)
    assert pdf.read_bytes().startswith(b"%PDF-")
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == (root / "report.pdf.sha256").read_text()
    if word:
        assert prior == pdf.stat().st_mtime_ns and result["pdf"] == "MATCH"
        assert run("inspect-word", src, doc)["status"] == "VERIFIED"
        with zipfile.ZipFile(doc) as archive:
            xml = ElementTree.fromstring(archive.read("word/document.xml"))
            paragraphs = ["".join(t.text or "" for t in p.findall("./{*}r/{*}t")) for p in xml.findall(".//{*}p")]
            assert "\n".join(paragraphs) == content
    assert run("inspect-bundle", *args)["status"] == "VERIFIED"
    # A different client can inspect and resume without replaying either app.
    messages = [dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
                    capabilities={}, clientInfo=dict(name="handoff", version="1"))),
                dict(method="notifications/initialized")]
    for name in ("zenny_inspect_bundle", "zenny_bundle"):
        messages.append(dict(id=len(messages), method="tools/call", params=dict(name=name,
            arguments=dict(source=str(src), directory=str(root), sha256=digest, format=args[-1]))))
    wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
    replies = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=30).splitlines()
    assert len(replies) == 3
    for line in replies[1:]:
        reply = json.loads(line)["result"]
        result = json.loads(reply["content"][0]["text"])
        assert not reply["isError"] and result["pdf"] == "MATCH"
        if word:
            assert result["docx"] == "MATCH"
    pending = root / "pending-report.pdf"
    pdf.rename(pending)
    assert run("inspect-bundle", *args, code=1)["pdf"] == "STAGED"
    assert run("bundle", *args)["pdf"] == "PUBLISHED"
    assert run("bundle", *args)["pdf"] == "MATCH"
    # Lost reply before the digest checkpoint. Never adopt a pending
    # artifact by extension or open it as a potentially active document.
    for output in ([pdf, doc] if word else [pdf]):
        ext = output.suffix[1:]
        receipt = root / (output.name + ".sha256")
        receipt.unlink()
        original = output.read_bytes()
        assert run("bundle", *args, code=1)[ext] == "RECONCILE"
        assert output.read_bytes() == original and not receipt.exists()
        stage = root / ("pending-" + output.name)
        output.rename(stage)
        stage.write_bytes(b"partial export")
        assert run("inspect-bundle", *args, code=1)[ext] == "UNRECEIPTED"
        assert stage.read_bytes() == b"partial export" and not receipt.exists()
        recovered = run("bundle", *args)
        assert recovered[ext] == "PUBLISHED"
        assert (root / recovered[output.name + ".preserved"]).read_bytes() == b"partial export"
        assert not stage.exists() and hashlib.sha256(output.read_bytes()).hexdigest() == receipt.read_text()
        assert run("inspect-bundle", *args)["status"] == "VERIFIED"
    src.write_bytes(b"changed")
    assert run("bundle", *args, code=1)["status"] == "STALE"
    src.write_text(content, encoding="utf-8")
    pdf.write_bytes(b"conflict")
    assert run("bundle", *args, code=1)["pdf"] == "CONFLICT"
    assert pdf.read_bytes() == b"conflict"
    after = endpoints()
    print("PASS bundle recovery", args[-1], "focus/clipboard endpoints", before[0] == after[0], before[1] == after[1])
