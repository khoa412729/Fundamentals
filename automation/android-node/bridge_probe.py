"""Fixed, authenticated, one-shot outbound probe. No remote shell or ACC job admission."""
import getpass, hashlib, hmac, json, os, re, secrets, ssl, sys, time, urllib.request
from pathlib import Path
from urllib.parse import urlparse
import node

PREFIX="android-pilot-v1:"
def mac(key,kind,payload):
    return hmac.new(key.encode(),(PREFIX+kind+":"+payload).encode(),hashlib.sha256).hexdigest()
def encode(obj):
    return json.dumps(obj,separators=(",",":"),ensure_ascii=True)
def require(ok,why):
    if not ok: raise ValueError(why)
def endpoint(url):
    u=urlparse(url)
    require(u.scheme=="https" and u.netloc=="script.google.com" and not u.params and not u.query and not u.fragment and re.fullmatch(r"/macros/s/[A-Za-z0-9_-]+/exec",u.path),"Use the deployed Apps Script /exec URL")
    return url
class GoogleRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlparse(newurl)
        require(code in (301,302,303) and u.scheme=="https" and u.netloc=="script.googleusercontent.com","unexpected redirect")
        return urllib.request.Request(newurl,method="GET")
def verify(key,raw,nonce):
    env=json.loads(raw)
    require(isinstance(env,dict) and set(env)=={"payload","mac"} and isinstance(env["payload"],str) and isinstance(env["mac"],str),"unsigned response")
    require(hmac.compare_digest(env["mac"],mac(key,"res",env["payload"])),"response authentication")
    result=json.loads(env["payload"])
    require(isinstance(result,dict) and result.get("nonce")==nonce,"response nonce")
    return result
def exchange(url,key,action,**kw):
    nonce=secrets.token_hex(16)
    payload=encode(dict(action=action,ts=int(time.time()),nonce=nonce,**kw))
    body=encode({"payload":payload,"mac":mac(key,"req",payload)}).encode()
    req=urllib.request.Request(endpoint(url),data=body,headers={"Content-Type":"application/json"},method="POST")
    opener=urllib.request.build_opener(GoogleRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    with opener.open(req,timeout=20) as response:
        raw=response.read(8193)
    require(len(raw)<=8192,"response too large")
    return verify(key,raw.decode("utf-8"),nonce)
def main():
    os.umask(0o077)
    url=endpoint(input("Apps Script /exec URL: ").strip())
    key=getpass.getpass("Pilot key (not echoed): ").strip()
    require(re.fullmatch(r"[0-9a-f]{64}",key),"invalid pilot key")
    poll=exchange(url,key,"poll")
    require(poll.get("status") in ("PROBE_ONLY","COMPLETE") and re.fullmatch(r"[0-9a-fA-F-]{36}",poll.get("id","")),"unexpected challenge")
    if poll["status"]=="COMPLETE":
        print(encode({"status":"ALREADY_RECORDED","id":poll["id"]}))
        return
    require(isinstance(poll.get("expires"),int) and time.time()<=poll["expires"],"expired challenge")
    h=node.probe(Path.home()/".acc-android-node")
    result={k:h[k] for k in ("node_version","integrity","termux_environment")}
    require(result=={"node_version":"0.1","integrity":True,"termux_environment":True},"Android probe not ready")
    ack=exchange(url,key,"ack",id=poll["id"],result=result)
    expected=hashlib.sha256(encode(result).encode()).hexdigest()
    require(ack.get("status") in ("RECORDED","ALREADY_RECORDED") and ack.get("id")==poll["id"] and ack.get("digest")==expected,"receipt mismatch")
    print(encode({"status":ack["status"],"id":poll["id"],"digest":expected,"transport":"HTTPS_HMAC","production_jobs":0}))
if __name__=="__main__":
    try: main()
    except (ValueError,TypeError,KeyError,OSError,AttributeError):
        print('{"status":"BLOCKED","reason":"transport or validation failed; inspect setup, do not auto-retry"}')
        sys.exit(1)
