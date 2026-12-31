"""Optional read-only receipt and exact retrieval for an existing authorized log.

No archiving, transcript edits, subprocess execution, indexing service or policy.
The caller retains the original artifact and provides its logical source label.
"""
import argparse
import base64
import hashlib
import json
import re
import sys
from pathlib import Path


class ReceiptParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes invalid argument values, including labels,
        # selectors or paths. Keep diagnostics independent of those values.
        self.exit(2, "observation receipt: invalid arguments, see --help\n")


def metadata_source(source):
    """Only static public categories can cross the metadata boundary."""
    return source if source in ("ci", "test", "build", "job") else "artifact"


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


def search(raw, source, literals=(), patterns=(), context=0, exit_status=None, *, masked=False):
    """Locate and recover matching physical lines from the same immutable read.

    Regex operates on decoded single lines (without LF/CRLF); surrogateescape
    retains invalid UTF-8 for matching, while extraction preserves exact bytes.
    Overlapping/adjacent windows are coalesced, with every match still reported.
    """
    if not literals and not patterns:
        raise ValueError("search requires a literal or regex")
    if context < 0:
        raise ValueError("context must be nonnegative")
    info = receipt(raw, source, literals, exit_status)
    records = lines(raw)
    for pattern in patterns:
        try:
            matcher = re.compile(pattern)
        except re.error as exc:
            raise ValueError("invalid regex") from exc
        hits = []
        for i, line in enumerate(records, 1):
            body = line.removesuffix(b"\n")
            if line.endswith(b"\r\n"):
                body = body.removesuffix(b"\r")
            if matcher.search(body.decode("utf-8", errors="surrogateescape")):
                hits.append(i)
        info["matches"].append({"regex": pattern, "matching_lines": hits,
                                "count": len(hits)})
    if masked:
        return {**info, "context": context}
    selected = sorted({i for match in info["matches"] for i in match["matching_lines"]})
    ranges = []
    for i in selected:
        start, end = max(1, i - context), min(len(records), i + context)
        if ranges and start <= ranges[-1][1] + 1:
            ranges[-1] = (ranges[-1][0], max(end, ranges[-1][1]))
        else:
            ranges.append((start, end))
    return {**info, "context": context,
            "excerpts": extract(raw, source, info["sha256"], ranges)["excerpts"]}


def handoff(artifacts, literals=(), patterns=(), context=0, mask=(), *, metadata_only=False):
    """Project a caller-selected sequence of pinned observations without rewriting history."""
    labels = [label for label, _, _ in artifacts]
    if not labels or not all(labels) or len(set(labels)) != len(labels):
        raise ValueError("unique nonempty source labels required")
    masked = set(mask)
    if masked.difference(labels):
        raise ValueError("unknown masked source")
    if context < 0 or (context and not (literals or patterns)):
        raise ValueError("context requires selectors and must be nonnegative")
    observations = []
    for label, path, expected in artifacts:
        raw = Path(path).read_bytes()
        if digest(raw) != expected.lower():
            raise ValueError("source SHA-256 mismatch in batch")
        if literals or patterns:
            info = search(raw, label, literals, patterns, context, masked=metadata_only or label in masked)
            # Define selectors once for the batch. Preserve hit positions, even
            # when the caller already has the evidence and only needs a pointer.
            info["hits"] = [match["matching_lines"] for match in info.pop("matches")]
            del info["context"]
        else:
            info = receipt(raw, label)
            del info["matches"]
        info["masked"] = metadata_only or label in masked or not (literals or patterns)
        if metadata_only:
            info["source"] = f"artifact-{len(observations) + 1}"
        observations.append(info)
    if metadata_only:
        return {"literal_count": len(literals), "regex_count": len(patterns),
                "observations": observations}
    return {"literals": list(literals), "regex": list(patterns), "context": context,
            "observations": observations}


def encode_raw(raw):
    try:
        return {"encoding": "utf-8", "content": raw.decode("utf-8")}
    except UnicodeDecodeError:
        return {"encoding": "base64", "content": base64.b64encode(raw).decode("ascii")}


def _number(value):
    return re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value) is not None


def _node_pass(raw):
    """Strict supported subset: top-level Node TAP 13 with only successful tests."""
    rows = raw.decode("utf-8").splitlines()
    if not rows or rows[0] != "TAP version 13":
        raise ValueError("header")
    i, cases = 1, []
    while i < len(rows) and rows[i].startswith("# Subtest: "):
        name = rows[i][len("# Subtest: "):]
        if not name or not name.isprintable() or " # " in name:
            raise ValueError("test name or directive")
        n = len(cases) + 1
        if rows[i + 1:i + 3] != [f"ok {n} - {name}", "  ---"]:
            raise ValueError("test identity or result")
        d = rows[i + 3].removeprefix("  duration_ms: ")
        if not rows[i + 3].startswith("  duration_ms: ") or not _number(d):
            raise ValueError("duration")
        i += 4
        if i < len(rows) and rows[i] == "  type: 'test'":
            i += 1
        if i >= len(rows) or rows[i] != "  ...":
            raise ValueError("unexpected diagnostic")
        cases.append([name, d])
        i += 1
    n = len(cases)
    expected = [f"1..{n}", f"# tests {n}", "# suites 0", f"# pass {n}",
                "# fail 0", "# cancelled 0", "# skipped 0", "# todo 0"]
    if not n or rows[i:i + 8] != expected or len(rows) != i + 9:
        raise ValueError("summary or unrecognized output")
    d = rows[-1].removeprefix("# duration_ms ")
    if not rows[-1].startswith("# duration_ms ") or not _number(d):
        raise ValueError("total duration")
    return {"passed": n, "duration_ms": d, "cases_name_duration_ms": cases}


def _unittest_pass(raw):
    """Strict supported subset: standard unittest -v, all tests passed."""
    rows = raw.decode("utf-8").splitlines()
    if len(rows) < 6 or rows[-5] != "" or not re.fullmatch(r"-{70}", rows[-4]):
        raise ValueError("summary")
    count = re.fullmatch(r"Ran ([0-9]+) tests? in ([0-9]+(?:\.[0-9]+)?)s", rows[-3])
    if count is None or rows[-2:] != ["", "OK"]:
        raise ValueError("summary or unrecognized output")
    cases = []
    for line in rows[:-5]:
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*) \(([A-Za-z_][A-Za-z0-9_.]*)\) \.\.\. ok", line)
        if m is None or m[2].rsplit(".", 1)[-1] != m[1]:
            raise ValueError("unexpected case or diagnostic")
        cases.append(m[2])
    if not cases or len(cases) != int(count[1]):
        raise ValueError("count")
    return {"passed": len(cases), "duration_seconds": count[2], "cases": cases}


def project_tests(raw, source, format_name, exit_status=None, verbose=False, *, metadata_only=False):
    """Only recognized success gets a count. Metadata mode never falls back to raw."""
    if metadata_only and verbose:
        raise ValueError("choose metadata or verbose output")
    if metadata_only:
        source = metadata_source(source)
        if format_name not in ("node-tap", "python-unittest"):
            raise ValueError("unsupported test format")
        if exit_status is not None and type(exit_status) is not int:
            raise ValueError("invalid exit status")
    base = {"source": source, "sha256": digest(raw), "bytes": len(raw),
            "format": format_name, "exit_status": exit_status}
    reason = ("verbose_requested" if verbose else "unknown_exit_status" if exit_status is None
              else "nonzero_exit_status" if exit_status != 0 else None)
    if not reason:
        try:
            # Reject control/escape characters except ordinary LF/CRLF. Avoid
            # silently hiding terminal warnings or unrelated non-line content.
            body = raw.replace(b"\r\n", b"\n")
            if any(b < 32 and b != 10 or b == 127 for b in body):
                raise ValueError("control characters")
            parser = {"node-tap": _node_pass, "python-unittest": _unittest_pass}[format_name]
            data = parser(raw)
            if metadata_only:
                return {**base, "mode": "metadata", "passed": data["passed"]}
            candidate = {**base, "mode": "compact", **data}
            if len(serialize(candidate)) + 1 < len(raw):
                return candidate
            reason = "not_smaller"
        except (UnicodeDecodeError, ValueError, IndexError, KeyError):
            reason = "unrecognized_output"
    if metadata_only:
        return {**base, "mode": "metadata", "reason": reason}
    return {**base, "mode": "full", "reason": reason, **encode_raw(raw)}


def serialize(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def line_range(value):
    try:
        a, sep, b = value.partition(":")
        return int(a), int(b) if sep else int(a)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use START or START:END (inclusive)") from exc


def main(argv=None):
    parser = ReceiptParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    def metadata_option(group):
        group.add_argument("--metadata-only", action="store_true",
                           help="withhold custom source labels, selectors, excerpts, test names and raw fallback")

    for action in ("inspect", "search", "retrieve", "project-tests"):
        item = sub.add_parser(action)
        item.add_argument("path", type=Path)
        item.add_argument("--source", required=True, help="logical artifact identity, not a secret")
        if action in ("inspect", "search"):
            metadata_option(item)
            item.add_argument("--literal", action="append", default=[])
            if action == "search":
                item.add_argument("--regex", action="append", default=[], help="Python regex, matched per line")
                item.add_argument("--context", type=int, default=0, help="lines before and after each match")
            item.add_argument("--exit-status", type=int, default=None,
                              help="actual externally recorded exit status; omitted if unknown")
            item.add_argument("--sha256", help="optional expected original digest")
        elif action == "retrieve":
            item.add_argument("--sha256", required=True)
            item.add_argument("--range", type=line_range, action="append", required=True)
        else:
            item.add_argument("--sha256", help="optional expected original digest")
            item.add_argument("--format", required=True, choices=("node-tap", "python-unittest"))
            item.add_argument("--exit-status", type=int)
            output = item.add_mutually_exclusive_group()
            metadata_option(output)
            output.add_argument("--verbose", action="store_true", help="include complete raw output")
    batch = sub.add_parser("handoff", help="project verified observations in supplied order")
    metadata_option(batch)
    batch.add_argument("--artifact", nargs=3, metavar=("SOURCE", "PATH", "SHA256"),
                       action="append", required=True)
    batch.add_argument("--literal", action="append", default=[])
    batch.add_argument("--regex", action="append", default=[])
    batch.add_argument("--context", type=int, default=0)
    batch.add_argument("--mask", action="append", default=[], help="omit excerpts for this source")
    args = parser.parse_args(argv)
    try:
        if args.operation == "handoff":
            value = handoff(args.artifact, args.literal, args.regex, args.context, args.mask,
                            metadata_only=args.metadata_only)
        else:
            raw = args.path.read_bytes()
            if args.operation != "retrieve" and args.sha256 is not None and digest(raw) != args.sha256.lower():
                raise ValueError("source SHA-256 mismatch; obtain the original or inspect current source")
            if args.operation == "inspect":
                value = receipt(raw, args.source, args.literal, args.exit_status)
            elif args.operation == "search":
                value = search(raw, args.source, args.literal, args.regex, args.context, args.exit_status,
                               masked=args.metadata_only)
            elif args.operation == "retrieve":
                value = extract(raw, args.source, args.sha256, args.range)
            else:
                value = project_tests(raw, args.source, args.format, args.exit_status, args.verbose,
                                      metadata_only=args.metadata_only)
            if args.operation in ("inspect", "search") and args.metadata_only:
                value["matches"] = [{"count": m["count"], "matching_lines": m["matching_lines"]}
                                    for m in value["matches"]]
                value["source"] = metadata_source(args.source)
                value["masked"] = True
    except OSError as exc:
        print(f"observation receipt: cannot read source (errno {exc.errno})", file=sys.stderr)
        return 1
    except (ValueError, OverflowError, RecursionError) as exc:
        # A malformed selector can include sensitive text in library errors.
        if getattr(args, "metadata_only", False):
            print("observation receipt: verify local source, digest and arguments", file=sys.stderr)
        else:
            print(f"observation receipt: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(value, ensure_ascii=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
