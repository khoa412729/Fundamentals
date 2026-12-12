"""Fixed inbox entry point for host-mediated daily ACC bridge. No network or credentials."""
import json,sys,hashlib,datetime,os
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=Path(r'D:\AI-Workspace')
sys.path.insert(0,str(ROOT/'Runtime'))
INBOX=ROOT/'Artifacts'/'acc-bridge-v116-inbox.json'
MARKER=ROOT/'Governance'/'acc-v116-deployment.json'
RECEIPTS=ROOT/'Logs'/'ACCBridgeReceipts'
def read_json(p,cap=200000):
 if not p.is_file() or p.is_symlink() or p.stat().st_size>cap:raise ValueError('input file invalid')
 return json.loads(p.read_text(encoding='utf-8-sig'))
def create(p,obj):
 with p.open('x',encoding='utf-8') as f:
  json.dump(obj,f,ensure_ascii=True,indent=2);f.flush();os.fsync(f.fileno())
def validate_admission(env,marker,now):
 import acc_bridge_v116 as b
 if set(env)!={'row','release','health'}:raise ValueError('candidate inbox envelope')
 r=env['release'];h=env['health']
 if not isinstance(r,dict) or (r.get('version'),r.get('revision')) != ('1.1.6',20) or r.get('sourceBlob')!=b.PROFILES[(r.get('version'),r.get('revision'))]:raise ValueError('candidate release mismatch')
 if not isinstance(marker,dict) or set(marker)!={'classification','release','cdRunId','cdConclusion','sourceReadback','manifestUnchanged','verifiedUtc'}:raise ValueError('deployment evidence shape')
 if marker['classification']!='VERIFIED_DEPLOYMENT_READBACK' or marker['release']!=r or type(marker['cdRunId']) is not int or marker['cdRunId']<=0 or marker['cdConclusion']!='success' or marker['sourceReadback']!=r['sourceBlob'] or marker['manifestUnchanged'] is not True:raise ValueError('candidate deployment not verified')
 if not isinstance(h,dict) or set(h)!={'version','mode','status','observedUtc'} or h['version']!=r['version'] or h['mode']!='RUN' or h['status']!='OK':raise ValueError('worker not ready')
 at=b.utc(h['observedUtc']);deployed=b.utc(marker['verifiedUtc'])
 if not deployed<=at<=now or not 0<=(now-at).total_seconds()<=600:raise ValueError('stale or predeployment worker')
 return b.validate(env['row'],r,now)
def main():
 # Source pin is the verified local bridge baseline, not an authentication secret.
 baseline=read_json(BASE/'consumer-v116-pin.json')
 for name,want in baseline['sha256'].items():
  p=BASE/name
  if not p.is_file() or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=want:raise ValueError('candidate source mismatch')
 import acc_bridge_v116 as b
 env=read_json(INBOX)
 accepted=validate_admission(env,read_json(MARKER),datetime.datetime.now(datetime.timezone.utc))
 RECEIPTS.mkdir(exist_ok=True)
 key=accepted['acc_id']
 binding=RECEIPTS/(key+'.binding.json')
 try:create(binding,accepted)
 except FileExistsError:
  if read_json(binding)!=accepted:raise ValueError('receipt identity changed; reconcile')
 final=RECEIPTS/(key+'.verified.json')
 if final.exists():
  prior=read_json(final)
  if prior.get('acc_id')!=key or prior.get('acc_digest')!=accepted['acc_digest'] or prior.get('status')!='VERIFIED':raise ValueError('stored final receipt mismatch')
  # Independently read back the queue and result digests; no worker restart.
  import local_runtime as rt
  c=rt.connect()
  try:
   h=rt.health(c)
   if h['integrity']!='ok' or h['invalid_result_hashes']:raise ValueError('queue integrity')
   for task in b.TASKS:
    x=prior['results'][task]
    row=c.execute('select ikey,status,result,digest from jobs where id=?',(x['job_id'],)).fetchone()
    if not row or row['ikey']!='acc-bridge:'+key+':'+task or row['status']!='succeeded' or rt.sha(row['result'])!=x['sha256'] or row['digest']!=x['sha256']:raise ValueError('stored job mismatch')
  finally:c.close()
  return {'status':'ALREADY_VERIFIED','acc_id':key,'verified_jobs':len(b.TASKS)}
 result=b.run(env['row'],env['release'])
 if result.get('status')=='VERIFIED':
  result['verified_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
  try:create(final,result)
  except FileExistsError:
   prior=read_json(final)
   if prior.get('acc_digest')!=result['acc_digest']:raise ValueError('final receipt conflict')
 return {'status':result.get('status'),'acc_id':key,'verified_jobs':len(result.get('results',{}))}
if __name__=='__main__':
 try:out=main()
 except (OSError,ValueError,KeyError,TypeError) as exc:
  print(json.dumps({'status':'BLOCKED','reason':str(exc)[:160]}));raise SystemExit(1)
 print(json.dumps(out))
