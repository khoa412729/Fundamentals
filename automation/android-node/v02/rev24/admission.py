"""Android v0.2 integration candidate. Offline tests only; no network or boot changes."""
import datetime as dt
import hashlib
import hmac
import json
import re
import sqlite3
from pathlib import Path

PROFILE = ("1.1.10", 24)
# The actual source blob is supplied by a verified owner deployment record.
SCOPE = "ANDROID_PRIVATE_STATE_HEALTH"
PREFIX = "acc-android-v02:"
UTC = dt.timezone.utc

def need(ok):
    if not ok:
        raise ValueError("ADMISSION_REJECTED")

def compact(v):
    return json.dumps(v, separators=(",", ":"), ensure_ascii=True)

def sign(key, kind, payload):
    need(isinstance(key,str) and re.fullmatch(r"[0-9a-f]{64}",key))
    return hmac.new(key.encode(), (PREFIX+kind+":"+payload).encode(), hashlib.sha256).hexdigest()

def decode(key, kind, env):
    need(isinstance(env,dict) and set(env)=={"payload","mac"})
    p,m=env["payload"],env["mac"]
    need(isinstance(p,str) and len(p)<=4096 and isinstance(m,str) and hmac.compare_digest(sign(key,kind,p),m))
    return json.loads(p)

def instant(s):
    need(isinstance(s,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z",s))
    return dt.datetime.fromisoformat(s.replace("Z","+00:00"))

def validate(key, env, approved, now, source_blob):
    need(isinstance(source_blob,str) and re.fullmatch(r"[0-9a-f]{40}",source_blob))
    t=decode(key,"ticket",env)
    need(isinstance(t,dict) and set(t)=={"id","target","scope","version","revision","sourceBlob","issuedAt","expiresAt"})
    need(isinstance(approved,str) and re.fullmatch(r"ANDROID-REQ-[a-f0-9]{32}",approved) and t["id"]==approved)
    need(t["target"]=="ANDROID" and t["scope"]==SCOPE and (t["version"],t["revision"],t["sourceBlob"])==(*PROFILE,source_blob))
    a,b=instant(t["issuedAt"]),instant(t["expiresAt"])
    need(b-a==dt.timedelta(minutes=15) and a<=now<b)
    return t

def admit(key, env, approved, db_path, now, source_blob):
    """One atomic diagnostic and signed receipt; no external effects."""
    t=validate(key,env,approved,now,source_blob)
    bind=hashlib.sha256(env["payload"].encode()).hexdigest()
    db=sqlite3.connect(db_path,timeout=5)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS android_admissions (id TEXT PRIMARY KEY, binding TEXT NOT NULL, receipt TEXT NOT NULL)")
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        prior=db.execute("SELECT binding,receipt FROM android_admissions WHERE id=?",(approved,)).fetchone()
        if prior:
            need(prior[0]==bind)
            old=json.loads(prior[1])
            old_payload=decode(key,"receipt",old)
            need(old_payload["id"]==approved and old_payload["ticketDigest"]==bind)
            db.commit()
            return old
        need(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok")
        result={"id":approved,"target":"ANDROID","scope":SCOPE,"ticketDigest":bind,"finishedAt":now.isoformat(timespec="milliseconds").replace("+00:00","Z"),"integrity":True}
        raw=compact(result)
        receipt={"payload":raw,"mac":sign(key,"receipt",raw)}
        db.execute("INSERT INTO android_admissions VALUES (?,?,?)",(approved,bind,compact(receipt)))
        db.commit()
        return receipt
    finally:
        db.close()

def self_test():
    import copy,tempfile
    key="ab"*32
    approved="ANDROID-REQ-"+"1"*32
    source_blob="a"*40
    now=instant("2026-12-12T06:10:00.000Z")
    t=dict(id=approved,target="ANDROID",scope=SCOPE,version=PROFILE[0],revision=PROFILE[1],sourceBlob=source_blob,issuedAt="2026-12-12T06:09:00.000Z",expiresAt="2026-12-12T06:24:00.000Z")
    def env(t):
        raw=compact(t)
        return {"payload":raw,"mac":sign(key,"ticket",raw)}
    checks=0
    def check(v):
        nonlocal checks
        need(v); checks+=1
    with tempfile.TemporaryDirectory() as tmp:
        db=Path(tmp)/"test.sqlite"
        a=admit(key,env(t),approved,db,now,source_blob)
        check(decode(key,"receipt",a)["integrity"] is True)
        check(admit(key,env(t),approved,db,now,source_blob)==a)
        for bad in [dict(t,target="ZENNY"),dict(t,revision=17),dict(t,sourceBlob="b"*40),dict(t,scope="SHELL"),dict(t,id="ANDROID-REQ-"+"2"*32),dict(t,expiresAt="2026-12-12T06:25:00.000Z"),dict(t,issuedAt="2026-12-12T06:08:00.000Z",expiresAt="2026-12-12T06:23:00.000Z")]:
            try: admit(key,env(bad),approved,db,now,source_blob)
            except ValueError: check(True)
            else: check(False)
        for e,tm in [(dict(env(t),mac="0"*64),now),(env(t),now+dt.timedelta(minutes=20))]:
            try: admit(key,e,approved,db,tm,source_blob)
            except ValueError: check(True)
            else: check(False)
        c=sqlite3.connect(db)
        try: check(c.execute("SELECT count(*) FROM android_admissions").fetchone()[0]==1)
        finally: c.close()
    print(compact({"status":"PASS_ADMISSION_FIXTURES","checks":checks,"production_jobs":0}))

if __name__=="__main__":
    self_test()
