#!/usr/bin/env python3
"""Read-only local provider-log aggregation; prints metadata and numeric counters only."""
import argparse
import hashlib
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

CODEX = ("input_tokens", "cached_input_tokens", "output_tokens",
         "reasoning_output_tokens", "total_tokens")
CODEX_OPTIONAL = ("cache_write_input_tokens",)
CLAUDE = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
          "output_tokens")


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo is not None else None
    except ValueError:
        return None


def usage(value, fields, optional=()):
    # Missing is unknown, not zero; reject bools and invalid counts.
    if not isinstance(value, dict) or not all(
        type(value.get(k)) is int and value[k] >= 0 for k in fields
    ):
        return None
    out = {k: value[k] for k in fields}
    out.update({k: value[k] for k in optional if type(value.get(k)) is int and value[k] >= 0})
    return out


def in_window(t, since, until):
    return t is not None and (since is None or t >= since) and (until is None or t < until)


def summed(rows, fields, optional=()):
    if not rows:
        return None
    out = {k: sum(row[k] for row in rows) for k in fields}
    out.update({k: sum(row[k] for row in rows) if all(k in row for row in rows) else None for k in optional})
    return out


def paired(groups, fields, optional=()):
    """First/latest observed rows within scope, not equivalent jobs or model-call counts."""
    pairs = [(g[0], g[-1]) for g in groups.values() if len(g) >= 2]
    return {
        "sessions_with_pairs": len(pairs),
        "first_observed_sum": summed([a for a, _ in pairs], fields, optional),
        "latest_observed_sum": summed([b for _, b in pairs], fields, optional),
    }


def files(root, counts):
    counts["files"] = 0
    if not root.is_dir():
        return []
    try:
        paths = sorted(root.rglob("*.jsonl"))
    except OSError:
        counts["directory_errors"] += 1
        return []
    counts["files"] = len(paths)
    return paths


def rows(file, counts):
    try:
        with file.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                try:
                    r = json.loads(line)
                except ValueError:
                    counts["invalid_json"] += 1
                    continue
                if isinstance(r, dict):
                    yield r
                else:
                    counts["non_object_rows"] += 1
    except OSError:
        counts["read_errors"] += 1


def codex(root, since=None, until=None):
    counts = Counter()
    sessions = defaultdict(list)
    for file in files(root, counts):
        sid = None
        events = []
        for r in rows(file, counts):
            p = r.get("payload")
            if not isinstance(p, dict):
                continue
            if r.get("type") == "session_meta" and isinstance(p.get("id"), str):
                sid = p["id"]
            if r.get("type") != "event_msg" or p.get("type") != "token_count":
                continue
            counts["token_count_events"] += 1
            t = timestamp(r.get("timestamp"))
            if t is None:
                counts["unorderable_events"] += 1
                continue
            if not in_window(t, since, until):
                continue
            counts["events_in_window"] += 1
            info = p.get("info")
            if not isinstance(info, dict):
                counts["missing_info"] += 1
                continue
            total = usage(info.get("total_token_usage"), CODEX, CODEX_OPTIONAL)
            if total is None:
                counts["incomplete_cumulative"] += 1
                continue
            last = usage(info.get("last_token_usage"), CODEX, CODEX_OPTIONAL)
            if last is None:
                counts["incomplete_last_usage"] += 1
            if "cache_write_input_tokens" in total:
                counts["cumulative_cache_write_observed"] += 1
            if last is not None and "cache_write_input_tokens" in last:
                counts["last_cache_write_observed"] += 1
            events.append((t, total, last))
        if events:
            # A file identity is a fallback, not published or treated as a provider ID.
            key = ("id", sid) if sid else ("file", file)
            if not sid:
                counts["file_identity_fallbacks"] += 1
            sessions[key].extend(events)

    latest = None
    comparable = {}
    for key, events in sessions.items():
        # Sort timestamps; within equal timestamps preserve acquisition order.
        events.sort(key=lambda e: e[0])
        distinct = []
        for event in events:
            if distinct and distinct[-1][1] == event[1]:
                counts["repeated_cumulative_snapshots"] += 1
                # A repeated total still may have a later/more complete last-usage row.
                if event[2] is not None:
                    distinct[-1] = event
                continue
            if distinct and any(event[1][k] < distinct[-1][1][k] for k in CODEX):
                counts["decreasing_cumulative_transitions"] += 1
            distinct.append(event)
        counts["distinct_cumulative_snapshots"] += len(distinct)
        # Last-usage fields are provider-reported, not inferred from cumulative differences.
        # Do not infer model calls from token_count events.
        if len(distinct) >= 2 and distinct[0][2] is not None and distinct[-1][2] is not None:
            comparable[key] = [distinct[0][2], distinct[-1][2]]
        t, total, _ = events[-1]
        if latest is None or t > latest[0]:
            latest = (t, total)
    return {
        "root_available": root.is_dir(), "coverage": dict(counts),
        "sessions_with_usage": len(sessions),
        "latest_cumulative_snapshot": None if latest is None else {
            "timestamp_utc": latest[0].isoformat(), "usage": latest[1]},
        "paired_last_usage": paired(comparable, CODEX, CODEX_OPTIONAL),
        "model_calls": None, "subscription_allowance": None,
    }


# Only response_item schemas observed in the local Codex log. Parallel
# event_msg/CLI representations are not counted as additional calls.
TOOL_ITEMS = {
    "function_call": ("function", "request", "arguments"),
    "function_call_output": ("function", "result", "output"),
    "custom_tool_call": ("custom", "request", "input"),
    "custom_tool_call_output": ("custom", "result", "output"),
}


def fingerprint(payload, field):
    """Length and private comparison key, never the underlying content."""
    if field not in payload:
        return None
    value = payload[field]
    try:
        if isinstance(value, str):
            form, data = "text", value.encode("utf-8")
        else:
            form = "json"
            data = json.dumps(value, sort_keys=True, separators=(",", ":"),
                              ensure_ascii=True, allow_nan=False).encode("ascii")
    except (ValueError, TypeError, UnicodeError):
        return None
    return (form, len(data), hashlib.sha256(data).digest())


def codex_tools(root, since=None, until=None):
    """Audit recorded tool item identities, not inference or underlying calls."""
    counts = Counter()
    events = defaultdict(lambda: {"request": [], "result": []})
    for file in files(root, counts):
        sid, records = None, []
        for row in rows(file, counts):
            p = row.get("payload")
            if not isinstance(p, dict):
                continue
            if row.get("type") == "session_meta" and isinstance(p.get("id"), str):
                sid = p["id"]
            kind = p.get("type")
            if row.get("type") != "response_item" or not isinstance(kind, str) or kind not in TOOL_ITEMS:
                continue
            family, side, field = TOOL_ITEMS[kind]
            counts[side + "_rows"] += 1
            when, ident = timestamp(row.get("timestamp")), p.get("call_id")
            if when is None or not isinstance(ident, str) or not ident:
                counts["unorderable_or_unidentified_rows"] += 1
                continue
            fp = fingerprint(p, field)
            if side == "request":
                name = p["name"] if isinstance(p.get("name"), str) else None
                namespace = p["namespace"] if isinstance(p.get("namespace"), str) else None
                sig = (name, namespace, fp)
            else:
                sig = fp
            records.append((family, ident, side, when, sig))
        if records:
            session = ("id", sid) if sid else ("file", file)
            if not sid:
                counts["file_identity_fallbacks"] += 1
            for family, ident, side, when, sig in records:
                events[(session, family, ident)][side].append((when, sig))

    by_tool = defaultdict(Counter)
    total = Counter()
    sessions, seen_inputs, seen_pairs = set(), set(), set()
    for (session, family, _), sides in events.items():
        requests, results = sides["request"], sides["result"]
        if not requests:
            if results and in_window(min(t for t, _ in results), since, until):
                counts["orphan_result_identities_in_window"] += 1
            continue
        first = min(t for t, _ in requests)
        if not in_window(first, since, until):
            continue
        counts["request_identities_in_window"] += 1
        request_sigs = {sig for _, sig in requests}
        counts["repeated_request_rows"] += len(requests) - len(request_sigs)
        if len(request_sigs) != 1:
            counts["conflicting_request_identities"] += 1
            continue
        name, namespace, inp = next(iter(request_sigs))
        group = by_tool[(family, namespace, name)]
        sessions.add(session)
        row = Counter(calls=1)
        key = (session, family, namespace, name, inp)
        if inp is not None:
            row["calls_with_input"] += 1
            row["input_payload_bytes"] += inp[1]
            if key in seen_inputs:
                row["repeated_exact_input_calls"] += 1
            seen_inputs.add(key)
        else:
            counts["missing_input_payloads"] += 1
        out = None
        if results:
            result_sigs = {sig for _, sig in results}
            counts["repeated_result_rows"] += len(results) - len(result_sigs)
            if len(result_sigs) == 1:
                row["paired_result_identities"] += 1
                out = next(iter(result_sigs))
                if not in_window(min(t for t, _ in results), since, until):
                    counts["paired_results_outside_window"] += 1
            else:
                counts["conflicting_result_identities"] += 1
        else:
            counts["missing_result_identities"] += 1
        if out is not None:
            row["calls_with_output"] += 1
            row["output_payload_bytes"] += out[1]
            group["largest_output_payload_bytes"] = max(group["largest_output_payload_bytes"], out[1])
            total["largest_output_payload_bytes"] = max(total["largest_output_payload_bytes"], out[1])
            if inp is not None:
                pair = (key, out)
                if pair in seen_pairs:
                    row["repeated_exact_input_output_calls"] += 1
                seen_pairs.add(pair)
        elif results and len(result_sigs) == 1:
            counts["missing_output_payloads"] += 1
        group.update(row)
        total.update(row)

    def metrics(c):
        return {
            "calls": c["calls"],
            "calls_with_input": c["calls_with_input"],
            "input_payload_bytes": c["input_payload_bytes"] if c["calls_with_input"] else None,
            "paired_result_identities": c["paired_result_identities"],
            "calls_with_output": c["calls_with_output"],
            "output_payload_bytes": c["output_payload_bytes"] if c["calls_with_output"] else None,
            "largest_output_payload_bytes": c["largest_output_payload_bytes"] if c["calls_with_output"] else None,
            "repeated_exact_input_calls": c["repeated_exact_input_calls"],
            "repeated_exact_input_output_calls": c["repeated_exact_input_output_calls"],
        }

    tool_rows = [
        {"family": family, "namespace": namespace, "name": name, **metrics(c)}
        for (family, namespace, name), c in by_tool.items()
    ]
    tool_rows.sort(key=lambda r: (-r["calls"], r["family"], r["namespace"] or "", r["name"] or ""))
    return {
        "root_available": root.is_dir(), "coverage": dict(counts),
        "sessions_with_calls": len(sessions), "totals": metrics(total),
        "tools": tool_rows, "provider_model_calls": None,
        "underlying_tool_calls": None, "subscription_allowance": None,
    }


def claude(root, since=None, until=None):
    counts = Counter()
    messages = {}
    for file in files(root, counts):
        for r in rows(file, counts):
            a = r.get("message")
            if r.get("type") != "assistant" or not isinstance(a, dict):
                continue
            if a.get("model") == "<synthetic>":
                counts["synthetic_rows"] += 1
                continue
            if not isinstance(a.get("usage"), dict):
                continue
            counts["usage_rows"] += 1
            ident, t = a.get("id"), timestamp(r.get("timestamp"))
            if not isinstance(ident, str) or not ident or t is None:
                counts["unorderable_or_unidentified_rows"] += 1
                continue
            u = usage(a["usage"], CLAUDE)
            session = r.get("sessionId")
            fallback = not isinstance(session, str) or not session
            session = ("file", file) if fallback else ("id", session)
            record = (t, u, bool(a.get("stop_reason")), session, fallback)
            if ident in messages:
                counts["repeated_message_rows"] += 1
                if t < messages[ident][0]:
                    continue
            # Choose latest row, even if incomplete; do not substitute an earlier total.
            messages[ident] = record

    completed = []
    groups = defaultdict(list)
    ordered = sorted(messages.values(), key=lambda e: e[0])
    for t, u, final, session, fallback in ordered:
        if not in_window(t, since, until):
            continue
        counts["distinct_messages_in_window"] += 1
        if u is None:
            counts["incomplete_usage_messages"] += 1
            continue
        if not final:
            counts["provisional_messages"] += 1
            continue
        if fallback:
            counts["file_identity_fallback_messages"] += 1
        completed.append(u)
        groups[session].append(u)
    return {
        "root_available": root.is_dir(), "coverage": dict(counts),
        "completed_messages": len(completed),
        "completed_usage_totals": summed(completed, CLAUDE),
        "sessions_with_completed_usage": len(groups),
        "paired_completed_messages": paired(groups, CLAUDE),
        "model_calls": None, "subscription_allowance": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-root", type=Path, default=Path.home()/".codex/sessions")
    parser.add_argument("--claude-root", type=Path, default=Path.home()/".claude/projects")
    parser.add_argument("--codex-tools", action="store_true",
                        help="audit Codex tool records only; do not read Claude logs")
    parser.add_argument("--since", help="inclusive timestamp with timezone")
    parser.add_argument("--until", help="exclusive timestamp with timezone")
    args = parser.parse_args()
    since, until = timestamp(args.since), timestamp(args.until)
    if (args.since is not None and since is None) or (args.until is not None and until is None):
        parser.error("timestamps must include a timezone")
    if since is not None and until is not None and until <= since:
        parser.error("until must be later than since")
    report = {"scope": {"since_utc": since.isoformat() if since else None,
                        "until_utc": until.isoformat() if until else None}}
    if args.codex_tools:
        report["codex_tools"] = codex_tools(args.codex_root, since, until)
    else:
        report["codex"] = codex(args.codex_root, since, until)
        report["claude"] = claude(args.claude_root, since, until)
    print(json.dumps(report, separators=(",", ":"), sort_keys=True))


if __name__ == "__main__":
    main()
