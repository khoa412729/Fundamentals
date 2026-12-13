"""Finite CI-only automation. No ACC/Sheets writes, no new credentials, no arbitrary PR code."""
import argparse,base64,datetime as dt,hashlib,json,msvcrt,re,sys
from pathlib import Path
import acc_adapter_v118 as a
HERE=Path(__file__).resolve().parent
DEADLINE=dt.datetime(2026,12,20,4,0,tzinfo=dt.timezone.utc)
MAX_DISPATCH=3
ADAPTER_PIN='bf8bbf1f3fccc7f3fd9509bb7434947214c25c6f1ffe75d8dea3b58ebe510376'
def need(ok,msg):a.need(ok,msg)
OWNER='khoa412729'
REPO='khoa412729/Fundamentals'
PUSH_WORKFLOW_ID=445008838
PUSH_WORKFLOW_PATH='.github/workflows/apps-script-ci.yml'
PUSH_WORKFLOW_BLOB='fa875d4b50392626452801d3c6c6c5cb4f3a41b3'
def approved(data,head):
    if not re.fullmatch(r'[a-f0-9]{40}',head or ''):return False
    if not isinstance(data,dict):return False
    rows=data.get('workflow_runs')
    if type(data.get('total_count')) is not int or data['total_count']!=1 or not isinstance(rows,list) or len(rows)!=1:return False
    r=rows[0]
    if not isinstance(r,dict):return False
    return (type(r.get('id')) is int and r['id']>0
      and r.get('workflow_id')==PUSH_WORKFLOW_ID and r.get('path')==PUSH_WORKFLOW_PATH
      and (r.get('repository') or {}).get('full_name')==REPO
      and (r.get('head_repository') or {}).get('full_name')==REPO
      and r.get('event')=='push' and r.get('head_branch')=='main'
      and r.get('head_sha')==head and type(r.get('run_attempt')) is int and r['run_attempt']==1
      and (r.get('actor') or {}).get('login')==OWNER
      and (r.get('triggering_actor') or {}).get('login')==OWNER
      and r.get('status')=='completed' and r.get('conclusion')=='success')
def policy(data,head,used,now):
    if now>=DEADLINE:return 'EXPIRED'
    if used>=MAX_DISPATCH:return 'BUDGET_EXHAUSTED'
    if not approved(data,head):return 'WAIT_OWNER_PUSH_EVIDENCE'
    return 'ADMITTED'
def owner_evidence(router,head):
    need(router.api('repos/'+REPO+'/contents/'+PUSH_WORKFLOW_PATH+'?ref='+head).get('sha')==PUSH_WORKFLOW_BLOB,'push workflow pin changed')
    data=router.api('repos/'+REPO+'/actions/workflows/'+str(PUSH_WORKFLOW_ID)+'/runs?head_sha='+head+'&event=push&branch=main&per_page=30')
    if not approved(data,head):return data
    # Independent detailed readback, exact run identity and terminal gate.
    rid=data['workflow_runs'][0]['id']
    detail=router.api('repos/'+REPO+'/actions/runs/'+str(rid))
    if detail.get('id')!=rid or not approved({'total_count':1,'workflow_runs':[detail]},head):return {}
    jobs=router.api('repos/'+REPO+'/actions/runs/'+str(rid)+'/jobs?per_page=30')
    rows=jobs.get('jobs')
    if jobs.get('total_count')!=1 or not isinstance(rows,list) or len(rows)!=1:return {}
    j=rows[0]
    if j.get('run_id')!=rid or j.get('name')!='validate' or j.get('status')!='completed' or j.get('conclusion')!='success':return {}
    steps=j.get('steps') or []
    gates=[s for s in steps if s.get('name')=='ACC development completion gate']
    if len(gates)!=1 or gates[0].get('status')!='completed' or gates[0].get('conclusion')!='success':return {}
    return data
def test():
    h='a'*40
    r={'id':1,'workflow_id':PUSH_WORKFLOW_ID,'path':PUSH_WORKFLOW_PATH,'repository':{'full_name':REPO},'head_repository':{'full_name':REPO},'event':'push','head_branch':'main','head_sha':h,'run_attempt':1,'actor':{'login':OWNER},'triggering_actor':{'login':OWNER},'status':'completed','conclusion':'success'}
    def pack(*rows):return {'total_count':len(rows),'workflow_runs':list(rows)}
    t=DEADLINE-dt.timedelta(days=1)
    cases=[(pack(r),h,0,t,'ADMITTED'),(pack(),h,0,t,'WAIT_OWNER_PUSH_EVIDENCE'),(pack(r,r),h,0,t,'WAIT_OWNER_PUSH_EVIDENCE'),
      (pack(r),'b'*40,0,t,'WAIT_OWNER_PUSH_EVIDENCE'),(pack(r),h,3,t,'BUDGET_EXHAUSTED'),(pack(r),h,0,DEADLINE,'EXPIRED'),
      ({'total_count':2,'workflow_runs':[r]},h,0,t,'WAIT_OWNER_PUSH_EVIDENCE')]
    for k,v in [('actor',{'login':'other'}),('triggering_actor',{'login':'other'}),('event','pull_request'),('event','workflow_dispatch'),('head_branch','other'),('run_attempt',2),('workflow_id',0),('path','other'),('repository',{'full_name':'fork/repo'}),('head_repository',{'full_name':'fork/repo'}),('status','in_progress'),('conclusion','failure'),('id',0)]:
        cases.append((pack({**r,k:v}),h,0,t,'WAIT_OWNER_PUSH_EVIDENCE'))
    for x,y,z,n,w in cases:need(policy(x,y,z,n)==w,'policy fixture')
    job={'run_id':1,'name':'validate','status':'completed','conclusion':'success','steps':[{'name':'ACC development completion gate','status':'completed','conclusion':'success'}]}
    class Probe:
        def __init__(self,detail=r,jobs=None,blob=PUSH_WORKFLOW_BLOB):
            self.detail=detail;self.jobs=jobs if jobs is not None else {'total_count':1,'jobs':[job]};self.blob=blob
        def api(self,path):
            if '/contents/' in path:return {'sha':self.blob}
            if '/workflows/' in path:return pack(r)
            if path.endswith('/jobs?per_page=30'):return self.jobs
            if path.endswith('/runs/1'):return self.detail
            raise ValueError('unexpected endpoint')
    probes=[(Probe(),True),(Probe(detail={**r,'id':2}),False),(Probe(detail={**r,'triggering_actor':{'login':'other'}}),False),(Probe(jobs={'total_count':0,'jobs':[]}),False),(Probe(jobs={'total_count':1,'jobs':[{**job,'steps':[]}]}),False),(Probe(jobs={'total_count':1,'jobs':[{**job,'run_id':2}]}),False)]
    for p,w in probes:need(approved(owner_evidence(p,h),h)==w,'provider proof fixture')
    try:owner_evidence(Probe(blob='0'*40),h)
    except ValueError:pass
    else:raise ValueError('workflow pin fixture')
    return {'state':'PASS','passed':len(cases)+len(probes)+1,'total':len(cases)+len(probes)+1}
def run(bridge,router):
    now=dt.datetime.now(dt.timezone.utc)
    need(now<DEADLINE,'authorization expired')
    env=a.read(HERE/'acc-inbox.json');marker=a.read(a.ROOT/'Governance'/('acc-v118-deployment.json' if a.old.project_release(env['release'])==a.PROFILE else 'acc-v116-deployment.json'))
    acc=a.admission(env,marker,now,bridge)
    head=router.api('repos/'+router.REPO+'/commits/main')['sha']
    rel=json.loads(base64.b64decode(router.api('repos/'+router.REPO+'/contents/automation/release.json?ref='+head)['content']))
    need(rel==env['release'],'release changed')
    cd=router.api('repos/'+router.REPO+'/actions/runs/'+str(marker['cdRunId']))
    need(cd['status']=='completed' and cd['conclusion']=='success' and cd['path'].split('@')[0]=='.github/workflows/apps-script-cd.yml','CD evidence')
    repo=router.api('repos/'+router.REPO)
    need(repo.get('private') is False and repo.get('default_branch')=='main','public-main policy changed')
    # CI-only gate: independent of unrelated daily local knowledge jobs.
    s=router.snapshot(head,True)
    out={'acc':acc,'release':marker['release'],'head':head,'ci':s,'dispatches':0,'expiresUtc':DEADLINE.isoformat()}
    if s['state']!='READY':return {**out,'state':'AUTO_'+s['state']}
    folder=HERE/'auto-budget';folder.mkdir(exist_ok=True)
    used=len(list(folder.glob('*.reserved.json')))
    evidence=owner_evidence(router,head)
    state=policy(evidence,head,used,dt.datetime.now(dt.timezone.utc))
    if state!='ADMITTED':return {**out,'state':state}
    out['ownerPushRunId']=evidence['workflow_runs'][0]['id']
    # One new CI per approved SHA and at most 3 reservations for the window.
    a.admission(env,marker,dt.datetime.now(dt.timezone.utc),bridge)
    fresh=owner_evidence(router,head)
    if policy(fresh,head,used,dt.datetime.now(dt.timezone.utc))!='ADMITTED' or fresh['workflow_runs'][0]['id']!=out['ownerPushRunId']:return {**out,'state':'WAIT_OWNER_PUSH_EVIDENCE'}
    try:router.exclusive(folder/(head+'.reserved.json'),{'head':head,'acc':acc,'reservedUtc':router.now()})
    except FileExistsError:return {**out,'state':'AUTO_RESERVATION_RECONCILE'}
    ci=router.apply(head,True)
    return {**out,'state':'AUTO_'+ci['state'],'ci':ci,'dispatches':ci['dispatches']}
def main():
    need(hashlib.sha256((HERE/'acc_adapter_v118.py').read_bytes()).hexdigest()==ADAPTER_PIN,'adapter pin changed')
    bridge,router=a.deps()
    if sys.argv[1:]==['test']:return test()
    if sys.argv[1:]==['proof']:
        head=router.api('repos/'+REPO+'/commits/main')['sha']
        data=owner_evidence(router,head)
        return {'state':'OWNER_PUSH_VERIFIED' if approved(data,head) else 'WAIT_OWNER_PUSH_EVIDENCE','head':head,'runId':data['workflow_runs'][0]['id'] if approved(data,head) else None,'dispatches':0}
    need(sys.argv[1:]==['run'],'unsupported mode')
    with (HERE/'auto.lock').open('a+b') as f:
        f.seek(0,2)
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return {'state':'AUTO_BUSY','dispatches':0}
        try:return run(bridge,router)
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
if __name__=='__main__':
    try:print(json.dumps(main(),ensure_ascii=True))
    except Exception as e:print(json.dumps({'state':'BLOCKED','reason':str(e)[:160]}));sys.exit(1)
