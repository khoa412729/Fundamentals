#!/usr/bin/env python3
"""Project status-only receipts from the existing poco-job list JSONL output."""

import argparse
import json
import sys

STATUS_FIELDS = ("id", "title", "state", "created", "ended", "exit_code",
                 "signal", "repeat", "runs")


def receipt(lines, ids=(), *, omit_title=False):
    fields = tuple(k for k in STATUS_FIELDS if not omit_title or k != "title")
    rows = {}
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError as exc:
            raise ValueError(f"invalid JSON on line {number}") from exc
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError(f"missing job identity on line {number}")
        ident = row["id"]
        if ident in rows:
            raise ValueError(f"duplicate job identity on line {number}")
        rows[ident] = {key: row[key] for key in fields if key in row}
    requested = list(dict.fromkeys(ids)) if ids else list(rows)
    return {
        "jobs": [rows[ident] for ident in requested if ident in rows],
        "missing_ids": [ident for ident in requested if ident not in rows],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="specific job IDs; default: all listed jobs")
    parser.add_argument("--omit-title", action="store_true", help="exclude free-text job titles")
    args = parser.parse_args()
    try:
        result = receipt(sys.stdin, args.ids, omit_title=args.omit_title)
    except ValueError as exc:
        parser.exit(1, f"poco-job-receipt: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
