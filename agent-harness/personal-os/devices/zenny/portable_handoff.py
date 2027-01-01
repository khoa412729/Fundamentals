"""Exchange one reviewed report between Zenny and POCO using a trusted relay.

    prepare SOURCE SOURCE_SHA256 poco|zenny PACKET.json
    import PACKET.json PACKET_SHA256 poco|zenny OUTPUT_DIR
    verify PACKET.json PACKET_SHA256 poco|zenny OUTPUT_DIR
    ack PACKET.json PACKET_SHA256 ACK.json ACK_SHA256
    send SOURCE SOURCE_SHA256 poco|zenny EXCHANGE_DIR [ACK_SHA256 [WAIT_SECONDS]]
    accept PACKET.json PACKET_SHA256 poco|zenny OUTPUT_DIR [WAIT_SECONDS]

For one unattended exchange, run send, relay EXCHANGE_DIR/packet.json, run
accept at the receiver, return ack.json from beside the received packet,
then run send again with accept's independent ackSha256. Resume the same
commands after a disconnect. Use a dedicated private directory at each end
and a separate output directory. Optional waits are for atomic file arrival.

Send exact packet bytes to the named device. For manual prepare/import/ack,
return OUTPUT_DIR/ack.json. Obtain pins from the launchers independently of the
files. The relay must authenticate the peers and protect the report. The
packet contains the full report, including any embedded metadata. The
receipt records a point-in-time readback and cannot attest device identity.

Use private local directories, one per import. The caller controls all paths.
Keep the same packet to resume and use a new path for a new transfer. No
network calls, command dispatch, archive extraction or document activation.
"""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time
import uuid
import zipfile


class Rejected(Exception):
    pass


def require(ok, status="INVALID"):
    if not ok:
        raise Rejected(status)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":")).encode("ascii")


def local(path):
    path = path.absolute()
    require(".." not in path.parts)
    if os.name == "nt":
        require(re.fullmatch("[A-Za-z]:", path.drive) and ":" not in str(path)[2:])
    for part in reversed(path.parents):
        info = part.lstat()
        require(stat.S_ISDIR(info.st_mode) and not reparse(info), "UNSAFE_PATH")
    return path


def reparse(info):
    return getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT


def read(path, pin=None):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not reparse(info), "UNSAFE_PATH")
    data = path.read_bytes()
    if pin is not None:
        require(digest(data) == pin.lower(), "PIN_MISMATCH")
    return data


def matches(path, expected):
    try:
        data = read(path)
    except FileNotFoundError:
        return False
    require(data == expected, "CONFLICT")
    return True


def publish(path, data):
    """Publish complete bytes without replacing a different writer's file."""
    if matches(path, data):
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stage:
        temp = Path(stage.name)
        try:
            stage.write(data)
            stage.flush()
            os.fsync(stage.fileno())
        except OSError:
            stage.close()
            temp.unlink()
            raise
    try:
        try:
            if os.name == "nt":
                temp.rename(path)  # Windows refuses an existing destination.
            else:
                os.link(temp, path)
        except FileExistsError:
            pass
        require(matches(path, data), "RECONCILE")
    finally:
        temp.unlink(missing_ok=True)


def metadata(recipient, fmt, data):
    require(recipient in ("poco", "zenny") and fmt in ("txt", "tsv", "pdf", "xlsx", "docx"))
    # Catch accidental format mismatches. Only exchange trusted documents.
    if fmt in ("txt", "tsv"):
        require("\0" not in data.decode("utf-8-sig"))
    elif fmt == "pdf":
        require(data.startswith(b"%PDF-"))
    else:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            archive.getinfo("word/document.xml" if fmt == "docx" else "xl/workbook.xml")
    return dict(version=1, recipient=recipient, format=fmt, bytes=len(data), sha256=digest(data))


def packet(meta, data, transfer):
    return encode(dict(meta, transfer=transfer, payload=base64.b64encode(data).decode("ascii")))


def unpack(raw):
    row = json.loads(raw)
    data = base64.b64decode(row["payload"], validate=True)
    meta = metadata(row["recipient"], row["format"], data)
    require(re.fullmatch("[0-9a-f]{32}", row["transfer"]))
    # Exact schema, no extra fields, duplicate keys, paths or commands.
    require(raw == packet(meta, data, row["transfer"]))
    return dict(meta, packetSha256=digest(raw)), data


def prepare(source, source_pin, recipient, path):
    data = read(local(source), source_pin)
    meta = metadata(recipient, source.suffix[1:].lower(), data)
    path = local(path)
    require(path.suffix.lower() == ".json")
    try:
        raw = read(path)
    except FileNotFoundError:
        raw = packet(meta, data, uuid.uuid4().hex)
        publish(path, raw)
    saved, _ = unpack(raw)
    require(saved == dict(meta, packetSha256=digest(raw)), "CONFLICT")
    return dict(saved, status="PREPARED")


def receipt(meta):
    return encode(dict(meta, status="MATCH"))


def confirm(root, meta, data):
    # A receipt alone cannot establish that these are still the delivered bytes.
    proof = receipt(meta)
    require(matches(local(root / ".packet.sha256"), meta["packetSha256"].encode("ascii")), "MISSING_CLAIM")
    require(matches(local(root / "ack.json"), proof), "MISSING_ACK")
    require(matches(local(root / ("report." + meta["format"])), data), "MISSING_REPORT")
    return dict(meta, ackSha256=digest(proof))


def verify(path, pin, recipient, directory):
    meta, data = unpack(read(local(path), pin))
    require(meta["recipient"] == recipient, "WRONG_RECIPIENT")
    root = local(directory)
    require(root.exists(), "MISSING_CLAIM")
    return dict(confirm(root, meta, data), status="VERIFIED")


def receive(path, pin, recipient, directory):
    meta, data = unpack(read(local(path), pin))
    require(meta["recipient"] == recipient, "WRONG_RECIPIENT")
    root = local(directory)
    root.mkdir(mode=0o700, exist_ok=True)
    target = local(root / ("report." + meta["format"]))
    ack = root / "ack.json"
    proof = receipt(meta)
    acknowledged = matches(ack, proof)
    present = matches(target, data)
    # A deleted, previously acknowledged output may be an intentional change.
    require(present or not acknowledged, "CONFLICT")
    # Reserve this directory for one packet even if interrupted before the
    # report or acknowledgement is published. A matching rerun can continue.
    publish(root / ".packet.sha256", meta["packetSha256"].encode("ascii"))
    publish(target, data)
    publish(ack, proof)
    try:
        return dict(confirm(root, meta, data), status="IMPORTED")
    except (OSError, Rejected):
        raise Rejected("RECONCILE") from None


def acknowledge(path, pin, ack, ack_pin):
    meta, _ = unpack(read(local(path), pin))
    proof = read(local(ack), ack_pin)
    require(proof == receipt(meta), "RECEIPT_MISMATCH")
    return dict(meta, status="ACKNOWLEDGED", ackSha256=digest(proof))


def wait_for(path, seconds, pending):
    require(re.fullmatch("[0-9]+", seconds))
    deadline = time.monotonic() + int(seconds)
    while True:
        try:
            path.lstat()
            return
        except FileNotFoundError:
            remaining = deadline - time.monotonic()
            require(remaining > 0, pending)
            time.sleep(min(.1, remaining))


def send(source, source_pin, recipient, directory, ack_pin=None, seconds="0"):
    root = local(directory)
    if ack_pin is None:
        root.mkdir(mode=0o700, exist_ok=True)
    path, ack = local(root / "packet.json"), root / "ack.json"
    claim = root / ".packet.sha256"
    if ack_pin is None and not os.path.lexists(claim):
        # A crash after packet publication leaves prepare's exact bytes for
        # reuse. Never initiate a second transfer to recover a missing reply.
        require(not os.path.lexists(ack), "CONFLICT")
        result = prepare(source, source_pin, recipient, path)
        publish(claim, result["packetSha256"].encode("ascii"))
        return result
    # After launch, reconciliation is strictly read-only. Recheck the reviewed
    # source and recorded packet even if the relay supplies a plausible ACK.
    require(claim.exists(), "MISSING_CLAIM")
    require(path.exists(), "MISSING_PACKET")
    if ack_pin is not None:
        require(re.fullmatch("[0-9a-fA-F]{64}", ack_pin))
        wait_for(ack, seconds, "PENDING_ACK")
    pin = read(claim).decode("ascii")
    meta, _ = unpack(read(path, pin))
    expected = metadata(recipient, source.suffix[1:].lower(), read(local(source), source_pin))
    require(meta == dict(expected, packetSha256=pin), "CONFLICT")
    if ack_pin is None:
        matches(ack, receipt(meta))  # Absent is fine. Preserve a conflicting reply.
        return dict(meta, status="PREPARED")
    return acknowledge(path, pin, ack, ack_pin)


def accept(path, pin, recipient, directory, seconds="0"):
    path, root = local(path), local(directory)
    require(path.parent != root and path.name.lower() != "ack.json", "CONFLICT")
    wait_for(path, seconds, "PENDING_PACKET")
    meta, data = unpack(read(path, pin))
    require(meta["recipient"] == recipient, "WRONG_RECIPIENT")
    proof = receipt(meta)
    exported = path.parent / "ack.json"
    already_exported = matches(exported, proof)
    # Bind retries to the original output without sending its local path.
    # If the receiver was interrupted after publication but before readback,
    # only the same packet and destination may finish the work.
    destination = digest(os.fsencode(os.path.normcase(str(root))))
    binding = encode(dict(packet=meta["packetSha256"], destination=destination))
    claim = path.parent / ".delivery.json"
    finished = path.parent / ".verified.sha256"
    marker = digest(proof).encode("ascii")
    if already_exported or matches(finished, marker):
        require(matches(claim, binding), "MISSING_CLAIM")
    else:
        publish(claim, binding)
        receive(path, pin, recipient, root)
    # A lost outgoing ACK can be republished only after fresh readback.
    # Once verified, never recreate a deleted report or local receipt.
    checked = confirm(root, meta, data)
    publish(finished, marker)
    publish(exported, proof)
    require(matches(exported, proof), "RECONCILE")
    return dict(checked, status="IMPORTED")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True)
    for name, function, fields in (
        ("prepare", prepare, "source source_pin recipient path"),
        ("import", receive, "path pin recipient directory"),
        ("verify", verify, "path pin recipient directory"),
        ("ack", acknowledge, "path pin ack ack_pin"),
        ("send", send, "source source_pin recipient directory"),
        ("accept", accept, "path pin recipient directory"),
    ):
        command = commands.add_parser(name)
        command.set_defaults(function=function)
        for field in fields.split():
            command.add_argument(field, type=Path if field in ("source", "path", "ack", "directory") else str)
        if name == "send":
            command.add_argument("ack_pin", nargs="?")
        if name in ("send", "accept"):
            command.add_argument("seconds", nargs="?", default="0")
    args = vars(parser.parse_args())
    function = args.pop("function")
    try:
        result = function(**args)
    except Rejected as exc:
        result = dict(status=str(exc))
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError, zipfile.BadZipFile):
        result = dict(status="INVALID")
    except OSError:
        result = dict(status="IO_ERROR")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] in ("PREPARED", "IMPORTED", "VERIFIED", "ACKNOWLEDGED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
