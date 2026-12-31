"""Device only. Requires initialized Word, Excel and Edge. Synthetic data."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile
from xml.etree import ElementTree

exe = Path(sys.argv[1]).resolve()


def run(op):
    p = subprocess.run([exe, op, source, root, digest, "office"], capture_output=True, timeout=240)
    row = json.loads(p.stdout)
    print(op, row, flush=True)
    return row


def identity(path):
    return path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).digest()


with tempfile.TemporaryDirectory(prefix="Zenny office handoff ") as folder:
    root = Path(folder).resolve()
    source = root / "data.txt"
    token = "Nghiệm thu tiếng Việt"
    source.write_bytes((token + "\t123\nHai\t456").encode())
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    pdf, doc, book = [root / ("report." + ext) for ext in ("pdf", "docx", "xlsx")]
    book.write_bytes(b"foreign output")
    if "--kill-parent" in sys.argv:
        # Only terminate our disposable CLI, after Word has saved a private
        # stage but before the outer bundle has acknowledged it. An Office
        # process may be shared, so never signal one or infer ownership by name.
        pending = root / "pending-report.docx"
        receipt = root / "report.docx.sha256"
        with subprocess.Popen([exe, "bundle", source, root, digest, "office"],
                              stdout=subprocess.DEVNULL) as launcher:
            deadline = time.monotonic() + 150
            while not pending.exists() and launcher.poll() is None:
                if time.monotonic() > deadline:
                    raise TimeoutError("Word did not stage output")
                time.sleep(.002)
            assert pending.exists() and launcher.poll() is None, "Missed interruption window"
            launcher.kill()
            launcher.wait(timeout=10)
        assert not receipt.exists(), "Interrupted after receipt publication"
        pinned_pdf = identity(pdf)
        deadline = time.monotonic() + 110
        while True:
            try:
                with (root / "intent.txt").open("rb"):
                    break
            except PermissionError:
                if time.monotonic() > deadline:
                    raise TimeoutError("Office worker still owns intent")
                time.sleep(.05)
        assert run("inspect-bundle")["docx"] == "UNRECEIPTED"
        interrupted = identity(pending)
        assert not doc.exists() and not receipt.exists()
    first = run("bundle")
    assert first["status"] == first["xlsx"] == "RECONCILE"
    assert first["docx"] == "PUBLISHED"
    if "--kill-parent" in sys.argv:
        assert first["pdf"] == "MATCH" and identity(pdf) == pinned_pdf
        assert identity(root / first["report.docx.preserved"]) == interrupted
        print("PASS killed bundle CLI, preserved pending Word export and reused verified PDF")
    else:
        assert first["pdf"] == "PUBLISHED"
    assert pdf.read_bytes().startswith(b"%PDF-") and book.read_bytes() == b"foreign output"
    before = identity(pdf), identity(doc)
    book.rename(root / "preserved.bin")
    assert run("inspect-bundle")["xlsx"] == "MISSING"
    resumed = run("bundle")
    assert resumed["pdf"] == resumed["docx"] == "MATCH" and resumed["xlsx"] == "PUBLISHED"
    assert run("inspect-bundle")["status"] == "VERIFIED"
    assert before == (identity(pdf), identity(doc))
    for path, member in [(doc, "word/document.xml"), (book, "xl/sharedStrings.xml")]:
        with zipfile.ZipFile(path) as archive:
            assert token in "".join(ElementTree.fromstring(archive.read(member)).itertext())
    print("PASS independent Office readback and preserved PDF/DOCX")
