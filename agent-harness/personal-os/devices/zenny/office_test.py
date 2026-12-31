"""Real Excel, Word and Edge acceptance on an Office machine."""
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
import zipfile

exe = Path(sys.argv[1]).resolve()
u = ctypes.windll.user32
u.GetForegroundWindow.restype = ctypes.c_void_p


def call(*args, code=0):
    p = subprocess.run([exe, *args], capture_output=True, timeout=240)
    row = json.loads(p.stdout)
    print(args[0], row, flush=True)
    assert p.returncode == code, row
    return row


def read_sheet(path):
    with zipfile.ZipFile(path) as z:
        strings = ET.fromstring(z.read("xl/sharedStrings.xml"))
        values = ["".join(t.text or "" for t in x.findall(".//{*}t"))
                  for x in strings.findall("{*}si")]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        assert sheet.find(".//{*}f") is None
        return {cell.attrib["r"]: values[int(cell.find("{*}v").text)]
                for cell in sheet.findall(".//{*}c") if cell.get("t") == "s"}


def endpoints():
    return u.GetForegroundWindow(), u.GetClipboardSequenceNumber()


with tempfile.TemporaryDirectory(prefix="Zenny Office ") as temp:
    root = Path(temp).resolve()
    source = root / "Bảng dữ liệu.tsv"
    table = "Mã\tTên\tGhi chú\n0012\tTiếng Việt\t=1+2\n0007\tĐà Nẵng\t+42"
    source.write_bytes(table.encode())
    args = [source, root, hashlib.sha256(source.read_bytes()).hexdigest(), "office"]
    xlsx = root / "report.xlsx"
    # Force an unreceipted final output at step three. Keep the PDF and
    # DOCX byte-for-byte unchanged through the subsequent resume.
    xlsx.write_bytes(b"existing")
    before = endpoints()
    partial = call("bundle", *args, code=1)
    assert partial["xlsx"] == "RECONCILE" and xlsx.read_bytes() == b"existing"
    assert partial["docx"] == partial["pdf"] == "PUBLISHED"
    xlsx.unlink()
    stable = [root / ("report." + ext) for ext in ("pdf", "docx")]
    stamps = [p.stat().st_mtime_ns for p in stable]
    assert call("inspect-bundle", *args, code=1)["xlsx"] == "MISSING"
    resumed = call("bundle", *args)
    assert resumed["xlsx"] == "PUBLISHED" and resumed["docx"] == resumed["pdf"] == "MATCH"
    assert stamps == [p.stat().st_mtime_ns for p in stable]
    assert call("inspect-bundle", *args)["xlsx"] == "MATCH"
    assert call("inspect-word", source, stable[1])["status"] == "VERIFIED"
    assert call("inspect-excel", source, xlsx)["status"] == "VERIFIED"
    csv = root / "wrong.csv"
    csv.write_bytes(source.read_bytes())
    for app, artifact in (("word", stable[1]), ("excel", xlsx)):
        call("inspect-" + app, csv, artifact, code=1)
        target = root / ("rejected" + artifact.suffix)
        call(app, csv, target, code=1)
        assert not target.exists()
    expected = {chr(65+j) + str(i+1): value for i, line in enumerate(table.splitlines())
                for j, value in enumerate(line.split("\t"))}
    assert read_sheet(xlsx) == expected
    call("excel", source, xlsx, code=1)
    source.write_bytes(b"changed")
    call("inspect-excel", source, xlsx, code=1)
    assert read_sheet(xlsx) == expected
    after = endpoints()
    print("PASS independent OOXML values, no formula, resume and conflict. Focus/clipboard endpoints",
          before[0] == after[0], before[1] == after[1])
