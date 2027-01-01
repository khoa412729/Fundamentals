"""Exercise native XLSX export via the built EXE. No Office or Python packages."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
import zipfile

MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml."


def inspect(path, cells):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None

        def xml(name):
            return ET.fromstring(archive.read(name))

        def relationships(name, parent):
            result = {}
            for rel in xml(name):
                assert rel.get("TargetMode", "Internal") == "Internal"
                target = posixpath.normpath(posixpath.join(parent, rel.attrib["Target"])).lstrip("/")
                result[rel.attrib["Type"]] = (rel.attrib["Id"], target)
            return result

        top = relationships("_rels/.rels", "")
        assert top[REL + "/officeDocument"][1] == "xl/workbook.xml"
        links = relationships("xl/_rels/workbook.xml.rels", "xl")
        workbook = xml("xl/workbook.xml")
        sheet, = workbook.findall(MAIN + "sheets/" + MAIN + "sheet")
        assert sheet.attrib["name"] == "Sheet1"
        assert links[REL + "/worksheet"] == (sheet.attrib["{" + REL + "}id"], "xl/worksheets/sheet1.xml")
        assert links[REL + "/sharedStrings"][1] == "xl/sharedStrings.xml"
        types = xml("[Content_Types].xml")
        override = {x.get("PartName"): x.get("ContentType") for x in types}
        default = {x.get("Extension"): x.get("ContentType") for x in types}
        for name, kind in (("workbook", "sheet.main"), ("sharedStrings", "sharedStrings"),
                           ("worksheets/sheet1", "worksheet")):
            assert override.get("/xl/" + name + ".xml", default.get("xml")) == MIME + kind + "+xml"

        sst = xml("xl/sharedStrings.xml")
        assert int(sst.attrib["count"]) == len(cells)
        assert int(sst.attrib["uniqueCount"]) == len(set(cells.values()))
        values = []
        for item in sst.findall(MAIN + "si"):
            text = item.find(MAIN + "t")
            assert text.get("{http://www.w3.org/XML/1998/namespace}space") == "preserve"
            values.append(re.sub(r"_x([0-9a-fA-F]{4})_", lambda m: chr(int(m.group(1), 16)), text.text))
        assert len(values) == len(set(values)) and set(values) == set(cells.values())
        table = xml("xl/worksheets/sheet1.xml")
        assert table.find(".//" + MAIN + "f") is None
        actual = {}
        for cell in table.iter(MAIN + "c"):
            address = cell.attrib["r"]
            assert address not in actual and cell.attrib["t"] == "s"
            value, = cell
            assert value.tag == MAIN + "v" and 0 <= int(value.text) < len(values)
            actual[address] = values[int(value.text)]
        assert actual == cells


def exercise(exe, root):
    def run(source, target):
        return subprocess.run([exe, "excel", source, target], capture_output=True, timeout=110)

    def export(name, data, rows, columns, cells):
        source = root / name
        target = source.with_suffix(".xlsx")
        source.write_bytes(data.encode("utf-8"))
        result = run(source, target)
        assert result.returncode == 0 and b"private-marker" not in result.stdout + result.stderr, result.returncode
        row = json.loads(result.stdout)
        assert row["status"] == "VERIFIED" and row["engine"] == "OpenXML" and row["inspect"] is False
        assert (row["rows"], row["columns"]) == (rows, columns)
        before = (target.stat().st_mtime_ns, target.read_bytes())
        assert row["sha256"] == hashlib.sha256(before[1]).hexdigest()
        inspect(target, cells)
        assert run(source, target).returncode != 0
        assert (target.stat().st_mtime_ns, target.read_bytes()) == before

    literal = "_x0041_ _x005F_ _x000D_ _x1234_x5678_"
    control = "private-marker\x01\x0b\x1f"
    table = "\ufeffTiếng Việt\t0012\t=1+2\t+42\t-8\t@SUM(A1)\r\n\t  \t\t<&> 🌱\r\n\r\n"
    table += literal + "\t" + control + "\tTiếng Việt\t leading and trailing \t\n"
    export("Dữ liệu.TSV", table, 4, 6, {
        "A1": "Tiếng Việt", "B1": "0012", "C1": "=1+2", "D1": "+42", "E1": "-8", "F1": "@SUM(A1)",
        "B2": "  ", "D2": "<&> 🌱", "A4": literal, "B4": control, "C4": "Tiếng Việt",
        "D4": " leading and trailing ",
    })
    export("empty.txt", "", 1, 1, {})
    limit = "a" * 32765 + "🌱"
    export("limits.tsv", "\t" * 16383 + limit, 1, 16384, {"XFD1": limit})
    for suffix, data in (("txt", b"\xff"), ("csv", b"ok"), ("tsv", b"x\0"), ("tsv", b"\t" * 16384),
                         ("txt", (limit + "x").encode()), ("txt", b"\n" * 1048576 + b"x")):
        source, target = root / ("invalid." + suffix), root / "invalid.xlsx"
        source.write_bytes(data)
        assert run(source, target).returncode != 0 and not target.exists()

    # Race two distinct payloads. Exactly one writer can publish this name.
    sources = [root / "left.txt", root / "right.txt"]
    target = root / "race.xlsx"
    for source in sources:
        source.write_bytes(source.stem.encode())
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda s: run(s, target), sources))
    winner, = [src for src, result in zip(sources, results) if result.returncode == 0]
    inspect(target, {"A1": winner.stem})
    assert not list(root.glob(".zh-*.xlsx"))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Zenny spreadsheet ") as folder:
        exercise(Path(sys.argv[1]).resolve(strict=True), Path(folder).resolve())
    print("PASS native XLSX relationships, text, whitespace, escapes, blanks, limits and no overwrite")
