"""Publish a verified, versioned Harness worker beside an existing worker.

Usage: python -I -B -S pack_worker.py SOURCE_DIR PARENT_SHA CHILD_SHA BACKEND_SHA
The three input pins identify the original files, in that order. The returned
runtimePins bind the installed files. No reviewed code is imported or started.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


PARENT, CHILD, BACKEND = FILES = ("manifest.json", "child-manifest.json", "child_backend.py")


class Conflict(Exception):
    """Fixed error labels only. Do not include paths or manifest data in output."""


def sha(value):
    return hashlib.sha256(value).hexdigest()


def pin(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", value):
        raise Conflict("INVALID_PIN")
    return value.lower()


def regular(path, directory=False):
    if not path.is_absolute() or ".." in path.parts:
        raise Conflict("ABSOLUTE_PATH_REQUIRED")
    if os.name == "nt" and (not re.fullmatch("[a-zA-Z]:", path.drive) or ":" in str(path)[2:]
                            or any(part.endswith((" ", ".")) for part in path.parts[1:])):
        raise Conflict("INVALID_LOCAL_PATH")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Conflict("INDIRECT_PATH")
    if not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode):
        raise Conflict("FILE_TYPE")
    return info


def checked(path, expected, retain=False):
    before = regular(path)
    with path.open("rb") as source:
        if not os.path.samestat(before, os.fstat(source.fileno())):
            raise Conflict("FILE_CHANGED")
        if retain:
            data = source.read()
            actual = sha(data)
        else:
            digest = hashlib.sha256()
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
            actual = digest.hexdigest()
    if actual != expected or not os.path.samestat(before, regular(path)):
        raise Conflict("PIN_MISMATCH")
    if retain:
        return data


def unique(items):
    table = dict(items)
    if len(table) != len(items):
        raise Conflict("DUPLICATE_KEY")
    return table


def verify_manifest(data):
    record = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    pins = record.get("pins") if isinstance(record, dict) else None
    if not isinstance(pins, dict) or not pins:
        raise Conflict("MISSING_PINS")
    seen = set()
    for key, digest in pins.items():
        dependency = Path(key)
        if dependency in seen:
            raise Conflict("DUPLICATE_PATH")
        seen.add(dependency)
        checked(dependency, pin(digest))
    return record


def members(text, start):
    """Locate string tokens in an already validated object without reformatting it."""
    decoder = json.JSONDecoder()
    pos = start + 1
    while True:
        pos = re.compile(r"\s*").match(text, pos).end()
        if text[pos] == "}":
            break
        key, end = decoder.raw_decode(text, pos)
        value_start = re.compile(r"\s*:\s*").match(text, end).end()
        _, value_end = decoder.raw_decode(text, value_start)
        yield key, pos, end, value_start, value_end
        pos = re.compile(r"\s*,?").match(text, value_end).end()


def relocate(data, record, source, target, expected_backend):
    # Keep the BOM, line endings, key order, external engines and unrelated
    # evidence byte-for-byte. A path repeated elsewhere is not a pin.
    paths = [name for name in record["pins"] if Path(name) == source / BACKEND]
    if len(paths) != 1 or pin(record["pins"][paths[0]]) != expected_backend:
        raise Conflict("BACKEND_BINDING")
    text = data.decode("utf-8")
    changes = []
    for field, _, _, start, _ in members(text, text.index("{")):
        if field == "pins":
            for key, left, right, _, _ in members(text, start):
                if key == paths[0]:
                    changes.append((left, right, json.dumps(str(target / BACKEND))))
        elif field in ("evidence", "owner_draft_recovery_candidate") and isinstance(record[field], dict):
            for key, _, _, left, right in members(text, start):
                if key == "old_manifest" and record[field][key] == str(source / CHILD):
                    changes.append((left, right, json.dumps(str(target / CHILD))))
    for left, right, replacement in reversed(changes):
        text = text[:left] + replacement + text[right:]
    return text.encode("utf-8")


def publish(stage, target):
    # A POSIX rename can silently replace an existing empty directory.
    # Windows rename already has no-replace semantics. Use the same on Linux.
    if os.name == "nt":
        stage.rename(target)
    elif sys.platform == "linux":
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(target), 1):
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
    else:
        raise Conflict("NO_EXCLUSIVE_RENAME")


def verify_set(folder, digests):
    regular(folder, directory=True)
    if {entry.name for entry in folder.iterdir()} != set(FILES):
        raise Conflict("UNEXPECTED_CONTENTS")
    for name, expected in zip(FILES, digests):
        if regular(folder / name).st_nlink != 1:
            raise Conflict("LINKED_COMPONENT")
        checked(folder / name, expected)


def pack(source, parent_sha, child_sha, backend_sha):
    source = Path(source)
    regular(source, directory=True)
    pins = tuple(map(pin, (parent_sha, child_sha, backend_sha)))
    worker_id = sha(" ".join(pins).encode("ascii"))
    target = source.parent / ("ZennyHarness.Worker-" + worker_id)
    # Hash all three snapshots before following any manifest-provided paths.
    parent, child, backend = [checked(source / name, digest, True) for name, digest in zip(FILES, pins)]
    verify_manifest(parent)
    record = verify_manifest(child)
    remapped = relocate(child, record, source, target, pins[2])
    installed = (pins[0], sha(remapped), pins[2])
    if not os.path.lexists(target):
        with tempfile.TemporaryDirectory(prefix=".zh-worker-", dir=source.parent) as directory:
            stage = Path(directory)
            for name, data in zip(FILES, (parent, remapped, backend)):
                with (stage / name).open("xb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            verify_set(stage, installed)
            try:
                publish(stage, target)
            except FileExistsError:
                pass  # A concurrent publisher must have produced the exact same set.
    verify_set(target, installed)
    verify_manifest(parent)
    final = verify_manifest(remapped)
    if pin(final["pins"].get(str(target / BACKEND))) != pins[2]:
        raise Conflict("RELOCATED_BACKEND")
    return dict(status="VERIFIED", workerId=worker_id, runtimePins=" ".join(installed))


if __name__ == "__main__":
    try:
        if len(sys.argv) != 5:
            raise Conflict("USAGE")
        print(json.dumps(pack(*sys.argv[1:])))
    except (Conflict, ValueError, OSError, RecursionError) as exc:
        print(json.dumps(dict(status="FAILED", error=str(exc) if isinstance(exc, Conflict) else type(exc).__name__)))
        sys.exit(1)
