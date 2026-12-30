"""UE-06. Private, on-demand Codex evidence. All intervals are [since, until)."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


def instant(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("include timezone")
    return t.astimezone(timezone.utc)


def snapshot():
    exe = shutil.which("codex.cmd" if os.name == "nt" else "codex") or shutil.which("codex")
    if not exe:
        raise ValueError("Codex CLI unavailable")
    with subprocess.Popen([exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, encoding="utf-8") as proc:
        timer = threading.Timer(25, proc.kill)
        timer.start()

        def rpc(method, params, seq=None):
            request = dict(method=method, params=params)
            if seq:
                request["id"] = seq
            print(json.dumps(request), file=proc.stdin, flush=True)
            if seq:
                for line in proc.stdout:
                    obj = json.loads(line)
                    if obj.get("id") == seq:
                        if "error" in obj:
                            break
                        return obj["result"]
                raise ValueError("CLI failed at " + method)

        try:
            rpc("initialize", {"clientInfo": {"name": "ue06", "version": "1.0"}}, 1)
            rpc("initialized", {})
            data = rpc("account/rateLimits/read", {}, 2)
            limit = data["rateLimits"]
            windows = [limit.get(k) or {} for k in ("primary", "secondary")]
            week = [w for w in windows if w.get("windowDurationMins") == 10080]
            if limit.get("limitId") != "codex" or len(week) != 1 or not data.get("accountId"):
                raise ValueError("weekly meter or account unavailable")
            return {"at": datetime.now(timezone.utc).isoformat(),
                    "account": alias(data["accountId"]), "plan": limit.get("planType"),
                    "used": week[0]["usedPercent"], "reset": week[0]["resetsAt"]}
        finally:
            timer.cancel()
            proc.kill()


def alias(value):
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def delta(a, b):
    if instant(a["at"]) >= instant(b["at"]):
        return None
    if any(not a.get(k) or a[k] != b.get(k) for k in ("account", "plan", "reset")):
        return None
    if instant(b["at"]).timestamp() >= a["reset"] or not 0 <= a["used"] <= b["used"] <= 100:
        return None
    return round(b["used"] - a["used"], 6)


def audit(root, lo, hi, labels):
    records, conflicts, issues = {}, set(), Counter()
    groups = defaultdict(Counter)
    files = 0
    for folder in ("sessions", "archived_sessions"):
        for path in (root / folder).rglob("*.jsonl"):
            if path.is_symlink() or path.stat().st_mtime < lo.timestamp():
                continue
            files += 1
            effort, model, project = "unknown", "unknown", "other"
            with path.open("rb") as stream:
                for line in stream:
                    if not any(s in line[:160] for s in (b'"token_usage_record"', b'"turn_context"',
                                                         b'"session_meta"', b'"token_count"')):
                        continue
                    try:
                        row = json.loads(line)
                        p = row["payload"]
                        kind = row["type"]
                        t = instant(row["timestamp"])
                        if kind == "session_meta":
                            dirs = re.split(r"[/\\]", p.get("cwd") or "")
                            project = next((x for x in ("Fundamentals", "Rift-suite", "Sandbox", "POCO")
                                            if x in dirs), "other")
                        if kind == "turn_context":
                            effort = p.get("effort") or "unknown"
                            model = p.get("model") or "unknown"
                        if not lo <= t < hi:
                            continue
                        if kind == "event_msg" and p.get("type") == "token_count":
                            issues["snapshots_ignored"] += 1
                        if kind != "token_usage_record":
                            continue
                        rid, sid, tid = (p[k] for k in ("response_id", "thread_id", "turn_id"))
                        if not all(isinstance(x, str) and x for x in (rid, sid, tid)):
                            raise ValueError
                        task, turn = alias(sid), alias(sid + "/" + tid)
                        label = labels.get(turn, labels.get(task, project))
                        u = p["usage"]
                        i, c, o, r, total = (u[k] for k in ("input_tokens", "cached_input_tokens",
                                                "output_tokens", "reasoning_output_tokens", "total_tokens"))
                        if not (all(type(n) is int and n >= 0 for n in (i,c,o,r,total))
                                and c <= i and r <= o and total == i + o):
                            raise ValueError
                        key = (label, task, turn, p.get("model") or model, effort)
                        entry = (key, t, (i,c,o,r,total))
                        if rid in records:
                            if records[rid] != entry:
                                conflicts.add(rid)
                            else:
                                issues["duplicates"] += 1
                        else:
                            records[rid] = entry
                    except (ValueError, TypeError, AttributeError, KeyError):
                        issues["invalid_rows"] += 1
    issues["conflicting_ids"] = len(conflicts)
    times = defaultdict(list)
    totals = Counter()
    for rid, (key, t, values) in records.items():
        if rid in conflicts:
            continue
        i,c,o,r,total = values
        groups[key].update(responses=1, input=i, cached=c, uncached=i-c, output=o,
                           reasoning=r, total=total)
        times[key].append(t)
    rows = []
    for key, counts in groups.items():
        totals.update(counts)
        label, thread, turn, model, effort = key
        rows.append(dict(task=label, thread=thread, turn=turn, model=model, effort=effort,
                         first=min(times[key]).isoformat(), last=max(times[key]).isoformat(),
                         quota_points=None, **counts))
    return dict(since=lo.isoformat(), until=hi.isoformat(), files=files, diagnostics=issues,
                observed=totals or None, rows=sorted(rows, key=lambda x:x["first"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(os.getenv("CODEX_HOME", Path.home()/".codex")))
    parser.add_argument("--labels", type=Path)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("snapshot")
    report = sub.add_parser("report")
    report.add_argument("since", type=instant)
    report.add_argument("until", type=instant)
    pair = sub.add_parser("compare")
    pair.add_argument("before", type=Path)
    pair.add_argument("after", type=Path)
    args = parser.parse_args()
    if args.cmd == "snapshot":
        result = snapshot()
    else:
        def read(path):
            return json.loads(path.read_bytes())
        if args.cmd == "compare":
            a,b = read(args.before), read(args.after)
            lo,hi = instant(a["at"]), instant(b["at"])
        else:
            lo,hi = args.since, args.until
        if hi <= lo:
            parser.error("end must follow start")
        result = audit(args.root, lo, hi, read(args.labels) if args.labels else {})
        if args.cmd == "compare":
            result["shared_weekly_points"] = delta(a,b)
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
