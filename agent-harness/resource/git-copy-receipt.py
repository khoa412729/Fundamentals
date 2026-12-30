#!/usr/bin/env python3
"""Compare a pinned Git source directory with an existing external copy."""

import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess


def source_manifest(repo, ref, source, flat=False, *, summary=False):
    def git(*args):
        cmd = ["git", "--no-replace-objects", "-C", os.fspath(repo), *args]
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL if summary else None)

    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    algorithm = git("rev-parse", "--show-object-format").decode().strip()
    args = ["ls-tree", "-z"]
    if not flat:
        args.append("-r")
    raw = git(*args, commit + ":" + source)
    rows = []
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        if kind == "tree":
            continue
        rows.append((os.fsdecode(name), mode, kind, oid))
    return commit, algorithm, raw, rows


def blob_hash(algorithm, size):
    h = hashlib.new(algorithm)
    h.update(f"blob {size}\0".encode("ascii"))
    return h


def file_stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def opened_same_file(before, opened):
    # Windows lstat and fstat can disagree about ctime for the same file.
    # Compare ctime across like observations below, preserving both checks.
    if os.name == "nt":
        return (file_stamp(before)[:-1] == file_stamp(opened)[:-1]
                and getattr(before, "st_birthtime_ns", None) == getattr(opened, "st_birthtime_ns", None))
    return file_stamp(before) == file_stamp(opened)


def inspect(root, row, algorithm):
    name, mode, kind, expected = row
    result = {"path": name, "source_mode": mode, "expected_oid": expected}
    if kind != "blob" or mode not in ("100644", "100755", "120000"):
        return {**result, "status": "unsupported_source_type"}, 0
    path = root / name
    try:
        # The explicitly supplied root may be a link; do not traverse a linked
        # descendant directory while reconciling the repository-relative paths.
        for parent in reversed(path.relative_to(root).parents):
            if parent == Path("."):
                continue
            info = (root / parent).lstat()
            if stat.S_ISLNK(info.st_mode) or (os.name == "nt" and
                    info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT):
                return {**result, "status": "symlink_parent"}, 0
        before = path.lstat()
        if mode == "120000":
            if not stat.S_ISLNK(before.st_mode):
                return {**result, "status": "type_mismatch"}, 0
            data = os.fsencode(os.readlink(path))
            h = blob_hash(algorithm, len(data))
            h.update(data)
            count = len(data)
            after = path.lstat()
        else:
            if not stat.S_ISREG(before.st_mode):
                return {**result, "status": "type_mismatch"}, 0
            count = 0
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "rb") as file:
                initial = os.fstat(file.fileno())
                if not opened_same_file(before, initial):
                    return {**result, "status": "changed_during_read"}, 0
                h = blob_hash(algorithm, initial.st_size)
                for chunk in iter(lambda: file.read(1024 * 1024), b""):
                    count += len(chunk)
                    h.update(chunk)
                finished = os.fstat(file.fileno())
            after = path.lstat()
            if count != initial.st_size or file_stamp(initial) != file_stamp(finished):
                return {**result, "status": "changed_during_read"}, count
        if file_stamp(before) != file_stamp(after):
            return {**result, "status": "changed_during_read"}, count
    except FileNotFoundError:
        return {**result, "status": "missing"}, 0
    except OSError as exc:
        return {**result, "status": "read_error", "errno": exc.errno}, 0
    actual = h.hexdigest()
    return {**result, "actual_oid": actual, "status": "match" if actual == expected else "different"}, count


def compare(repo, ref, source, target, flat=False, details=False, *, summary=False):
    commit, algorithm, raw, rows = source_manifest(repo, ref, source, flat, summary=summary)
    results, target_bytes = [], 0
    for row in rows:
        result, count = inspect(Path(target), row, algorithm)
        results.append(result)
        target_bytes += count
    result = {
        "source_commit": commit, "source_directory": source, "recursive": not flat,
        "object_format": algorithm, "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "checked": len(results), "counts": dict(collections.Counter(r["status"] for r in results)),
        "git_manifest_bytes": len(raw), "target_bytes_read": target_bytes,
        "entries": results if details else [r for r in results if r["status"] != "match"],
    }
    if summary:
        del result["source_directory"], result["entries"]
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo")
    p.add_argument("ref")
    p.add_argument("source", help="committed source directory, e.g. runtime")
    p.add_argument("target", help="existing destination directory")
    p.add_argument("--flat", action="store_true", help="only immediate source files")
    output = p.add_mutually_exclusive_group()
    output.add_argument("--summary", action="store_true", help="omit paths and per-entry metadata")
    output.add_argument("--details", action="store_true", help="include matching entries too")
    args = p.parse_args()
    try:
        result = compare(args.repo, args.ref, args.source, args.target, args.flat, args.details, summary=args.summary)
    except subprocess.CalledProcessError as exc:
        p.exit(1, f"Git source lookup failed (exit {exc.returncode})\n")
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
