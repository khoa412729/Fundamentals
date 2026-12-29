"""Optional read-only receipt and exact retrieval for an existing authorized log.

No archiving, transcript edits, subprocess execution, indexing service or policy.
The caller retains the original artifact and provides its logical source label.
"""
import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def lines(raw):
    """Physical LF-delimited lines, with CRLF and all original bytes preserved."""
    parts = raw.split(b"\n")
    return [part + b"\n" for part in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def receipt(raw, source, literals=(), exit_status=None):
    records = lines(raw)
    matches = []
    for literal in literals:
        if not literal or "\n" in literal:
            raise ValueError("literal must be nonempty and single-line")
        needle = literal.encode("utf-8")
        hits = [i for i, line in enumerate(records, 1) if needle in line]
        matches.append({"literal": literal, "matching_lines": hits, "count": len(hits)})
    return {"source": source, "sha256": digest(raw), "bytes": len(raw),
            "line_count": len(records), "exit_status": exit_status, "matches": matches}


def extract(raw, source, expected, ranges):
    actual = digest(raw)
    if actual != expected.lower():
        raise ValueError("source SHA-256 mismatch; obtain the original or inspect current source")
    records = lines(raw)
    offsets = [0]
    for line in records:
        offsets.append(offsets[-1] + len(line))
    excerpts = []
    for start, end in ranges:
        if not 1 <= start <= end <= len(records):
            raise ValueError("requested range outside source")
        lo, hi = offsets[start - 1], offsets[end]
        fragment = raw[lo:hi]
        entry = {"start_line": start, "end_line": end, "start_byte": lo,
                 "end_byte_exclusive": hi, "sha256": digest(fragment)}
        try:
            entry.update(encoding="utf-8", content=fragment.decode("utf-8"))
        except UnicodeDecodeError:
            entry.update(encoding="base64", content=base64.b64encode(fragment).decode("ascii"))
        excerpts.append(entry)
    return {"source": source, "sha256": actual, "bytes": len(raw), "excerpts": excerpts}


def line_range(value):
    try:
        a, sep, b = value.partition(":")
        return int(a), int(b) if sep else int(a)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use START or START:END (inclusive)") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for action in ("inspect", "retrieve"):
        item = sub.add_parser(action)
        item.add_argument("path", type=Path)
        item.add_argument("--source", required=True, help="logical artifact identity, not a secret")
        if action == "inspect":
            item.add_argument("--literal", action="append", default=[])
            item.add_argument("--exit-status", type=int, default=None,
                              help="actual externally recorded exit status; omitted if unknown")
            item.add_argument("--sha256", help="optional expected original digest")
        else:
            item.add_argument("--sha256", required=True)
            item.add_argument("--range", type=line_range, action="append", required=True)
    args = parser.parse_args(argv)
    try:
        raw = args.path.read_bytes()
        if args.operation == "inspect" and args.sha256 is not None and digest(raw) != args.sha256.lower():
            raise ValueError("source SHA-256 mismatch; obtain the original or inspect current source")
        value = (receipt(raw, args.source, args.literal, args.exit_status)
                 if args.operation == "inspect" else
                 extract(raw, args.source, args.sha256, args.range))
    except (OSError, ValueError) as exc:
        print(f"observation receipt: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(value, ensure_ascii=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
