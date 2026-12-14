"""Read-only ACC receipt bridge. Trusted host delivers exact existing queue row via authenticated connectors."""
import argparse,datetime as dt,hashlib,json,msvcrt,re,sys
from pathlib import Path
sys.path.insert(0,r'D:\AI-Workspace\Runtime')
import local_runtime as rt
ROOT=rt.ROOT
TASKS=('workspace_verify','knowledge_stats')
PROFILES={('1.1.6',20):'935105b2281f70a78f95c92e52a5a77f54e4fac8',('1.1.8',22):'06abc2e15117911ef0001e04a53cf55f1ae117ec',('1.1.9',23):'04eea8fb139e02cde01cc6b0ff747cc0a202d918',('1.1.10',24):'c0c3a612eea940c5fa3d75e794d798f21b2bf980',('1.1.11',25):'2845dc058512b9087b35cefe599387630f4ac02c',('1.1.12',26):'c4a1046d5f0401f5b8336833922142e939973467'}
PLAN=[('health','SYSTEM_HEALTH'),('monitor','OPS_MON_SNAPSHOT'),('capacity','OPS_CAPACITY'),('review','OPS_EXECUTION_REVIEW')]
def need(ok,msg):
 if not ok:raise ValueError(msg)
def utc(v):
 need(isinstance(v,str) and bool(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z',v)),'invalid UTC')
 return dt.datetime.fromisoformat(v.replace('Z','+00:00'))
def parse_state(raw):
 need(isinstance(raw,str) and len(raw)<=80000,'checkpoint size')
 # Hash the original JS serialization of state, not Python's re-encoding.
 env=json.loads(raw)
 need(set(env)=={'algorithm','state','digest'} and env['algorithm']=='SHA-256','checkpoint envelope')
 match=re.search(r'"state"\s*:\s*',raw)
 need(match is not None,'state missing')
 state,end=json.JSONDecoder().raw_decode(raw,match.end())
 need(state==env['state'] and hashlib.sha256(raw[match.end():end].encode('utf-8')).hexdigest()==env['digest'],'checkpoint hash')
 return state,env['digest']
def validate(row,release,now=None):
 now=now or dt.datetime.now(dt.timezone.utc)
 need(isinstance(release,dict),'release shape')
 version,revision=release.get('version'),release.get('revision')
 need((version,revision) in PROFILES and release.get('sourceBlob')==PROFILES[(version,revision)],'release mismatch')
 need(isinstance(row,list) and len(row)==7,'row shape')
 jid,command,status,raw,at,schedule,cp=row
 need(isinstance(jid,str) and re.fullmatch(r'AUTO-V09-\d{8}',jid) and command=='JOB_OPS_REVIEW' and status=='DONE','daily receipt only')
 scheduled=utc(schedule);finished=utc(at)
 need(scheduled.strftime('%Y%m%d')==jid[-8:] and scheduled.hour==scheduled.minute==scheduled.second==0,'schedule mismatch')
 need(scheduled<=finished<=now and (now-finished).total_seconds()<=36*3600,'stale receipt')
 need(isinstance(raw,str) and len(raw)<=80000,'result size')
 j=json.loads(raw);s,digest=parse_state(cp)
 need(j.get('jobId')==jid and j.get('command')==command and j.get('runtimeVersion')==version and j.get('outcome')=='COMPLETED' and j.get('finishedAt')==at and j.get('counts')=={'done':4,'blocked':0,'error':0,'skipped':0},'result mismatch')
 need(s.get('schema')==2 and s.get('version')==version and s.get('id')==jid and s.get('command')==command and s.get('schedule')==schedule and s.get('cursor')==4 and not s.get('inFlight') and s.get('attempt')==0,'checkpoint mismatch')
 steps=j.get('steps',[])
 need(steps==s.get('steps') and j.get('events')==s.get('events') and len(steps)==4 and [(x.get('id'),x.get('command')) for x in steps]==PLAN and all(x.get('status')=='DONE' for x in steps),'step mismatch')
 return {'acc_id':jid,'acc_digest':digest,'finished_utc':at}
def run(row,release,db=rt.DB):
 accepted=validate(row,release)
 lock=ROOT/'Runtime'/'acc-bridge.lock'
 with lock.open('a+b') as f:
  f.seek(0,2)
  if f.tell()==0:f.write(b'0');f.flush()
  f.seek(0)
  try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  except OSError:return {'status':'BUSY','acc_id':accepted['acc_id']}
  try:
   c=rt.connect(db)
   try:
    keys={t:'acc-bridge:'+accepted['acc_id']+':'+t for t in TASKS}
    h=rt.health(c)
    need(h['integrity']=='ok' and h['invalid_result_hashes']==0,'queue integrity')
    need(h['paused'] and not h['counts'].get('running',0),'queue not safely paused; reconcile')
    pending=[dict(x) for x in c.execute("select ikey,status from jobs where status in ('queued','running','uncertain','failed')")]
    need(all(x['ikey'] in keys.values() and x['status']=='queued' for x in pending),'unrelated or exceptional jobs pending')
    results={}
    for task,key in keys.items():
     jid=rt.enqueue(c,task,key)
     item=c.execute('select status,result,digest from jobs where id=?',(jid,)).fetchone()
     if item['status']=='succeeded':
      need(rt.sha(item['result'])==item['digest'],'stored receipt mismatch')
      results[task]={'job_id':jid,'status':'ALREADY_VERIFIED','sha256':item['digest']};continue
     need(item['status']=='queued','uncertain prior job; manual reconciliation')
     # Only the intended queued job may be next.
     first=c.execute("select id from jobs where status='queued' order by created,id limit 1").fetchone()
     need(first and first[0]==jid,'queue order mismatch')
     rt.set_pause(c,False)
     try:out=rt.run_one(c)
     finally:rt.set_pause(c,True)
     if out.get('status')!='succeeded':
      return {**accepted,'status':'WAITING_OR_EXCEPTION','results':results}
     need(out.get('job_id')==jid,'unexpected job execution')
     item=c.execute('select status,result,digest from jobs where id=?',(jid,)).fetchone()
     need(item['status']=='succeeded' and rt.sha(item['result'])==item['digest'],'receipt verification')
     results[task]={'job_id':jid,'status':'VERIFIED','sha256':item['digest']}
    return {**accepted,'status':'VERIFIED','results':results,'worker':'PAUSED'}
   finally:c.close()
  finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def main():
 try:
  env=json.load(sys.stdin)
  need(set(env)=={'row','release'},'envelope scope')
  print(json.dumps(run(env['row'],env['release']),ensure_ascii=True))
 except (ValueError,OSError,KeyError,TypeError) as e:
  print(json.dumps({'status':'BLOCKED','reason':str(e)[:160]}));return 1
 return 0
if __name__=='__main__':raise SystemExit(main())
