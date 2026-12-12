"""Bounded Android node candidate. Trusted local handoff only; no remote shell, network or credentials."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

VERSION = "0.1"
PROFILE = ("1.1.2", 16, "de513b4301c2652f9eba53a80267b6e25dcc15e4")
PLAN = [("health", "SYSTEM_HEALTH"), ("monitor", "OPS_MON_SNAPSHOT"),
        ("capacity", "OPS_CAPACITY"), ("review", "OPS_EXECUTION_REVIEW")]
TASKS = ("workspace_verify", "knowledge_stats")
UTC = dt.timezone.utc

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def utc(text):
    require(isinstance(text, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z", text), "invalid UTC")
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))

def validate(env, now=None):
    now = now or dt.datetime.now(UTC)
    require(isinstance(env, dict) and set(env) == {"row", "release"}, "envelope")
    row, release = env["row"], env["release"]
    require(isinstance(release, dict) and (release.get("version"), release.get("revision"), release.get("sourceBlob")) == PROFILE, "release pin")
    require(isinstance(row, list) and len(row) == 7, "row shape")
    jid, cmd, status, raw, finished, scheduled, cp = row
    require(isinstance(jid, str) and re.fullmatch(r"AUTO-V09-\d{8}", jid) and cmd == "JOB_OPS_REVIEW" and status == "DONE", "only completed daily review")
    start, end = utc(scheduled), utc(finished)
    require(start.strftime("%Y%m%d") == jid[-8:] and not any((start.hour, start.minute, start.second, start.microsecond)), "schedule mismatch")
    require(start <= end <= now and (now-end).total_seconds() <= 36*3600, "stale or future receipt")
    require(all(isinstance(x, str) and len(x.encode("utf-8")) <= 80000 for x in (raw, cp)), "receipt size")
    j, envelope = json.loads(raw), json.loads(cp)
    require(isinstance(envelope, dict) and set(envelope) == {"algorithm", "state", "digest"} and envelope["algorithm"] == "SHA-256", "checkpoint shape")
    match = re.search(r'"state"\s*:\s*', cp)
    require(match is not None, "checkpoint missing")
    state, stop = json.JSONDecoder().raw_decode(cp, match.end())
    require(state == envelope["state"] and digest(cp[match.end():stop]) == envelope["digest"], "checkpoint digest")
    require(j.get("jobId") == jid and j.get("command") == cmd and j.get("runtimeVersion") == PROFILE[0] and j.get("outcome") == "COMPLETED" and j.get("finishedAt") == finished and j.get("counts") == {"done":4,"blocked":0,"error":0,"skipped":0}, "result mismatch")
    require(state.get("schema") == 2 and state.get("version") == PROFILE[0] and state.get("id") == jid and state.get("command") == cmd and state.get("schedule") == scheduled and state.get("cursor") == 4 and not state.get("inFlight") and state.get("attempt") == 0, "checkpoint mismatch")
    steps = j.get("steps")
    require(isinstance(steps, list) and steps == state.get("steps") and j.get("events") == state.get("events") and len(steps) == 4 and [(x.get("id"),x.get("command")) for x in steps] == PLAN and all(x.get("status") == "DONE" for x in steps), "step mismatch")
    return jid, envelope["digest"]

def connect(root):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not root.is_symlink(), "invalid state directory")
    db = root / "receipts.sqlite3"
    require(not db.is_symlink(), "invalid database")
    c = sqlite3.connect(db, timeout=5)
    c.execute("CREATE TABLE IF NOT EXISTS receipts (acc_id TEXT PRIMARY KEY, acc_digest TEXT NOT NULL, result TEXT NOT NULL, result_digest TEXT NOT NULL)")
    c.commit()
    return c

def probe(root):
    c = connect(root)
    try:
        count = c.execute("SELECT count(*) FROM receipts").fetchone()[0]
        ok = c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        c.close()
    return {"node_version": VERSION, "python": ".".join(map(str, sys.version_info[:3])), "sqlite": sqlite3.sqlite_version, "integrity": ok, "receipt_count": count, "termux_environment": bool(os.environ.get("PREFIX", "").endswith("/com.termux/files/usr"))}

def accept(env, root, now=None):
    jid, binding = validate(env, now)
    c = connect(root)
    try:
        c.execute("BEGIN IMMEDIATE")
        require(c.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "database integrity")
        prior = c.execute("SELECT acc_digest,result,result_digest FROM receipts WHERE acc_id=?", (jid,)).fetchone()
        if prior:
            require(prior[0] == binding and digest(prior[1]) == prior[2], "existing receipt conflict")
            c.commit()
            return {"status":"ALREADY_VERIFIED","acc_id":jid,"result_digest":prior[2]}
        # Android-specific checks only. Do not claim Windows workspace/knowledge equivalence.
        results = {"workspace_verify":{"scope":"android_node_private_state","sqlite_integrity":"ok"},
                   "knowledge_stats":{"scope":"android_node_receipt_ledger_only","prior_receipts":c.execute("SELECT count(*) FROM receipts").fetchone()[0]}}
        raw = json.dumps(results, sort_keys=True, separators=(",",":"))
        result_digest = digest(raw)
        c.execute("INSERT INTO receipts VALUES (?,?,?,?)", (jid,binding,raw,result_digest))
        c.commit()
        return {"status":"VERIFIED","acc_id":jid,"result_digest":result_digest,"results":results}
    finally:
        c.close()

def read_envelope(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 200000, "inbox file invalid")
    return json.loads(path.read_text(encoding="utf-8"))

def self_test():
    import copy
    now=dt.datetime(2026,12,12,2,tzinfo=UTC)
    jid="AUTO-V09-20261212"
    scheduled="2026-12-12T00:00:00.000Z"
    finished="2026-12-12T00:23:05.000Z"
    steps=[{"id":a,"command":b,"status":"DONE"} for a,b in PLAN]
    state={"schema":2,"version":PROFILE[0],"id":jid,"command":"JOB_OPS_REVIEW","schedule":scheduled,"cursor":4,"inFlight":None,"attempt":0,"steps":steps,"events":[]}
    result={"jobId":jid,"command":"JOB_OPS_REVIEW","runtimeVersion":PROFILE[0],"outcome":"COMPLETED","finishedAt":finished,"counts":{"done":4,"blocked":0,"error":0,"skipped":0},"steps":steps,"events":[]}
    st=json.dumps(state,separators=(",",":"))
    cp='{"algorithm":"SHA-256","state":'+st+',"digest":"'+digest(st)+'"}'
    env={"row":[jid,"JOB_OPS_REVIEW","DONE",json.dumps(result),finished,scheduled,cp],"release":{"version":PROFILE[0],"revision":PROFILE[1],"sourceBlob":PROFILE[2]}}
    checks=0
    def check(ok):
        nonlocal checks
        require(ok,"self-test failed")
        checks+=1
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        check(probe(root)["integrity"])
        check(accept(env,root,now)["status"]=="VERIFIED")
        check(accept(env,root,now)["status"]=="ALREADY_VERIFIED")
        check(probe(root)["receipt_count"]==1)
        for mutation in ("release","command","hash","stale","status","shape","extra"):
            bad=copy.deepcopy(env)
            t=now
            if mutation=="release": bad["release"]["revision"]=99
            elif mutation=="command": bad["row"][1]="arbitrary"
            elif mutation=="hash": bad["row"][6]=cp.replace('"cursor":4','"cursor":3')
            elif mutation=="stale": t=now+dt.timedelta(days=2)
            elif mutation=="status": bad["row"][2]="RUNNING"
            elif mutation=="shape": bad["row"].pop()
            else: bad["shell"]="not permitted"
            try: accept(bad,root,t)
            except ValueError: check(True)
            else: check(False)
        check(probe(root)["receipt_count"]==1)
    return {"status":"PASS_FIXTURE_TESTS","checks":checks,"android_live":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("probe","accept","self-test","trial"))
    p.add_argument("--inbox", type=Path)
    p.add_argument("--minutes", type=int, default=5)
    args=p.parse_args()
    root=Path.home()/".acc-android-node"
    os.umask(0o077)
    try:
        if args.action=="self-test": out=self_test()
        elif args.action=="probe": out=probe(root)
        elif args.action=="accept":
            require(args.inbox is not None,"explicit private inbox required")
            out=accept(read_envelope(args.inbox),root)
        else:
            require(1<=args.minutes<=30,"bounded trial only")
            start=time.monotonic()
            deadline=start+args.minutes*60
            samples=0
            max_gap=0.0
            last=start
            while time.monotonic()<deadline:
                observed=time.monotonic()
                max_gap=max(max_gap,observed-last)
                last=observed
                h=probe(root)
                require(h["integrity"],"state integrity")
                samples+=1
                print(json.dumps({"status":"LOCAL_HEARTBEAT","sample":samples,"utc":dt.datetime.now(UTC).isoformat()}),flush=True)
                time.sleep(min(60,max(0,deadline-time.monotonic())))
            max_gap=max(max_gap,time.monotonic()-last)
            out={"status":"TRIAL_COMPLETE","samples":samples,"max_gap_seconds":round(max_gap,1),"elapsed_seconds":round(time.monotonic()-start,1),"termux_environment":h["termux_environment"],"always_on_verified":False}
        print(json.dumps(out),flush=True)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,sqlite3.Error):
        print(json.dumps({"status":"BLOCKED","reason":"validation or local state error"}))
        return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
