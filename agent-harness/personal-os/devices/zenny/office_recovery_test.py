"""Device only. Requires initialized Word, Excel and Edge. Synthetic data."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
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
    source = root / "data.tsv"
    token = "Nghiệm thu tiếng Việt"
    source.write_bytes((token + "\t123\nHai\t456").encode())
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    pdf, doc, book = [root / ("report." + ext) for ext in ("pdf", "docx", "xlsx")]
    book.write_bytes(b"foreign output")
    first = run("bundle")
    assert first["status"] == first["xlsx"] == "RECONCILE"
    assert first["pdf"] == first["docx"] == "PUBLISHED"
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
