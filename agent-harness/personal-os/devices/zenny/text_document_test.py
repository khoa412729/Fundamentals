"""Test native DOCX creation via the EXE. Add --word to reopen using Word COM."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET
import zipfile

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"


def inspect(path, expected):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert sorted(archive.namelist()) == ["[Content_Types].xml", "_rels/.rels", "word/document.xml"]
        rel, = ET.fromstring(archive.read("_rels/.rels"))
        assert rel.get("TargetMode", "Internal") == "Internal" and rel.get("Type") == OFFICE
        main = rel.attrib["Target"].lstrip("/")
        assert main == "word/document.xml"
        types = ET.fromstring(archive.read("[Content_Types].xml"))
        overrides = {t.get("PartName"): t.get("ContentType") for t in types}
        defaults = {t.get("Extension"): t.get("ContentType") for t in types}
        assert overrides.get("/" + main, defaults.get("xml")) == MIME
        doc = ET.fromstring(archive.read(main))
        assert doc.tag == WORD + "document"
        body, = doc
        assert body.tag == WORD + "body"
        paragraphs = []
        for paragraph in body:
            assert paragraph.tag == WORD + "p"
            text = []
            for run in paragraph:
                assert run.tag == WORD + "r"
                for part in run:
                    assert not len(part)
                    if part.tag == WORD + "tab":
                        text.append("\t")
                    else:
                        assert part.tag == WORD + "t" and "\t" not in part.text
                        assert part.get("{http://www.w3.org/XML/1998/namespace}space") == "preserve"
                        text.append(part.text)
            paragraphs.append("".join(text))
        assert paragraphs == expected.split("\r")


def exercise(exe, root, word):
    def run(source, target, operation="word"):
        result = subprocess.run([exe, operation, source, target], capture_output=True, timeout=110)
        assert b"private-marker" not in result.stdout + result.stderr
        return result

    def export(name, text, expected):
        source = root / name
        target = source.with_suffix(".docx")
        source.write_bytes(text.encode("utf-8"))
        result = run(source, target)
        assert result.returncode == 0, result.returncode
        row = json.loads(result.stdout)
        assert row["status"] == "VERIFIED" and row["engine"] == "OpenXML" and row["inspect"] is False
        assert row["characters"] == len(expected.encode("utf-16-le")) // 2
        before = (target.stat().st_mtime_ns, target.read_bytes())
        assert row["sha256"] == hashlib.sha256(before[1]).hexdigest()
        inspect(target, expected)
        if word:
            check = run(source, target, "inspect-word")
            assert check.returncode == 0
            proof = json.loads(check.stdout)
            assert proof["status"] == "VERIFIED" and proof["inspect"] is True
            assert proof["characters"] == row["characters"]
        assert run(source, target).returncode != 0
        assert (target.stat().st_mtime_ns, target.read_bytes()) == before
        assert source.read_bytes() == text.encode("utf-8")

    data = "  Số liệu 🌱 \t\tTiếng Việt\t \t"
    literal = 'private-marker <w:fldSimple> & "literal" _x0041_'
    export("Dữ liệu.TSV", "\ufeff" + data + "\r\n\r\n" + literal + "\r\t\n\n",
           data + "\r\r" + literal + "\r\t\r\r")
    export("empty.txt", "", "")
    export("plain.txt", "  Leading & trailing  ", "  Leading & trailing  ")
    for suffix, raw in (("txt", b"\xff"), ("txt", b"\xc3"), ("csv", b"valid"),
                        ("tsv", b"x\0y"), ("txt", b"text\x01")):
        source, target = root / ("bad." + suffix), root / "bad.docx"
        source.write_bytes(raw)
        assert run(source, target).returncode != 0 and not target.exists()

    sources = [root / "left.txt", root / "right.txt"]
    target = root / "race.docx"
    for source in sources:
        source.write_bytes(source.stem.encode())
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda src: run(src, target), sources))
    winner, = [src for src, result in zip(sources, results) if result.returncode == 0]
    inspect(target, winner.stem)
    assert not list(root.glob(".zh-*.docx"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("--word", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="Zenny document ") as folder:
        exercise(args.exe.resolve(strict=True), Path(folder).resolve(), args.word)
    print("PASS native DOCX relationships, paragraphs, tabs, Unicode, conflicts" +
          (" and Word COM readback" if args.word else ""))
