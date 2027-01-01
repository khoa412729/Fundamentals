"""Optional read-only receipt and exact retrieval for an existing authorized log.

No archiving, transcript edits, subprocess execution, indexing service or policy.
The caller retains the original artifact and provides its logical source label.
"""
import argparse
import base64
from collections import Counter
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


EVIDENCE = ("pr", "github", "sharing", "defender")
GAPS = ("denied", "missing_page", "rotated", "missing_id", "unknown_clock", "source_lost")


def _unique(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("duplicate field")
    return row


def _require(valid):
    if not valid:
        raise ValueError("invalid projection")


def _id(value):
    return type(value) is int and value > 0


def _clock(raw):
    from datetime import datetime, timezone
    if isinstance(raw, str):
        try:
            # Windows DateTime.ToString("o") emits seven fractional digits.
            iso = re.sub(r"(\.\d{6})\d(?=Z|[+-])", r"\1", raw)
            instant = datetime.fromisoformat(iso.removesuffix("Z") + ("+00:00" if iso.endswith("Z") else ""))
            if instant.utcoffset() is not None:
                return instant.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            pass
    return None


def _incident(row):
    # Use the adapter's incident() projection. A stage list is a local observation only.
    _require(row["status"] == "LOCAL_EVIDENCE")
    _require(set(row) <= {"identity", "events", "number", "status"})
    identity, stages, number = row["identity"], row["events"], row.get("number")
    _require(set(identity) == {"job", "source", "target", "payload", "recipient", "account",
                               "destination", "visibility"})
    for field in ("job", "payload", "recipient", "account", "destination"):
        _require(re.fullmatch("[0-9a-f]{64}", identity[field]))
    for field in ("source", "target"):
        _require(re.fullmatch("[0-9a-f]{40}", identity[field]))
    _require(identity["visibility"] in ("private", "public") and identity["source"] != identity["target"])
    full = ["observed", "selected", "attempted", "sent", "committed"]
    # Cancellation wins the same claim as attempted. Missing creation ACK can precede readback.
    valid = [full[:n] for n in range(1, 6)] + [full[:n] + ["revoked"] for n in range(3)]
    _require(stages in valid or stages == full[:3] + ["committed"])
    _require(_id(number) if stages[-1] in ("sent", "committed") else "number" not in row)
    return identity, stages, number


def _github(row):
    # Only compare the projected PR number, both repository IDs and source/target commits.
    _require(set(row) == {"head", "base", "number"})
    head, base = row["head"], row["base"]
    _require(all(set(r) == {"sha", "repo"} and set(r["repo"]) == {"id"} for r in (head, base)))
    _require(_id(row["number"]) and _id(head["repo"]["id"]) and _id(base["repo"]["id"]))
    _require(all(re.fullmatch("[0-9a-f]{40}", item["sha"]) for item in (head, base)))
    return (row["number"], head["sha"], base["sha"],
            digest(str(head["repo"]["id"]).encode()), digest(str(base["repo"]["id"]).encode()))


def _sharing(row):
    # Read access_receipt.sharing output. Never infer named-user changes from role counts.
    _require(row["kind"] == "sharing" and isinstance(row["scope"], str) and row["scope"])
    _require(type(row["complete"]) is bool)
    writers, partial_writers = {}, set()
    for key, item in row["items"].items():
        roles = item["roles"]
        _require(all(type(v) is int and v >= 0 for v in roles.values()))
        _require(item["status"] in ("reported_unshared", "observed", "unknown"))
        counts = (roles.get("anyone/writer", 0), roles.get("domain/writer", 0))
        # Unknown visibility still establishes item presence. Keep positive
        # sightings, but never use an incomplete count as a comparison base.
        writers[key] = counts if item["status"] != "unknown" else None
        if writers[key] is None and any(counts):
            partial_writers.add(key)
    return row["scope"], row["complete"], writers, partial_writers, _clock(row.get("reviewed_at"))


def _defender(rows):
    # Oldest first in one Operational channel. A gap can also be caused by filtering.
    _require(isinstance(rows, list))
    events = []
    for event in rows:
        _require(set(event) <= {"ProviderName", "Id", "RecordId", "TimeCreated"})
        _require(event["ProviderName"] == "Microsoft-Windows-Windows Defender")
        if not _id(event.get("Id")) or not _id(event.get("RecordId")):
            events.append(None)
            continue
        events.append((event["RecordId"], event["Id"], _clock(event.get("TimeCreated"))))
    return events


def correlate(artifacts, gaps=()):
    """One task, one sharing scope, one Defender channel. Never dispatch or retry."""
    decoders = dict(pr=_incident, github=_github, sharing=_sharing, defender=_defender)
    _require(artifacts or gaps)
    missing, signals, counts = Counter(), Counter(), Counter()
    for kind, reason in gaps:
        _require(kind in EVIDENCE and reason in GAPS)
        missing[kind + "_" + reason] += 1
    observations, receipts, providers, grants, events = [], [], set(), [], []
    buckets = {"pr": receipts, "sharing": grants}
    for kind, path, expected in artifacts:
        _require(kind in EVIDENCE)
        index = len(observations) + 1
        item = {"source": kind, "index": index}
        observations.append(item)
        try:
            path = Path(path)
            if not re.fullmatch("[a-fA-F0-9]{64}", expected):
                item["status"] = "unanchored"
            elif path.is_symlink() or not path.is_file():
                item["status"] = "unavailable"
            else:
                raw = path.read_bytes()
                if digest(raw) != expected.lower():
                    item["status"] = "digest_mismatch"
                else:
                    record = decoders[kind](json.loads(raw, object_pairs_hook=_unique))
                    if kind == "github":
                        providers.add(record)
                    elif kind == "defender":
                        if None in record:
                            missing["defender_missing_id"] += record.count(None)
                        events.extend(event for event in record if event is not None)
                        item["records"] = len(record)
                        if not record:
                            missing["defender_empty"] += 1
                    else:
                        buckets[kind].append(record)
                        if kind == "pr":
                            item["last_stage"] = record[1][-1]
                    item["status"] = "pin_matched"
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            item["status"] = "invalid_projection"
        except OSError:
            item["status"] = "unavailable"
        if item["status"] != "pin_matched":
            missing[kind + "_" + item["status"]] += 1

    stages, number, identity = [], None, None
    for current, steps, reference in receipts:
        if identity is not None:
            if current != identity or (number is not None and number != reference):
                signals["pr_identity_changed"] += 1
                continue
            if steps[:len(stages)] != stages:
                missing["pr_stage_conflict"] += 1
                continue
            if steps == stages:
                counts["pr_repeated_snapshot"] += 1
        identity, stages, number = current, steps, reference
    match = "unknown"
    if identity and providers:
        target = (identity["source"], identity["target"], identity["recipient"], identity["recipient"])
        matches = [ref for ref, *fields in providers if tuple(fields) == target and (not number or ref == number)]
        if len(providers) != 1 or not matches or "attempted" not in stages:
            signals["pr_provider_disagreement"] += 1
            match = "conflict"
        else:
            match = "metadata_only" if number else "candidate_without_local_id"
    if "attempted" in stages and "sent" not in stages:
        missing["pr_creation_ack_missing"] += 1
    if providers and not identity:
        missing["pr_local_identity_missing"] += 1
    if "attempted" in stages and not providers:
        missing["github_readback_missing"] += 1

    disposition = "unobserved"
    if identity or providers or any(k.startswith(("pr_", "github_")) for k in missing):
        disposition = "reconcile"
        if not any(k.startswith(("pr_", "github_")) for k in missing | signals):
            if "revoked" in stages:
                disposition = "locally_revoked"
            elif "committed" in stages and match == "metadata_only":
                disposition = "local_readback_with_matching_metadata"

    prior, cohort, prior_clock = None, None, None
    partial_sightings = set()
    for scope, complete, writers, partial_writers, instant in grants:
        if cohort is not None and scope != cohort:
            missing["sharing_scope_changed"] += 1
            continue
        if not complete or None in writers.values():
            missing["sharing_partial"] += 1
        partial_sightings.update(partial_writers)
        if instant is None:
            missing["sharing_clock_unknown"] += 1
        elif prior_clock and instant < prior_clock:
            missing["sharing_clock_reversed"] += 1
        if prior is not None:
            for key in writers.keys() & prior.keys():
                if writers[key] is None or prior[key] is None:
                    continue
                if any(new > old for new, old in zip(writers[key], prior[key])):
                    signals["broad_writer_increase"] += 1
            counts["newly_seen_broad_writers"] += sum(
                any(writers[k]) for k in writers.keys() - prior.keys() if writers[k] is not None)
            counts["items_no_longer_observed"] += len(prior.keys() - writers.keys())
        cohort, prior, prior_clock = scope, writers, instant or prior_clock
    if partial_sightings:
        signals["partial_writer_observed"] = len(partial_sightings)

    seen, record_ids, last, previous_time = set(), set(), None, None
    for record_id, code, instant in events:
        if (record_id, code, instant) in seen:
            counts["duplicate_records"] += 1
            continue
        if record_id in record_ids:
            missing["defender_id_conflict"] += 1
        if last is not None and last + 1 != record_id:
            missing["defender_gap" if record_id > last else "defender_reset_or_reordered"] += 1
        if instant is None:
            missing["defender_clock_unknown"] += 1
        elif previous_time and instant < previous_time:
            missing["defender_clock_reversed"] += 1
        record_ids.add(record_id)
        seen.add((record_id, code, instant))
        last, previous_time = record_id, instant or previous_time
        if code in (1116, 5001):
            signals["threat_reported" if code == 1116 else "real_time_disabled"] += 1
        else:
            counts[{1117: "action_recorded", 5000: "real_time_enabled", 5007: "configuration_changed",
                    1000: "scan_started", 1001: "scan_finished"}.get(code, "other_events")] += 1

    return dict(observations=observations, counts=counts, review=signals, gaps=missing,
                pr_stages=stages, provider_match=match, pr_disposition=disposition, order="caller_supplied",
                clock_trust="unverified", source_authenticity="unverified", actions_taken=0)


def _pinned_json(artifact):
    path, expected = artifact
    path = Path(path)
    _require(not path.is_symlink() and path.is_file())
    data = path.read_bytes()
    _require(digest(data) == expected)
    value = json.loads(data, object_pairs_hook=_unique)
    _require(type(value) is dict)
    return value


def route_receipt(run, jobs, *, repository, workflow, event, branch, revision,
                  run_id, attempt, required, device=None, observation=None):
    """Match independent records, never infer installation from CI or vice versa."""
    _require(all(_id(n) for n in [repository, run_id, attempt]))
    _require(re.fullmatch("[0-9a-f]{40}", revision))
    _require(required and all(required) and len(required) == len(set(required)))
    _require((device is None) == (observation is None))
    result = {"ci": "unverified", "device_record": "absent", "grantsAuthority": False}
    try:
        r, page = _pinned_json(run), _pinned_json(jobs)
        for field in ("repository", "head_repository"):
            _require(_id(r[field]["id"]) and r[field]["id"] == repository)
        _require(_id(r["id"]) and r["id"] == run_id and r["path"] == workflow)
        _require(r["event"] == event and r["head_branch"] == branch)
        rows = page["jobs"]
        _require(type(rows) is list and _id(page["total_count"]))
        _require(len(rows) == page["total_count"] == len(required))
        _require(len({j["id"] for j in rows if _id(j["id"])}) == len(rows))
        _require({j["name"] for j in rows} == set(required))
        for j in rows:
            _require(_id(j["run_id"]) and j["run_id"] == run_id)
            _require(type(j["steps"]) is list and j["steps"])
            for step in j["steps"]:
                _require(step["status"] == "completed" and step["conclusion"] == "success")
        for row in [r] + rows:
            _require(row["head_sha"] == revision and _id(row["run_attempt"]))
            _require(row["run_attempt"] == attempt and row["status"] == "completed")
            _require(row["conclusion"] == "success")
        result["ci"] = "matched"
    except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError):
        pass
    if device is not None:
        result["device_record"] = "unverified"
        try:
            record = _pinned_json(observation)
            _require(device and record["device"] == device and record["revision"] == revision)
            _require(_id(record["repository"]) and record["repository"] == repository)
            result["device_record"] = "matched"
        except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError):
            pass
    return result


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
    route = sub.add_parser("route", help="compare independently pinned Actions and optional device records",
        description="""Read GitHub Actions run JSON and the complete jobs response for that attempt.
        Supply the exact expected job names for the reviewed workflow. Missing pages, steps with
        non-success conclusions and partial reruns require inspection. For a device record include
        repository (numeric ID), revision (full commit) and device (private alias) alongside the
        original observations. A match identifies a record only. Inspect its scope, age and outcome
        separately. Keep evidence and pins independent. No provider calls or payload output.""")
    for key in ("run", "jobs", "observation"):
        route.add_argument("--" + key, nargs=2, metavar=("FILE", "SHA256"), required=key != "observation")
    for key in ("repository", "run-id", "attempt"):
        route.add_argument("--" + key, type=int, required=True)
    for key in ("workflow", "branch", "revision"):
        route.add_argument("--" + key, required=True)
    route.add_argument("--event", choices=("push", "pull_request"), required=True)
    route.add_argument("--job", action="append", dest="required", required=True)
    route.add_argument("--device")
    route.set_defaults(metadata_only=True)
    incident = sub.add_parser(
        "correlate", help="redacted review of pinned event and receipt projections",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="""Read explicit local JSON inputs oldest first. Use one PR job, one sharing
scope and one Defender Operational channel per invocation. Supply SHA-256
values retained separately from the projections. A dash marks a missing
anchor. Keep paths and pins private. The report indexes inputs from 1.
Pin checks compare bytes only. A gap is never evidence of non-delivery.

  correlate --artifact pr local.json SHA256 --artifact github remote.json SHA256
  correlate --artifact sharing before.json SHA256 --artifact sharing after.json SHA256
  correlate --artifact defender events.json SHA256 --gap defender rotated

pr        incident(directory,taskId) from github-disclosure.mjs, serialized
          locally. Revocation and committed stages describe local evidence.
github    JSON projection of a separately authorized GET of the PR retaining
          only number, head.sha, head.repo.id, base.sha and base.repo.id in
          their original nesting. No title, body or account. Use the original
          adapter's reconcile for actor, refs and payload. Do not replay.
sharing   Private sharing output of access_receipt.py with stable aliases.
          Compare visible counts only. partial_writer_observed counts unique
          items with a broad writer visible despite incomplete role data.
          A sighting establishes neither a new grant nor a named identity.
defender  JSON array from Microsoft-Windows-Windows Defender/Operational,
          oldest first. Keep only ProviderName, RecordId, Id, TimeCreated
          (ISO 8601 with UTC offset). Filtering can produce record gaps.
          1116 and 5001 are review signals. 1117 records an action, without
          proving remediation. 5007 is a configuration observation.

Check gaps and each observation before relying on the summary. A successful
invocation means the review ran. No provider, retry or containment action.""")
    incident.add_argument("--artifact", nargs=3, metavar=("KIND", "PATH", "SHA256"),
                          action="append", default=[], help="pr, github, defender or sharing, oldest first")
    incident.add_argument("--gap", nargs=2, metavar=("KIND", "REASON"), action="append", default=[],
                          help="known missing evidence: " + ", ".join(GAPS))
    incident.set_defaults(metadata_only=True)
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
        if args.operation == "route":
            value = route_receipt(**{k: v for k, v in vars(args).items()
                                     if k not in ("metadata_only", "operation")})
        elif args.operation == "correlate":
            value = correlate(args.artifact, args.gap)
        elif args.operation == "handoff":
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
