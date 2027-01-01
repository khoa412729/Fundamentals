#!/usr/bin/env python3
"""Read-only local provider-log aggregation; prints metadata and numeric counters only."""
import argparse
from bisect import bisect_right
import hashlib
import heapq
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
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
    out.update({k: sum(row[k] for row in rows) if all(type(row.get(k)) is int for row in rows) else None for k in optional})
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


def _counter_delta(before, after):
    if before is None or after is None:
        return None
    out = {k: after[k] - before[k] for k in CODEX}
    if any(v < 0 for v in out.values()):
        return None
    if out["cached_input_tokens"] > out["input_tokens"] or out["reasoning_output_tokens"] > out["output_tokens"]:
        return None
    for k in CODEX_OPTIONAL:
        if k in before and k in after:
            if after[k] < before[k]:
                return None
            out[k] = after[k] - before[k]
    return out


def _same_required(a, b):
    return a is not None and b is not None and all(a[k] == b[k] for k in CODEX)


def _record_turn_tool(active, payload):
    kind = payload.get("type")
    if not isinstance(kind, str) or kind not in TOOL_ITEMS:
        return
    family, side, field = TOOL_ITEMS[kind]
    ident = payload.get("call_id")
    value = fingerprint(payload, field)
    if not isinstance(ident, str) or not ident or value is None:
        active["tool_issue"] = True
        return
    pair = active["tools"].setdefault((family, ident), {})
    signature = (value, payload.get("name"), payload.get("namespace"))
    if side in pair and pair[side] != signature:
        active["tool_issue"] = True
    if side == "result" and "request" not in pair:
        active["tool_issue"] = True
    pair[side] = signature


def _tool_totals(active):
    pairs = active["tools"].values()
    if active["tool_issue"] or any(len(pair) != 2 for pair in pairs):
        return None
    return {"calls": len(pairs),
            "input_payload_bytes": sum(pair["request"][0][1] for pair in pairs),
            "output_payload_bytes": sum(pair["result"][0][1] for pair in pairs)}


def _compact_usage(active, sid, ordinary):
    """Reconcile separate compaction responses without changing the turn delta."""
    markers = active["markers"]
    if (not markers or not sid or ordinary is None or not (active["snapshots"] or active["repeated"])
            or active["issues"] - {"no_distinct_usage_snapshot"}):
        return None
    # A compacted row embeds a copy of the preceding native response record.
    # Count only the standalone record, checking identity and both counter streams.
    compact, other = [], Counter()
    seen = set()
    previous = active["prior_response_total"]
    for i, item in enumerate(active["responses"]):
        key = item.get("response_id")
        if (not isinstance(key, str) or not key or key in seen
                or item.get("thread_id") != sid or item.get("session_id") != sid
                or item.get("turn_id") != active["id"] or item.get("root_turn_id") != active["id"]):
            return None
        seen.add(key)
        part = usage(item.get("usage"), CODEX)
        total = usage(item.get("thread_token_usage"), CODEX)
        if previous is None and active["ordinal"] == 1 and i == 0:
            previous = dict.fromkeys(CODEX, 0)
        if not _same_required(part, _counter_delta(previous, total)):
            return None
        previous = total
        if i in markers:
            if markers[i] != key:
                return None
            compact.append(part)
        else:
            other.update(part)
    if len(compact) != len(markers) or any(other[k] != ordinary[k] for k in CODEX):
        return None
    result = summed(compact, CODEX)
    result["noncached_input_tokens"] = result["input_tokens"] - result["cached_input_tokens"]
    return result


def _limit_window(limits, end):
    """Report one exhausted Codex window only when the reset is still prospective."""
    if not isinstance(limits, dict) or limits.get("limit_id") != "codex":
        return {}
    full = [w for w in (limits.get("primary"), limits.get("secondary"))
            if isinstance(w, dict) and w.get("used_percent") == 100]
    if len(full) != 1:
        return {}
    minutes, reset = full[0].get("window_minutes"), full[0].get("resets_at")
    if type(minutes) is not int or minutes <= 0 or type(reset) is not int:
        return {}
    try:
        remaining = datetime.fromtimestamp(reset, timezone.utc) - end
    except (ValueError, OSError, OverflowError):
        return {}
    if not 0 <= remaining.total_seconds() <= 60 * minutes:
        return {}
    return {"window_minutes": minutes, "reported_reset_in_ms": remaining // timedelta(milliseconds=1)}


def _turn_file(file, counts, encoder=None, profile=False, since=None, until=None):
    """Optionally measure visible final text without exporting it. Unkeyed snapshots are
    associated only with a single open turn and a reconciled cumulative chain."""
    sid, latest, active, records = None, None, None, []
    ordinal, last_time = 0, None
    compactions = 0
    previous_end = previous_sample_marker = response_total = None
    pending_limit = None
    tool_owners = {}
    for row in rows(file, counts):
        p = row.get("payload")
        if not isinstance(p, dict):
            continue
        typ = p.get("type") if row.get("type") == "event_msg" else row.get("type")
        if typ == "session_meta":
            identity = p.get("id")
            if isinstance(identity, str) and identity:
                if sid is not None and identity != sid:
                    counts["conflicting_session_identity"] += 1
                sid = identity
            continue
        if profile:
            if row.get("type") == "token_usage_record":
                response_total = usage(p.get("thread_token_usage"), CODEX)
                if active is not None:
                    active["responses"].append(p)
            if row.get("type") == "compacted":
                compactions += 1
                if active is not None:
                    i = len(active["responses"]) - 1
                    matched = (i >= 0 and i not in active["markers"]
                               and p.get("latest_token_usage_record") == active["responses"][i])
                    active["markers"][i] = p.get("compaction_response_id") if matched else None
            if active is not None and typ == "response_item":
                _record_turn_tool(active, p)
        if (encoder is not None and active is not None and typ == "response_item"
                and p.get("type") == "message" and p.get("role") == "assistant"
                and p.get("phase") == "final_answer"):
            parts = p.get("content")
            if (isinstance(parts, list) and parts and all(
                    isinstance(x, dict) and x.get("type") == "output_text"
                    and isinstance(x.get("text"), str) for x in parts)):
                active["answers"].add("".join(x["text"] for x in parts))
        if typ not in ("task_started", "turn_context", "token_count", "task_complete", "turn_aborted"):
            continue
        t = timestamp(row.get("timestamp"))
        bad_time = t is None or (last_time is not None and t < last_time)
        if t is not None:
            last_time = max(last_time, t) if last_time is not None else t
        if typ == "task_started":
            ordinal += 1
            overlap = active is not None
            if overlap:
                counts["overlapping_or_incomplete_turns"] += 1
            ident = p.get("turn_id")
            active = {"id": ident, "ordinal": ordinal, "start": t, "baseline": latest,
                      "cursor": latest, "origin": "observed_prior_cumulative" if latest is not None else None,
                      "context": None, "snapshots": 0, "repeated": 0, "optional": True,
                      "answers": set(), "issues": set()}
            if profile:
                active.update(tools={}, tool_issue=False, samples=[], start_markers=compactions,
                              prior_response_total=response_total, responses=[], markers={})
            if overlap:
                active["issues"].add("overlapping_turn")
            if not isinstance(ident, str) or not ident or bad_time:
                active["issues"].add("invalid_start_boundary")
            if p.get("root_turn_id") not in (None, ident):
                active["issues"].add("nested_or_unattributed_turn")
            if pending_limit is not None:
                # Observe the first subsequent start even if it never terminates.
                # Do not bridge invalid boundaries or disclose a start beyond --until.
                if (not active["issues"] and previous_end is not None and t >= previous_end
                        and in_window(t, since, until)):
                    pending_limit["next_start_gap_ms"] = (t - previous_end) // timedelta(milliseconds=1)
                pending_limit = None
            continue
        if typ == "token_count":
            if profile and active is not None:
                # An independent meter may follow the last Codex snapshot.
                meter = p.get("rate_limits")
                if isinstance(meter, dict) and meter.get("limit_id") == "codex":
                    active["limits"] = None if bad_time else meter
            info = p.get("info")
            info = info if isinstance(info, dict) else {}
            total = usage(info.get("total_token_usage"), CODEX, CODEX_OPTIONAL)
            last = usage(info.get("last_token_usage"), CODEX, CODEX_OPTIONAL)
            if total is not None and (total["cached_input_tokens"] > total["input_tokens"]
                                     or total["reasoning_output_tokens"] > total["output_tokens"]):
                total = None
            if active is not None:
                if bad_time:
                    active["issues"].add("unorderable_snapshot")
                if total is None:
                    active["issues"].add("missing_or_invalid_cumulative")
                    latest = None
                    continue
                if active["cursor"] is None:
                    # No earlier counter is observed. Infer a zero-compatible
                    # baseline only if the first cumulative matches last usage.
                    if _same_required(total, last):
                        zero = {k: 0 for k in CODEX}
                        for k in CODEX_OPTIONAL:
                            if k in total and last is not None and last.get(k) == total[k]:
                                zero[k] = 0
                        active["baseline"] = active["cursor"] = zero
                        active["origin"] = "inferred_zero_from_first_snapshot"
                    else:
                        active["issues"].add("unknown_baseline")
                if any(k not in total or last is None or k not in last for k in CODEX_OPTIONAL):
                    active["optional"] = False
                delta = _counter_delta(active["cursor"], total)
                if delta is None:
                    active["issues"].add("decrease_or_unreconciled_delta")
                elif all(delta[k] == 0 for k in CODEX) and all(delta.get(k, 0) == 0 for k in CODEX_OPTIONAL):
                    active["repeated"] += 1
                else:
                    active["snapshots"] += 1
                    if profile:
                        active["samples"].append({
                            "compacted_rows_before": compactions,
                            "input_tokens": delta["input_tokens"],
                            "cached_input_tokens": delta["cached_input_tokens"],
                            "noncached_input_tokens": delta["input_tokens"] - delta["cached_input_tokens"]})
                    if not _same_required(delta, last):
                        active["issues"].add("delta_last_usage_mismatch")
                    for k in CODEX_OPTIONAL:
                        if k not in delta or last is None or k not in last:
                            active["optional"] = False
                        elif delta[k] != last[k]:
                            active["issues"].add("optional_delta_mismatch")
                active["cursor"] = total
            # Do not let an unkeyed snapshot with unknown time become a
            # trustworthy baseline for a later turn.
            latest = total if not bad_time else None
            continue
        if active is None:
            if typ in ("task_complete", "turn_aborted"):
                counts["unmatched_terminal_boundaries"] += 1
                previous_end = pending_limit = None
            continue
        if typ == "turn_context":
            if p.get("turn_id") != active["id"] or bad_time:
                active["issues"].add("context_boundary_mismatch")
            ctx = tuple(p.get(k) if isinstance(p.get(k), str) else None for k in ("model", "effort"))
            if active["context"] is not None and active["context"] != ctx:
                active["issues"].add("context_changed")
            active["context"] = ctx
            continue
        if typ in ("task_complete", "turn_aborted"):
            if p.get("turn_id") != active["id"] or bad_time:
                active["issues"].add("invalid_terminal_boundary")
            if p.get("root_turn_id") not in (None, active["id"]):
                active["issues"].add("nested_or_unattributed_turn")
            if active["context"] is None:
                active["issues"].add("missing_turn_context")
            if not active["snapshots"]:
                active["issues"].add("no_distinct_usage_snapshot")
            delta = _counter_delta(active["baseline"], active["cursor"])
            if profile:
                compact_usage = _compact_usage(active, sid, delta)
            if delta is None:
                active["issues"].add("unreconciled_turn_total")
            if active["issues"]:
                delta = None
            elif delta is not None:
                delta["noncached_input_tokens"] = delta["input_tokens"] - delta["cached_input_tokens"]
                for k in CODEX_OPTIONAL:
                    if not active["optional"] or k not in delta:
                        delta[k] = None
            ctx = active["context"] or (None, None)
            duration = p.get("duration_ms")
            records.append({"turn_ordinal": active["ordinal"],
                            "start_utc": active["start"].isoformat() if active["start"] else None,
                            "end_utc": t.isoformat() if t else None,
                            "model": ctx[0], "effort": ctx[1],
                            "terminal": "aborted" if typ == "turn_aborted" else
                            "error_reported" if p.get("error") else "completed",
                            "reported_duration_ms": duration if type(duration) is int and duration >= 0 else None,
                            "baseline_origin": active["origin"],
                            "distinct_usage_snapshots": active["snapshots"],
                            "repeated_snapshots": active["repeated"],
                            "issues": sorted(active["issues"]), "usage_delta": delta})
            if profile:
                record = records[-1]
                # Measure adjacent recorded boundaries before filtering the window.
                # A time interval alone cannot establish whether a cache expired.
                boundary_errors = {"invalid_start_boundary", "invalid_terminal_boundary",
                                   "overlapping_turn", "nested_or_unattributed_turn",
                                   "context_boundary_mismatch", "missing_turn_context"}
                trusted = not active["issues"].intersection(boundary_errors)
                record["previous_turn_gap_ms"] = None
                if trusted and previous_end is not None and active["start"] >= previous_end:
                    record["previous_turn_gap_ms"] = (active["start"] - previous_end) // timedelta(milliseconds=1)
                previous_end = t if trusted else None
                error = p.get("error")
                if (trusted and typ == "task_complete" and isinstance(error, dict)
                        and error.get("codex_error_info") == "usage_limit_exceeded"):
                    pending_limit = {"next_start_gap_ms": None, **_limit_window(active.get("limits"), t)}
                    record["usage_limit"] = pending_limit
                record["input_samples"] = active["samples"] if delta is not None else None
                # Compare adjacent turns, including a predecessor outside the window.
                # A standalone marker with no usage sample cannot stand in for an input.
                samples = record["input_samples"]
                record["entry_crosses_compaction"] = None
                if samples and previous_sample_marker is not None and record["previous_turn_gap_ms"] is not None:
                    record["entry_crosses_compaction"] = (
                        samples[0]["compacted_rows_before"] != previous_sample_marker)
                previous_sample_marker = samples[-1]["compacted_rows_before"] if samples else None
                record["compacted_rows_at_start"] = active["start_markers"]
                record["compacted_rows_at_end"] = compactions
                record["compaction_usage"] = compact_usage
                uncertain = active["issues"] - {"no_distinct_usage_snapshot", "unreconciled_turn_total"}
                record["tool_totals"] = None if uncertain else _tool_totals(active)
                for key in active["tools"]:
                    previous = tool_owners.setdefault(key, record)
                    if previous is not record:
                        previous["tool_totals"] = record["tool_totals"] = None
            if encoder is not None and in_window(t, since, until):
                answers = active["answers"]
                if isinstance(p.get("last_agent_message"), str) and p["last_agent_message"]:
                    answers.add(p["last_agent_message"])
                answer = next(iter(answers)) if len(answers) == 1 else None
                if records[-1]["terminal"] != "completed" or active["issues"] & {
                        "invalid_terminal_boundary", "invalid_start_boundary",
                        "overlapping_turn", "nested_or_unattributed_turn", "context_boundary_mismatch"}:
                    answer = None
                records[-1].update(
                    final_answer_tokens=len(encoder.encode_ordinary(answer)) if answer else None,
                    final_answer_chars=len(answer) if answer else None)
            active = None
    if active is not None:
        counts["unterminated_turns"] += 1
    return sid, records


def codex_turns(root, since=None, until=None, encoder=None, profile=False):
    """Optional turn-boundary audit, not a provider bill or proof of task success.
    A selected completion window still reads earlier metadata for its baseline.
    Duplicate session files and ambiguous/invalid boundaries fail open to unknown."""
    counts = Counter()
    candidates, identities = [], Counter()
    for ordinal, file in enumerate(files(root, counts), 1):
        local = Counter()
        sid, records = _turn_file(file, local, encoder, profile, since, until)
        counts.update(local)
        if sid is not None:
            identities[sid] += 1
        untrusted = any(local[k] for k in ("invalid_json", "read_errors", "non_object_rows",
                                           "conflicting_session_identity"))
        candidates.append((ordinal, sid, records, untrusted))
    selected = []
    for session_ordinal, sid, records, untrusted in candidates:
        if sid is None or identities[sid] != 1 or untrusted:
            counts["files_excluded_untrusted_or_duplicate_session"] += 1
            continue
        for record in records:
            if in_window(timestamp(record["end_utc"]), since, until):
                selected.append({"session_ordinal": session_ordinal, **record})
    exact = [r["usage_delta"] for r in selected if r["usage_delta"] is not None]
    totals = summed(exact, CODEX, CODEX_OPTIONAL)
    if totals is not None:
        totals["noncached_input_tokens"] = totals["input_tokens"] - totals["cached_input_tokens"]
    return {"root_available": root.is_dir(), "coverage": dict(counts),
            "terminal_turns_in_window": len(selected), "reconciled_turns": len(exact),
            "unreconciled_turns": len(selected) - len(exact),
            "reconciled_usage_sum": totals, "turns": selected,
            "model_calls": None, "subscription_allowance": None}


INPUT_FIELDS = ("input_tokens", "cached_input_tokens", "noncached_input_tokens")


def _cache_comparisons(records, gap_seconds):
    """Pair only consecutive reconciled samples around a single in-turn marker."""
    before, after = [], []
    markers = 0
    buckets = defaultdict(list)
    for record in records:
        samples = record["input_samples"] or []
        markers += record["compacted_rows_at_end"] - record["compacted_rows_at_start"]
        for left, right in zip(samples, samples[1:]):
            if right["compacted_rows_before"] == left["compacted_rows_before"] + 1:
                before.append(left)
                after.append(right)
        gap = record["previous_turn_gap_ms"]
        if samples and gap is not None and gap_seconds:
            index = bisect_right(gap_seconds, gap // 1000)
            buckets[index, record["entry_crosses_compaction"]].append(samples[0])
    priced = [r for r in records if r["compaction_usage"] is not None]
    result = {
        "markers_with_usage": sum(r["compacted_rows_at_end"] - r["compacted_rows_at_start"]
                                  for r in priced),
        "compaction_usage_sum": summed([r["compaction_usage"] for r in priced],
                                       (*CODEX, "noncached_input_tokens")),
        "in_turn_markers": markers,
        "paired_markers": len(before),
        "before_sum": summed(before, INPUT_FIELDS),
        "after_sum": summed(after, INPUT_FIELDS),
    }
    if gap_seconds:
        # Empty ranges have no observations. Keep missing coverage distinct from zero.
        result["unbucketed_turns"] = len(records) - sum(map(len, buckets.values()))
        result["entry_by_gap"] = [
            {"entry_crosses_compaction": crossing,
             "min_seconds_inclusive": gap_seconds[i-1] if i else 0,
             "max_seconds_exclusive": gap_seconds[i] if i < len(gap_seconds) else None,
             "observations": len(entries), "first_input_sum": summed(entries, INPUT_FIELDS),
             "min_noncached": min(e["noncached_input_tokens"] for e in entries),
             "max_noncached": max(e["noncached_input_tokens"] for e in entries)}
            for (i, crossing), entries in sorted(buckets.items(), key=lambda pair: pair[0][0])]
    return result


def codex_turn_summary(root, since=None, until=None, encoder=None, profile=False, gap_seconds=()):
    """Group the existing reconciled turn records; no second log scan."""
    report = codex_turns(root, since, until, encoder, profile)
    if encoder is not None:
        report["final_answer_encoding"] = encoder.name
    groups = defaultdict(list)
    for record in report.pop("turns"):
        # Context metadata with conflicting identities is not a model attribution.
        context_invalid = {"missing_turn_context", "context_changed",
                           "context_boundary_mismatch", "invalid_start_boundary",
                           "invalid_terminal_boundary", "overlapping_turn",
                           "nested_or_unattributed_turn"}.intersection(record["issues"])
        model, effort = (None, None) if context_invalid else (record["model"], record["effort"])
        position = "first_recorded" if record["turn_ordinal"] == 1 else "later_recorded"
        groups[(model, effort, position, record["terminal"])].append(record)
    result = []
    for (model, effort, position, terminal), records in sorted(
        groups.items(), key=lambda item: tuple(v or "" for v in item[0])
    ):
        exact = [r["usage_delta"] for r in records if r["usage_delta"] is not None]
        totals = summed(exact, CODEX, CODEX_OPTIONAL)
        if totals is not None:
            totals["noncached_input_tokens"] = totals["input_tokens"] - totals["cached_input_tokens"]
        durations = [r["reported_duration_ms"] for r in records
                     if r["reported_duration_ms"] is not None]
        result.append({
            "model": model, "effort": effort, "position": position, "terminal": terminal,
            "terminal_turns": len(records), "reconciled_turns": len(exact),
            "unreconciled_turns": len(records) - len(exact),
            "reconciled_usage_sum": totals, "duration_observations": len(durations),
            "reported_duration_ms_sum": sum(durations) if durations else None,
            "baseline_origins": dict(Counter(r["baseline_origin"] or "unknown" for r in records)),
            "issues": dict(Counter(issue for r in records for issue in r["issues"])),
        })
        if encoder is not None:
            answers = [r for r in records if r["final_answer_tokens"] is not None]
            result[-1].update(answer_observations=len(answers),
                              observed_answer_sum=summed(answers, ("final_answer_tokens", "final_answer_chars")))
        if profile:
            limits = [r["usage_limit"] for r in records if "usage_limit" in r]
            if limits:
                result[-1]["usage_limit_events"] = len(limits)
                result[-1]["limits_with_next_start"] = sum(item["next_start_gap_ms"] is not None
                                                          for item in limits)
            tools = [r["tool_totals"] for r in records if r["tool_totals"] is not None]
            result[-1].update(
                cache_comparisons=_cache_comparisons(records, gap_seconds),
                tool_observations=len(tools),
                observed_tool_sum=summed(tools, ("calls", "input_payload_bytes", "output_payload_bytes")),
                turns_with_compacted_rows=sum(r["compacted_rows_at_end"] > r["compacted_rows_at_start"]
                                              for r in records))
    report["groups"] = result
    return report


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


def codex_tools(root, since=None, until=None, largest=0):
    ranked = []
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
            if largest:
                # Rank only reconciled results. Keep payloads and identifiers local.
                item = (out[1], first.isoformat(), family, namespace or "", name or "")
                if len(ranked) < largest:
                    heapq.heappush(ranked, item)
                else:
                    heapq.heappushpop(ranked, item)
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
            "output_bytes_without_largest": (
                c["output_payload_bytes"] - c["largest_output_payload_bytes"]
                if c["calls_with_output"] else None
            ),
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
        **({"largest_results": [
            {"output_payload_bytes": size, "request_utc": when, "family": family,
             "namespace": ns or None, "name": name or None}
            for size, when, family, ns, name in sorted(ranked, reverse=True)
        ]} if largest else {}),
        "sessions_with_calls": len(sessions), "totals": metrics(total),
        "tools": tool_rows, "provider_model_calls": None,
        "underlying_tool_calls": None, "subscription_allowance": None,
    }


def claude_starts(messages, first_seen, since, until):
    """First observed parent message per session, including one-message sessions."""
    first = {}
    sides = []
    counts = Counter()
    for ident, (end, u, final, session, fallback) in messages.items():
        start, side = first_seen[ident]
        if side:
            if in_window(end, since, until) and final and u is not None:
                sides.append(u)
        elif session not in first or start < first[session][0]:
            first[session] = (start, u, final, fallback)
    samples = []
    for start, u, final, fallback in sorted(first.values(), key=lambda entry: entry[0]):
        if not in_window(start, since, until):
            continue
        if fallback:
            counts["file_identity_fallback"] += 1
        if u is None or not final:
            counts["unresolved_first_messages"] += 1
            continue
        logical = sum(u[k] for k in CLAUDE if k != "output_tokens")
        samples.append({"first_seen_utc": start.isoformat(), "logical_input": logical, **u})
    return {"first_observed": samples, "coverage": dict(counts),
            "sidechain_completed_messages": len(sides),
            "sidechain_usage": summed(sides, CLAUDE)}


def claude(root, since=None, until=None, *, starts=False):
    counts = Counter()
    messages = {}
    first_seen = {}
    for file in files(root, counts):
        for r in rows(file, counts):
            a = r.get("message")
            if r.get("type") != "assistant" or not isinstance(a, dict):
                continue
            if a.get("model") == "<synthetic>":
                counts["synthetic_rows"] += 1
                continue
            if not starts and not isinstance(a.get("usage"), dict):
                continue
            if isinstance(a.get("usage"), dict):
                counts["usage_rows"] += 1
            ident, t = a.get("id"), timestamp(r.get("timestamp"))
            if not isinstance(ident, str) or not ident or t is None:
                counts["unorderable_or_unidentified_rows"] += 1
                continue
            if starts:
                # Window the first appearance, never the latest streamed update.
                seen, side = first_seen.get(ident, (t, False))
                first_seen[ident] = (min(seen, t), side or r.get("isSidechain") is True
                                     or "subagents" in file.relative_to(root).parts)
            u = usage(a.get("usage"), CLAUDE)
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

    if starts:
        return {"root_available": root.is_dir(), "scan": dict(counts),
                **claude_starts(messages, first_seen, since, until),
                "model_calls": None, "subscription_allowance": None}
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--claude-starts", action="store_true",
                      help="first observed parent messages and separate Claude sidechain totals")
    mode.add_argument("--claude-only", action="store_true",
                      help="aggregate Claude messages only, without reading Codex logs")
    mode.add_argument("--codex-tools", action="store_true",
                      help="audit Codex tool records only; do not read Claude logs")
    mode.add_argument("--codex-turns", action="store_true",
                      help="reconcile Codex turn boundaries and cumulative deltas; no Claude read")
    mode.add_argument("--codex-turn-summary", action="store_true",
                      help="aggregate reconciled Codex turns by recorded model, effort, position and terminal status")
    parser.add_argument("--since", help="inclusive timestamp with timezone")
    parser.add_argument("--until", help="exclusive timestamp with timezone")
    parser.add_argument("--largest", type=int, default=0,
                        help="include N largest paired output sizes and request times with --codex-tools")
    parser.add_argument("--turn-profile", action="store_true",
                        help="include tool bytes, cache, compaction and usage-limit observations in turn reports")
    parser.add_argument("--gap-seconds", type=int, nargs="+", default=(),
                        help="increasing interval boundaries for first input in profiled turn summaries")
    parser.add_argument("--answer-tokens", action="store_true",
                        help="measure final replies with tiktoken o200k_base in turn reports")
    args = parser.parse_args()
    encoder = None
    if args.turn_profile and not (args.codex_turns or args.codex_turn_summary):
        parser.error("--turn-profile requires --codex-turns or --codex-turn-summary")
    if args.gap_seconds:
        if not (args.codex_turn_summary and args.turn_profile):
            parser.error("--gap-seconds requires --codex-turn-summary --turn-profile")
        if args.gap_seconds[0] <= 0 or args.gap_seconds != sorted(set(args.gap_seconds)):
            parser.error("--gap-seconds needs strictly increasing positive integers")
    if args.answer_tokens:
        if not (args.codex_turns or args.codex_turn_summary):
            parser.error("--answer-tokens requires --codex-turns or --codex-turn-summary")
        try:
            import tiktoken
            encoder = tiktoken.get_encoding("o200k_base")
        except (ImportError, OSError, ValueError):
            parser.error("--answer-tokens needs tiktoken and the o200k_base vocabulary")
    if args.largest < 0 or (args.largest and not args.codex_tools):
        parser.error("--largest requires --codex-tools and a nonnegative count")
    since, until = timestamp(args.since), timestamp(args.until)
    if (args.since is not None and since is None) or (args.until is not None and until is None):
        parser.error("timestamps must include a timezone")
    if since is not None and until is not None and until <= since:
        parser.error("until must be later than since")
    report = {"scope": {"since_utc": since.isoformat() if since else None,
                        "until_utc": until.isoformat() if until else None}}
    if args.claude_starts:
        report["claude_starts"] = claude(args.claude_root, since, until, starts=True)
    elif args.claude_only:
        report["claude"] = claude(args.claude_root, since, until)
    elif args.codex_tools:
        report["codex_tools"] = codex_tools(args.codex_root, since, until, args.largest)
    elif args.codex_turns:
        report["codex_turns"] = codex_turns(args.codex_root, since, until, encoder, args.turn_profile)
        if encoder is not None:
            report["codex_turns"]["final_answer_encoding"] = encoder.name
    elif args.codex_turn_summary:
        report["codex_turn_summary"] = codex_turn_summary(
            args.codex_root, since, until, encoder, args.turn_profile, args.gap_seconds)
    else:
        report["codex"] = codex(args.codex_root, since, until)
        report["claude"] = claude(args.claude_root, since, until)
    print(json.dumps(report, separators=(",", ":"), sort_keys=True))


if __name__ == "__main__":
    main()
