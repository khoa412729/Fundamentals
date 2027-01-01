"""Read existing Zenny job records without executing or replaying operations."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from collections import Counter


def plain(path, directory=False):
    info = path.lstat()
    if (not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("unexpected file type")
    return info


def read(path, digest=False):
    before = plain(path)
    with path.open("rb") as f:
        opened = os.fstat(f.fileno())
        if not os.path.samestat(before, opened):
            raise ValueError("changed file")
        if digest:
            h = hashlib.sha256()
            for block in iter(lambda: f.read(65536), b""):
                h.update(block)
            result = (before.st_size, h.hexdigest())
        else:
            result = json.load(f, object_pairs_hook=unique)
        end = os.fstat(f.fileno())
    for info in (opened, end, plain(path)):
        if (not os.path.samestat(before, info) or before.st_size != info.st_size
                or before.st_mtime_ns != info.st_mtime_ns):
            raise ValueError("changed file")
    return result


def unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError("duplicate key")
    return obj


def inspect(root, rid, operation=None, copies=None, expected=None):
    # Match the deployed agent.py request ID format before joining paths.
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,40}", rid):
        return "INVALID_ID"
    try:
        plain(root, True)
        job = root / rid
        plain(job, True)
        req = read(job / "request.json")
        op = req["op"]
        if not isinstance(op, str) or not op or req["id"] != rid or (
                operation is not None and op != operation):
            return "MISMATCH"
        try:
            record = read(job / "receipt.json")
        except FileNotFoundError:
            return "REQUEST_ONLY"
        inner = record["receipt"]
        if (record["id"] != rid or record["operation"] != op
                or inner.get("id", rid) != rid or inner.get("operation", op) != op):
            return "MISMATCH"
        if (record["status"] != "VERIFIED" or type(record.get("backend_exit")) is not int
                or record["backend_exit"] != 0 or inner.get("status") != "VERIFIED"):
            return "RECONCILE"
        if inner.get("id") != rid:
            return "UNVERIFIED"
        if copies is None or op != "verified_file_copy":
            return "RECEIPT_ONLY"
        plain(copies, True)
        plain(copies / rid, True)
        size, sha = read(copies / rid / "verified-copy.txt", digest=True)
        if (type(inner["bytes"]) is not int or size != inner["bytes"]
                or sha != inner["sha256"] or (expected is not None and expected != sha)):
            return "MISMATCH"
        return "EXPECTED_COPY_MATCH" if expected is not None else "COPY_MATCHES_RECEIPT"
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError):
        return "UNVERIFIED"


def capture(jobs, copies):
    """Select only identified job records and independently matched copies."""
    plain(jobs, True)
    plain(copies, True)
    files = {}
    for job in sorted(jobs.iterdir()):
        rid = job.name
        if not re.fullmatch(r"[A-Za-z0-9_-]{8,40}", rid):
            raise ValueError("Unrecognized entry")
        plain(job, True)
        for name in ("request.json", "receipt.json"):
            try:
                size, sha = read(job / name, digest=True)
            except FileNotFoundError:
                if name == "request.json":
                    raise
            else:
                files[f"jobs/{rid}/{name}"] = [size, sha]
        if inspect(jobs, rid, copies=copies) == "COPY_MATCHES_RECEIPT":
            path = copies / rid / "verified-copy.txt"
            files[f"copies/{rid}/verified-copy.txt"] = list(read(path, digest=True))
    return files


def history(folder):
    plain(folder, True)
    jobs, copies = folder / "jobs", folder / "copies"
    recorded = read(folder / "snapshot.json")
    if recorded != capture(jobs, copies):
        raise ValueError("Archive differs from its inventory")
    counts = Counter()
    for job in jobs.iterdir():
        outcome = inspect(jobs, job.name, copies=copies)
        if outcome == "RECONCILE":
            rec = read(job / "receipt.json")
            inner = rec["receipt"]
            # An explicit permanent stop is distinct from an outstanding
            # request. Neither missing evidence nor a stop proves success.
            if (rec["operation"] == "verified_file_copy"
                    and rec["status"] == "STOPPED_NO_RETRY"
                    and inner.get("status") == "STOPPED"
                    and inner.get("reason") == "BACKEND_RECEIPT_MISSING"):
                outcome = "STOPPED_UNCONFIRMED_NO_RETRY"
        counts[outcome] += 1
    return dict(counts=dict(counts), source="ARCHIVE")


def snapshot(jobs, copies, folder):
    """Publish a read-only history view, never requests into a live queue."""
    import shutil
    import tempfile
    expected = capture(jobs, copies)
    if folder.exists() or folder.is_symlink():
        plain(folder, True)
        if read(folder / "snapshot.json") != expected:
            raise ValueError("Preserve prior snapshot")
        return history(folder)
    stage = Path(tempfile.mkdtemp(prefix=".zh-history-", dir=folder.parent))
    try:
        (stage / "jobs").mkdir()
        (stage / "copies").mkdir()
        for key in expected:
            kind, rid, name = key.split("/")
            src = (jobs if kind == "jobs" else copies) / rid / name
            plain(src.parent, True)
            plain(src)
            target = stage / key
            target.parent.mkdir(exist_ok=True)
            with src.open("rb") as source, target.open("xb") as out:
                shutil.copyfileobj(source, out)
        (stage / "snapshot.json").write_text(json.dumps(expected, sort_keys=True), encoding="utf-8")
        result = history(stage)
        if expected != capture(jobs, copies):
            raise ValueError("Job records changed")
        if folder.exists() or folder.is_symlink():
            raise FileExistsError()
        stage.rename(folder)
        return result
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path)
    parser.add_argument("--id")
    parser.add_argument("--operation")
    parser.add_argument("--copy-jobs", type=Path)
    parser.add_argument("--expected-sha256")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--snapshot", type=Path)
    mode.add_argument("--history", action="store_true")
    args = parser.parse_args()
    if args.snapshot or args.history:
        if args.id or args.operation or args.expected_sha256 or bool(args.snapshot) != bool(args.copy_jobs):
            parser.error("snapshot requires --copy-jobs, history reads its own archive")
        try:
            result = snapshot(args.jobs, args.copy_jobs, args.snapshot) if args.snapshot else history(args.jobs)
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            print(json.dumps(dict(counts=dict(UNAVAILABLE=1))))
            if args.snapshot:
                raise SystemExit(1)
        else:
            print(json.dumps(result, sort_keys=True))
        return
    if args.expected_sha256 is not None and not (args.id and args.copy_jobs
                                                and args.operation == "verified_file_copy"):
        parser.error("bind expected digest to one verified_file_copy ID and copy jobs root")
    try:
        plain(args.jobs, True)
        ids = [args.id] if args.id is not None else [p.name for p in args.jobs.iterdir()]
        counts = Counter(inspect(args.jobs, i, args.operation, args.copy_jobs,
                                 args.expected_sha256) for i in ids)
    except OSError:
        counts = {"UNAVAILABLE": 1}
    except ValueError:
        counts = {"UNAVAILABLE": 1}
    print(json.dumps(dict(counts=counts), sort_keys=True))


if __name__ == "__main__":
    main()
