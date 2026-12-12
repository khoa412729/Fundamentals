"""Finite Zenny relay client; reuse the already pinned local ACC bridge.
Config is private, owner-enrolled, not committed. One tick or finite polling only."""
import base64,datetime as dt,gzip,hashlib,hmac,io,json,re,secrets,subprocess,sys,time,urllib.request
from pathlib import Path
ROOT=Path(r'D:\AI-Workspace')
BASE=Path(__file__).resolve().parent
LAUNCH=BASE/'run_acc_bridge_v116.py'
PIN='935105b2281f70a78f95c92e52a5a77f54e4fac8'
# Source hashes are populated in the reviewed candidate manifest.
PINS_FILE=BASE/'consumer-v116-pin.json'
TASKS=['workspace_verify','knowledge_stats']
def need(ok,m):
 if not ok:raise ValueError(m)
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def mac(key,kind,p):return hmac.new(key.encode(),('acc-zenny-relay-v1:'+kind+':'+p).encode(),hashlib.sha256).hexdigest()
def utc(s):
 need(isinstance(s,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z',s),'utc')
 return dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
def stamp(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def read(p,cap=200000):
 need(p.is_file() and not p.is_symlink() and p.stat().st_size<=cap,'invalid local input')
 return json.loads(p.read_text(encoding='utf-8-sig'))
def config(p):
 c=read(p,4096)
 if set(c)=={'id','url','expiresUtc','maxTicks'}:
  import getpass
  need(sys.stdin.isatty(),'interactive host key entry required')
  c['key']=getpass.getpass('Host key (hidden): ')
 need(set(c)=={'id','key','url','expiresUtc','maxTicks'} and re.fullmatch(r'AUTO-V09-\d{8}',c['id']) and re.fullmatch(r'[a-f0-9]{64}',c['key']) and re.fullmatch(r'https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec',c['url']) and type(c['maxTicks']) is int and 1<=c['maxTicks']<=36,'config')
 need(time.time()<utc(c['expiresUtc'])<=time.time()+36*3600,'finite window')
 return c
def call(c,action,**fields):
 need(time.time()<utc(c['expiresUtc']),'expired')
 nonce=secrets.token_hex(16);q={'id':c['id'],'ts':int(time.time()),'nonce':nonce,'action':action,**fields};p=enc(q)
 req=urllib.request.Request(c['url'],data=enc({'role':'host','envelope':{'payload':p,'mac':mac(c['key'],'host-req',p)}}).encode(),headers={'Content-Type':'application/json'},method='POST')
 with urllib.request.urlopen(req,timeout=20) as r:
  need(r.status==200 and r.geturl().startswith(('https://script.google.com/','https://script.googleusercontent.com/')),'unexpected transport');raw=r.read(20001)
 need(len(raw)<=20000,'response size');e=json.loads(raw);need(set(e)=={'payload','mac'} and isinstance(e['payload'],str) and hmac.compare_digest(e['mac'],mac(c['key'],'host-res',e['payload'])),'response authentication')
 x=json.loads(e['payload']);need(x['id']==c['id'] and x['nonce']==nonce,'response binding');return x
def unpack(c,t):
 need(set(t)=={'id','scope','sourceBlob','receiptDigest','finishedUtc','compressedRow'} and t['id']==c['id'] and t['scope']=='+'.join(TASKS) and t['sourceBlob']==PIN and re.fullmatch(r'[a-f0-9]{64}',t['receiptDigest']),'ticket')
 need(0<=time.time()-utc(t['finishedUtc'])<=36*3600 and len(t['compressedRow'])<=5500,'ticket age/size')
 with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(t['compressedRow'],validate=True))) as f:raw=f.read(180001)
 need(len(raw)<=180000,'row size');row=json.loads(raw);need(isinstance(row,list) and len(row)==7 and row[:3]==[c['id'],'JOB_OPS_REVIEW','DONE'] and row[4]==t['finishedUtc'] and json.loads(row[6])['digest']==t['receiptDigest'],'row binding')
 return row
def local_proof(c,t):
 path=ROOT/'Logs'/'ACCBridgeReceipts'/(c['id']+'.verified.json')
 x=read(path);need(x['acc_id']==c['id'] and x['acc_digest']==t['receiptDigest'] and x['status']=='VERIFIED' and set(x['results'])==set(TASKS),'local receipt')
 jobs=[{'task':k,'jobId':x['results'][k]['job_id'],'sha256':x['results'][k]['sha256']} for k in TASKS]
 # Independent local SQLite readback using existing DB path and canonical hash.
 import sqlite3
 db=ROOT/'Runtime'/'automation-v1.4.sqlite3'
 with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as conn:
  need(conn.execute('pragma integrity_check').fetchone()[0]=='ok','ledger integrity')
  for j in jobs:
   row=conn.execute('select ikey,status,result,digest from jobs where id=?',(j['jobId'],)).fetchone()
   need(row and row[0]=='acc-bridge:'+c['id']+':'+j['task'] and row[1]=='succeeded' and sha(row[2])==row[3]==j['sha256'],'job proof')
 # Stable timestamp from existing durable receipt, not the poll time.
 finished=stamp(dt.datetime.fromisoformat(x['verified_at']).timestamp())
 return {'id':c['id'],'receiptDigest':t['receiptDigest'],'ticketDigest':sha(enc(t)),'jobs':jobs,'finishedUtc':finished}
def tick(c):
 s=call(c,'poll')
 if s['status']=='WAITING':return 'WAITING'
 need(s['status'] in ('READY','RECORDED','ACCEPTED'),'unexpected status');t=s['ticket'];row=unpack(c,t)
 # Never reexecute on cloud receipt or accepted status.
 if s['status']!='READY':
  proof=local_proof(c,t);need(proof==s['receipt'],'remote receipt mismatch');return s['status']
 need(0<=time.time()-utc(s['publishedUtc'])<=360,'stale worker observation')
 pins=read(PINS_FILE,4096)['sha256'];need(set(pins)=={'run_acc_bridge_v116.py','acc_bridge_v116.py'},'pin scope')
 for name,want in pins.items():need(hashlib.sha256((BASE/name).read_bytes()).hexdigest()==want,'local source pin')
 marker=read(ROOT/'Governance'/'acc-v116-deployment.json');release=marker['release']
 need(release['version']=='1.1.6' and release['revision']==20 and release['sourceBlob']==PIN,'release')
 inbox=ROOT/'Artifacts'/'acc-bridge-v116-inbox.json'
 need(not inbox.is_symlink(),'inbox path')
 env={'row':row,'release':release,'health':{'version':'1.1.6','mode':'RUN','status':'OK','observedUtc':s['publishedUtc']}}
 # Exclusive relay poll lock held by main; old host automation MUST be paused before use.
 tmp=inbox.with_suffix('.relay.tmp')
 with tmp.open('x',encoding='utf-8') as f:json.dump(env,f)
 tmp.replace(inbox)
 result=subprocess.run([sys.executable,'-B','-X','utf8',str(LAUNCH)],capture_output=True,text=True,timeout=150)
 need(result.returncode==0,'existing adapter blocked')
 out=json.loads(result.stdout);need(out['status'] in ('VERIFIED','ALREADY_VERIFIED') and out['acc_id']==c['id'] and out['verified_jobs']==2,'adapter proof')
 proof=local_proof(c,t)
 r=call(c,'ack',receipt=proof);need(r['status'] in ('RECORDED','ACCEPTED') and r['receiptDigest']==sha(enc(proof)),'ack proof')
 return r['status']
def main():
 import msvcrt
 need(len(sys.argv) in (2,3) and (len(sys.argv)==2 or sys.argv[2]=='--finite-poll'),'usage')
 c=config(Path(sys.argv[1]));lock=ROOT/'Runtime'/'zenny-relay-pilot.lock'
 with lock.open('a+b') as f:
  if f.tell()==0:f.write(b'0');f.flush()
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  try:
   n=c['maxTicks'] if len(sys.argv)==3 else 1
   for i in range(n):
    if time.time()>=utc(c['expiresUtc']):break
    state=tick(c);print(json.dumps({'status':state,'id':c['id'],'tick':i+1}),flush=True)
    if state=='ACCEPTED' or i+1==n:break
    time.sleep(min(300,max(0,utc(c['expiresUtc'])-time.time())))
  finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'status':'HOLD','errorClass':type(e).__name__}));sys.exit(1)
