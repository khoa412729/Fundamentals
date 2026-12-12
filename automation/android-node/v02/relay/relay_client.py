"""One-job outbound mailbox client; no shell, background worker or automatic retries."""
import datetime as dt
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import ssl
import sys
import time
import urllib.request
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'integration'))
import admission as a

PIN="7354e03fcdeb972693bef3f81389d3539b168ed6"

def endpoint(url):
    u=urlparse(url)
    a.need(u.scheme=="https" and u.netloc=="script.google.com" and not u.params and not u.query and not u.fragment and re.fullmatch(r"/macros/s/[A-Za-z0-9_-]+/exec",u.path))
    return url

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlparse(newurl)
        a.need(code in (301,302,303) and u.scheme=="https" and u.netloc=="script.googleusercontent.com")
        return urllib.request.Request(newurl,method="GET")

def exchange(url,key,approved,action,**kw):
    nonce=secrets.token_hex(16)
    raw=a.compact(dict(action=action,id=approved,ts=int(time.time()),nonce=nonce,**kw))
    body=a.compact({"payload":raw,"mac":a.sign(key,"relay-req",raw)}).encode()
    req=urllib.request.Request(endpoint(url),data=body,headers={"Content-Type":"application/json"},method="POST")
    opener=urllib.request.build_opener(Redirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    with opener.open(req,timeout=20) as resp:
        data=resp.read(16385)
    a.need(len(data)<=16384)
    result=a.decode(key,"relay-res",json.loads(data))
    a.need(isinstance(result,dict) and result.get("id")==approved and result.get("nonce")==nonce)
    return result

def local_receipt(db,key,approved):
    if not db.exists(): return None
    a.need(db.is_file() and not db.is_symlink())
    conn=sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='android_admissions'").fetchone(): return None
        row=conn.execute("SELECT binding,receipt FROM android_admissions WHERE id=?",(approved,)).fetchone()
        if row is None: return None
        receipt=json.loads(row[1]);q=a.decode(key,"receipt",receipt)
        a.need(q["id"]==approved and q["target"]=="ANDROID" and q["scope"]==a.SCOPE and q["integrity"] is True and q["ticketDigest"]==row[0])
        return receipt
    finally: conn.close()

def run_once(call,key,approved,db,now_fn):
    poll=call("poll")
    if poll["status"]=="EXPIRED_HOLD":
        return {"status":"EXPIRED_HOLD","id":approved,"acc_accepted":False}
    if poll["status"]=="RELAY_RECORDED":
        prior=local_receipt(db,key,approved)
        a.need(prior is not None)
        q=a.decode(key,"receipt",prior)
        a.need(poll["ticketDigest"]==q["ticketDigest"] and poll["receiptDigest"]==hashlib.sha256(prior["payload"].encode()).hexdigest())
        return {"status":"RELAY_RECONCILED","id":approved,"acc_accepted":False}
    a.need(poll["status"]=="READY")
    now=now_fn()
    receipt=a.admit(key,poll["ticket"],approved,db,now,PIN)
    q=a.decode(key,"receipt",receipt)
    ack=call("ack",receipt=receipt)
    if ack["status"]=="EXPIRED_HOLD":
        a.need(ack["ticketDigest"]==q["ticketDigest"])
        return {"status":"EXPIRED_HOLD","id":approved,"acc_accepted":False}
    a.need(ack["status"]=="RELAY_RECORDED" and ack["ticketDigest"]==q["ticketDigest"] and ack["receiptDigest"]==hashlib.sha256(receipt["payload"].encode()).hexdigest())
    return {"status":"RELAY_RECORDED","id":approved,"acc_accepted":False}

def main():
    os.umask(0o077)
    a.need(os.environ.get("PREFIX","").endswith("/com.termux/files/usr"))
    root=Path.home()/".acc-android-node"
    root.mkdir(mode=0o700,exist_ok=True)
    a.need(root.is_dir() and not root.is_symlink())
    db=root/"admissions-v02.sqlite3"
    a.need(not db.is_symlink() and (not db.exists() or db.is_file()))
    url=endpoint(input("Relay /exec URL: ").strip())
    approved=input("Approved Android request ID: ").strip()
    a.need(re.fullmatch(r"ANDROID-REQ-[a-f0-9]{32}",approved))
    key=getpass.getpass("One-job key (not echoed): ").strip()
    a.need(re.fullmatch(r"[a-f0-9]{64}",key))
    result=run_once(lambda action,**kw:exchange(url,key,approved,action,**kw),key,approved,db,lambda:dt.datetime.now(a.UTC))
    print(a.compact(result))
if __name__=="__main__":
    try: main()
    except (ValueError,TypeError,KeyError,OSError,AttributeError,sqlite3.Error):
        print('{"status":"UNKNOWN_HOLD","acc_accepted":false,"reason":"reconcile same ID; no automatic retry or fallback"}')
        sys.exit(1)
