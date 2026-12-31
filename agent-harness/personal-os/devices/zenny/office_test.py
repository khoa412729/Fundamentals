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
        values = []
        if "xl/sharedStrings.xml" in z.namelist():
            strings = ET.fromstring(z.read("xl/sharedStrings.xml"))
            values = ["".join(t.text or "" for t in x.findall(".//{*}t"))
                      for x in strings.findall("{*}si")]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        assert sheet.find(".//{*}f") is None
        stored = {}
        for cell in sheet.findall(".//{*}c"):
            # Formatting alone is OK. Even a shared string resolving to ""
            # stores a value and must not appear at a blank address.
            assert cell.find("{*}is") is None
            value = cell.find("{*}v")
            if value is not None:
                assert cell.get("t") == "s" and value.text is not None
                stored[cell.attrib["r"]] = values[int(value.text)]
        return stored


def clear_cell(source, target):
    fields = dict(source=str(source), target=str(target), row="2", column="2",
                  expected="Tiếng Việt", desired="")
    messages = [
        dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
             capabilities={}, clientInfo=dict(name="blank", version="1"))),
        dict(method="notifications/initialized"),
        dict(id=2, method="tools/call", params=dict(name="zenny_excel_replace", arguments=fields))]
    wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
    data = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=110)
    result = json.loads(data.splitlines()[-1])["result"]
    assert not result["isError"] and json.loads(result["content"][0]["text"])["status"] == "VERIFIED"


def endpoints():
    return u.GetForegroundWindow(), u.GetClipboardSequenceNumber()


with tempfile.TemporaryDirectory(prefix="Zenny Office ") as temp:
    root = Path(temp).resolve()
    source = root / "Bảng dữ liệu.tsv"
    table = "Mã\tTên\tGhi chú\n0012\tTiếng Việt\t=1+2\n0007\tĐà Nẵng\t+42"
    table += "\n0008\t\t\tX\t\t\n0009\t \t\t"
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
                for j, value in enumerate(line.split("\t")) if value}
    assert read_sheet(xlsx) == expected
    cleared = root / "cleared.xlsx"
    clear_cell(xlsx, cleared)
    assert read_sheet(cleared) == {k: v for k, v in expected.items() if k != "B2"}
    assert read_sheet(xlsx) == expected
    blank = root / "blank.tsv"
    blank.write_bytes(b"")
    single = root / "single.xlsx"
    assert call("excel", blank, single)["status"] == "VERIFIED"
    check = call("inspect-excel", blank, single)
    assert check["status"] == "VERIFIED" and check["rows"] == check["columns"] == 1
    assert read_sheet(single) == {}
    print("PASS blank fields, literal whitespace, scalar blank and cleared copy")
    call("excel", source, xlsx, code=1)
    source.write_bytes(b"changed")
    call("inspect-excel", source, xlsx, code=1)
    assert read_sheet(xlsx) == expected
    after = endpoints()
    print("PASS independent OOXML values, no formula, resume and conflict. Focus/clipboard endpoints",
          before[0] == after[0], before[1] == after[1])
