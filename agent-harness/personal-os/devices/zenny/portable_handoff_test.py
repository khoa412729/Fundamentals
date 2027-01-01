"""Run fresh local clients in both directions. No network or Office needed."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

SCRIPT = Path(__file__).with_name("portable_handoff.py").resolve()
PRIVATE = "private-fixture-name"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(*args, expected):
    result = subprocess.run([sys.executable, "-B", SCRIPT, *args], capture_output=True, timeout=20)
    assert not result.stderr and PRIVATE.encode() not in result.stdout
    body = json.loads(result.stdout)
    assert body["status"] in expected, body
    ok = body["status"] in ("PREPARED", "IMPORTED", "VERIFIED", "ACKNOWLEDGED")
    assert result.returncode == (0 if ok else 1)
    if not ok:
        assert set(body) == {"status"}
    return body


def snapshot(*paths):
    return [(p.stat().st_mtime_ns, sha(p)) for p in paths]


def round_trip(root):
    src = root / (PRIVATE + ".tsv")
    src.write_bytes("Bài học\tSố câu\r\nĐiện học\t12\r\n".encode())
    packet = root / "outgoing.json"
    prepare = ("prepare", src, sha(src), "poco", packet)
    call("prepare", src, "0" * 64, "poco", packet, expected={"PIN_MISMATCH"})
    assert not packet.exists()
    prepared = call(*prepare, expected={"PREPARED"})
    assert PRIVATE.encode() not in packet.read_bytes()
    assert prepared["packetSha256"] == sha(packet) and prepared["sha256"] == sha(src)
    assert prepared["bytes"] == src.stat().st_size and prepared["recipient"] == "poco"

    # Only the packet bytes cross to the receiver. Authenticate pins separately.
    incoming = root / "incoming.json"
    incoming.write_bytes(packet.read_bytes())
    output = root / "received"
    pin = prepared["packetSha256"]
    receive = ("import", incoming, pin, "poco", output)
    call("import", incoming, pin, "zenny", output, expected={"WRONG_RECIPIENT"})
    incoming.write_bytes(incoming.read_bytes() + b" ")
    call(*receive, expected={"PIN_MISMATCH"})
    assert not output.exists()
    incoming.write_bytes(packet.read_bytes())
    verify = ("verify", *receive[1:])
    call(*verify, expected={"MISSING_CLAIM"})
    assert not output.exists()
    imported = call(*receive, expected={"IMPORTED"})
    target, ack = output / "report.tsv", output / "ack.json"
    assert target.read_bytes() == src.read_bytes() and imported["ackSha256"] == sha(ack)
    returned = root / "returned.json"
    returned.write_bytes(ack.read_bytes())
    confirm = ("ack", packet, pin, returned, imported["ackSha256"])
    assert call(*confirm, expected={"ACKNOWLEDGED"})["sha256"] == sha(src)

    before = snapshot(packet, target, ack)
    claim = output / ".packet.sha256"
    original = claim.read_bytes()
    assert call(*verify, expected={"VERIFIED"}) == dict(imported, status="VERIFIED")
    call("verify", incoming, pin, "zenny", output, expected={"WRONG_RECIPIENT"})
    call("verify", incoming, "a" * 64, "poco", output, expected={"PIN_MISMATCH"})
    claim.write_bytes(b"other claim")
    call(*verify, expected={"CONFLICT"})
    claim.unlink()
    call(*verify, expected={"MISSING_CLAIM"})
    assert not claim.exists()
    claim.write_bytes(original)
    assert call(*prepare, expected={"PREPARED"}) == prepared
    assert call(*receive, expected={"IMPORTED"}) == imported
    assert snapshot(packet, target, ack) == before
    # Model interruption just before ack publication. The report is preserved.
    ack.unlink()
    call(*verify, expected={"MISSING_ACK"})
    assert not ack.exists()
    assert call(*receive, expected={"IMPORTED"}) == imported
    assert snapshot(packet, target) == before[:2] and sha(ack) == sha(returned)

    other = root / "new.json"
    call(*prepare[:-1], other, expected={"PREPARED"})
    assert sha(other) != pin
    call("ack", other, sha(other), returned, sha(returned), expected={"RECEIPT_MISMATCH"})
    returned.write_bytes(b"{}")
    call(*confirm, expected={"PIN_MISMATCH"})
    target.write_bytes(b"edited")
    call(*verify, expected={"CONFLICT"})
    call(*receive, expected={"CONFLICT"})
    assert target.read_bytes() == b"edited"
    target.unlink()
    call(*verify, expected={"MISSING_REPORT"})
    call(*receive, expected={"CONFLICT"})
    assert not target.exists()
    src.write_bytes(b"revised")
    call(*prepare, expected={"PIN_MISMATCH"})
    call("prepare", src, sha(src), "poco", packet, expected={"CONFLICT"})
    assert sha(packet) == pin


def reject_untrusted_fields(root):
    packet = json.loads((root / "outgoing.json").read_bytes())
    incoming = root / "altered.json"
    output = root / "invalid"
    for changes in (dict(format="../file"), dict(command="ignored"), dict(path=PRIVATE),
                    dict(payload="!"), dict(sha256="0" * 64), dict(bytes=1)):
        incoming.write_bytes(json.dumps(dict(packet, **changes), sort_keys=True,
                                        separators=(",", ":")).encode())
        call("import", incoming, sha(incoming), "poco", output, expected={"INVALID"})
        assert not output.exists()
    if os.name != "nt":
        outside = root / "outside"
        outside.mkdir()
        output.symlink_to(outside, target_is_directory=True)
        good = root / "outgoing.json"
        call("import", good, sha(good), "poco", output, expected={"UNSAFE_PATH"})
        assert not list(outside.iterdir())


def compete(root):
    output = root / "contended"
    packets = []
    for fmt, xml in (("xlsx", "xl/workbook.xml"), ("docx", "word/document.xml")):
        # ZIP fixtures exercise opaque transfer only. No Office activation.
        source = root / ("source." + fmt)
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr(xml, "<fixture/>")
        path = source.with_suffix("." + fmt + ".json")
        call("prepare", source, sha(source), "zenny", path, expected={"PREPARED"})
        packets.append(path)

    def send(path):
        return call("import", path, sha(path), "zenny", output, expected={"IMPORTED", "CONFLICT"})

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(send, packets))
    assert sorted(row["status"] for row in results) == ["CONFLICT", "IMPORTED"]
    winner, = [row for row in results if row["status"] == "IMPORTED"]
    report, = output.glob("report.*")
    assert sha(report) == winner["sha256"]
    assert sha(output / "ack.json") == winner["ackSha256"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix=PRIVATE) as folder:
        root = Path(folder).resolve()
        round_trip(root)
        reject_untrusted_fields(root)
        compete(root)
    print("PASS portable handoff, recipient and byte pins, recovery, changed files and competing imports")
