#!/usr/bin/env python3
"""Project status-only receipts from the existing poco-job list JSONL output."""

import argparse
import json
import sys

STATUS_FIELDS = ("id", "title", "state", "created", "ended", "exit_code",
                 "signal", "repeat", "runs")


class ReceiptParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "poco-job-receipt: invalid arguments, see --help\n")


def metadata(row, position):
    """Only the state enum, numeric status, and ordinal can leave this mode."""
    status = row.get("state")
    if status not in ("running", "unknown", "cut", "failed", "stopped", "done"):
        raise ValueError("unrecognized job state")
    result = {"position": position, "state": status}
    for field in ("exit_code", "repeat", "runs"):
        if field in row:
            value = row[field]
            if not (field == "exit_code" and value is None) and (type(value) is not int or value < 0):
                raise ValueError("invalid job counter or exit code")
            result[field] = value
    if "signal" in row:
        result["signaled"] = row["signal"] is not None
    return result


def unique_fields(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("ambiguous status record")
    return row


def receipt(lines, ids=(), *, omit_title=False, metadata_only=False):
    fields = tuple(k for k in STATUS_FIELDS if not omit_title or k != "title")
    rows = {}
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=unique_fields if metadata_only else None)
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"invalid JSON on line {number}") from exc
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError(f"missing job identity on line {number}")
        ident = row["id"]
        if ident in rows:
            raise ValueError(f"duplicate job identity on line {number}")
        rows[ident] = {key: row[key] for key in fields if key in row}
    requested = list(dict.fromkeys(ids)) if ids else list(rows)
    if metadata_only:
        jobs, missing = [], []
        for position, ident in enumerate(requested, 1):
            if ident in rows:
                jobs.append(metadata(rows[ident], position))
            else:
                missing.append(position)
        return {"jobs": jobs, "missing_positions": missing}
    return {
        "jobs": [rows[ident] for ident in requested if ident in rows],
        "missing_ids": [ident for ident in requested if ident not in rows],
    }


def main():
    parser = ReceiptParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="specific job IDs; default: all listed jobs")
    parser.add_argument("--omit-title", action="store_true", help="exclude free-text job titles")
    parser.add_argument("--metadata-only", action="store_true",
                        help="return status by one-based position in the unique request or source order, without IDs or free text")
    args = parser.parse_args()
    try:
        result = receipt(sys.stdin, args.ids, omit_title=args.omit_title,
                         metadata_only=args.metadata_only)
    except ValueError as exc:
        if args.metadata_only:
            parser.exit(1, "poco-job-receipt: verify local status records\n")
        parser.exit(1, f"poco-job-receipt: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
