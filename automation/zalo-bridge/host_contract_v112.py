"""Zalo cloud contract v1.1 rehearsal. Pure validation; no dispatch, no cloud writes."""
import datetime as dt, hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SCOPE="SELF_CHAT_VISIBLE_AGGREGATE"
REQ="JOB_ZALO_READ_SUMMARY"
REC="ZALO_READ_RECEIPT"
def need(v,msg):
    if not v:raise ValueError(msg)
def utc(s):
    need(isinstance(s,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z",s),"Timestamp")
    return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
def canonical(obj):
    return json.dumps(obj,separators=(",",":"),ensure_ascii=False)
def sha(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()
def keys(o,ks):return isinstance(o,dict) and set(o)==set(ks)
def git_blob(p):
    b=p.read_bytes()
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def candidate_sha():return git_blob(ROOT.parent/"apps-script"/"Code-v1.1.2.gs")
def validate_release(release,registry,observed_at,now):
    # Candidate source has NOT been deployed. A source check is not an authorization token.
    need(isinstance(release,dict) and release.get("sourceBlob")==candidate_sha(),"Live source not the tested candidate")
    need(release.get("version")=="1.1.2" and type(release.get("revision")) is int and release["revision"]==16,"Release admission absent")
    need({REQ,REC}.issubset(set(registry)),"Missing cloud commands")
    need(0<=(now-utc(observed_at)).total_seconds()<=120,"Stale connector observation")
def validate_ticket(row,now,version="1.1.2"):
    need(isinstance(row,list) and len(row)==7,"Queue row shape")
    rid,cmd,status,raw,at,schedule,cp=row
    need(isinstance(rid,str) and re.fullmatch(r"ZALO-REQ-[A-Za-z0-9_-]{8,45}",rid) and cmd==REQ and status=="DONE" and schedule==cp=="","Not issued cloud request")
    need(isinstance(raw,str) and len(raw)<=4096,"Ticket size")
    e=json.loads(raw);need(keys(e,["state","digest"]),"Ticket envelope")
    s=e["state"]
    need(keys(s,["schema","kind","requestId","scope","issuedAt","expiresAt","hostRequired","version"]),"Ticket state")
    need(s["schema"]==1 and s["kind"]=="ZALO_HOST_DISPATCH" and s["requestId"]==rid and s["scope"]==SCOPE and s["hostRequired"] is True and s["version"]==version,"Ticket binding")
    i,x=utc(s["issuedAt"]),utc(s["expiresAt"])
    need(at==s["issuedAt"] and (x-i).total_seconds()==900 and i<=now<x,"Expired or future ticket")
    need(e["digest"]==sha(canonical(s)),"Ticket digest")
    return {"requestId":rid,"ticketDigest":e["digest"],"issuedAt":i,"expiresAt":x,"localKey":"zalo-v1-"+sha(rid+":"+e["digest"])[:40]}
def check_aggregate(a):
    need(keys(a,["status","scope","count","categories","review_required","raw_messages_exported","auto_create"]),"Aggregate schema")
    need(a["status"]=="READ_PASS" and a["scope"]==SCOPE and a["raw_messages_exported"] is False and a["auto_create"] is False,"Aggregate scope")
    n,c=a["count"],a["categories"]
    need(type(n) is int and 1<=n<=20 and keys(c,["TEST","OTHER","REVIEW_CANDIDATE"]),"Aggregate bounds")
    need(all(type(v) is int and v>=0 for v in c.values()) and sum(c.values())==n and type(a["review_required"]) is int and a["review_required"]==c["REVIEW_CANDIDATE"],"Aggregate counts")
def receipt_row(ticket,local_job,finished_at,now):
    # Input must be an independently read local DB row, not a fabricated job.
    need(ticket["issuedAt"]<=utc(finished_at)<=now<ticket["expiresAt"],"Receipt timing")
    need(local_job["ikey"]==ticket["localKey"] and local_job["workflow"]=="zalo_read_summary" and local_job["status"]=="succeeded" and local_job["attempts"]==1,"Local job binding")
    need(re.fullmatch(r"[a-f0-9]{32}",local_job["id"]) and sha(local_job["result"])==local_job["digest"],"Local result integrity")
    body=json.loads(local_job["result"]);need(keys(body,["exit_code","data"]) and body["exit_code"]==0,"Local exit")
    a=body["data"];check_aggregate(a)
    payload={"requestId":ticket["requestId"],"ticketDigest":ticket["ticketDigest"],"localJobId":local_job["id"],"localResultDigest":local_job["digest"],"finishedAt":finished_at,"aggregate":a}
    return ["ZALO-REC-"+ticket["requestId"][9:],REC,"PENDING","","","",canonical(payload)]
