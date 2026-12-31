"""Real Office edits on disposable files. No global input or clipboard reads."""
from concurrent.futures import ThreadPoolExecutor
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from xml.etree import ElementTree as ET
import zipfile

exe = Path(sys.argv[1]).resolve()
user = ctypes.windll.user32
user.GetForegroundWindow.restype = ctypes.c_void_p


def edit(app, source, target, expected, desired, fail=False):
    fields = dict(source=str(source), target=str(target), expected=expected, desired=desired)
    if app == "excel":
        fields.update(row="2", column="2")
    messages = [
        dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
            capabilities={}, clientInfo=dict(name="edit", version="1"))),
        dict(method="notifications/initialized"),
        dict(id=2, method="tools/call", params=dict(name="zenny_" + app + "_replace", arguments=fields))]
    wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
    data = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=110)
    reply = json.loads(data.splitlines()[-1])["result"]
    row = json.loads(reply["content"][0]["text"])
    print(app, row, flush=True)
    assert reply["isError"] == fail
    if not fail:
        assert row["status"] == "VERIFIED"
    assert desired.encode() not in data


def paired(*calls):
    start = time.monotonic()
    prior = user.GetForegroundWindow()
    clip = user.GetClipboardSequenceNumber()
    samples = transitions = office = 0
    with ThreadPoolExecutor(2) as pool:
        work = [pool.submit(edit, *args) for args in calls]
        while not all(job.done() for job in work):
            current = user.GetForegroundWindow()
            transitions += int(current != prior)
            prior = current
            window_class = ctypes.create_unicode_buffer(64)
            user.GetClassNameW(ctypes.c_void_p(current), window_class, 64)
            office += int(window_class.value in ("OpusApp", "XLMAIN"))
            samples += 1
            time.sleep(.01)
        print("pair ms, samples, foreground transitions, Office foreground samples, clipboard sequence equal",
              round(1000*(time.monotonic()-start)), samples, transitions, office,
              clip == user.GetClipboardSequenceNumber(), flush=True)
        for job in work:
            job.result()


with tempfile.TemporaryDirectory(prefix="Office edit ") as d:
    root = Path(d).resolve()
    src = root / "source.txt"
    src.write_bytes("Mã\tTên\n0012\tHà Nội\n0034\tHuế".encode())
    doc, book = root / "source.docx", root / "source.xlsx"
    doc2, book2 = root / "output.docx", root / "output.xlsx"
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(subprocess.check_output, [exe, app, src, path], timeout=110)
                for app, path in (("word", doc), ("excel", book))]
        for job in jobs:
            assert json.loads(job.result())["status"] == "VERIFIED"

    def hashes():
        return [hashlib.sha256(p.read_bytes()).digest() for p in (doc, book)]

    before = hashes()
    paired(("word", doc, doc2, "Hà Nội", "Đà Nẵng"),
           ("excel", book, book2, "Hà Nội", "=1+2"))
    assert before == hashes()
    with zipfile.ZipFile(doc2) as z:
        xml = ET.fromstring(z.read("word/document.xml"))
        text = ["".join(t.text or "" for t in x.findall(".//{*}t")) for x in xml.findall(".//{*}p")]
        assert text == ["MãTên", "0012Đà Nẵng", "0034Huế"]
    with zipfile.ZipFile(book2) as z:
        strings = ET.fromstring(z.read("xl/sharedStrings.xml"))
        values = ["".join(t.text or "" for t in x.findall(".//{*}t")) for x in strings.findall("{*}si")]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        assert sheet.find(".//{*}f") is None
        assert [values[int(x.find("{*}v").text)] for x in sheet.findall(".//{*}c")] == [
            "Mã", "Tên", "0012", "=1+2", "0034", "Huế"]
    print("independent OOXML PASS", flush=True)
    paired(("word", doc, root/"bad.docx", "00", "never-replace", True),
           ("excel", book, root/"bad.xlsx", "stale", "never-replace", True))
    assert not list(root.glob("bad.*"))
    assert before == hashes()
    print("PASS stale and ambiguous edits preserved originals")
