"""Finite CI-only automation. No ACC/Sheets writes, no new credentials, no arbitrary PR code."""
import argparse,base64,datetime as dt,hashlib,json,msvcrt,sys
from pathlib import Path
import acc_adapter as a
HERE=Path(__file__).resolve().parent
DEADLINE=dt.datetime(2026,12,20,4,0,tzinfo=dt.timezone.utc)
MAX_DISPATCH=3
ADAPTER_PIN='7e7cccb96ccb7751b1c0cdb4698b065a364326b61c2fd1a04d54db504b2ee894'
def need(ok,msg):a.need(ok,msg)
def approved(events,head):
    return any(e.get('type')=='PushEvent' and e.get('actor',{}).get('login')=='khoa412729'
      and e.get('repo',{}).get('name')=='khoa412729/Fundamentals'
      and e.get('payload',{}).get('ref')=='refs/heads/main'
      and e.get('payload',{}).get('head')==head for e in events)
def policy(events,head,used,now):
    if now>=DEADLINE:return 'EXPIRED'
    if used>=MAX_DISPATCH:return 'BUDGET_EXHAUSTED'
    if not approved(events,head):return 'WAIT_OWNER_PUSH_EVIDENCE'
    return 'ADMITTED'
def test():
    h='a'*40
    e={'type':'PushEvent','actor':{'login':'khoa412729'},'repo':{'name':'khoa412729/Fundamentals'},'payload':{'ref':'refs/heads/main','head':h}}
    t=DEADLINE-dt.timedelta(days=1)
    cases=[([e],h,0,t,'ADMITTED'),([],h,0,t,'WAIT_OWNER_PUSH_EVIDENCE'),
      ([{**e,'actor':{'login':'other'}}],h,0,t,'WAIT_OWNER_PUSH_EVIDENCE'),
      ([{**e,'payload':{'ref':'refs/heads/pr','head':h}}],h,0,t,'WAIT_OWNER_PUSH_EVIDENCE'),
      ([e],'b'*40,0,t,'WAIT_OWNER_PUSH_EVIDENCE'),([e],h,3,t,'BUDGET_EXHAUSTED'),
      ([e],h,0,DEADLINE,'EXPIRED')]
    for x,y,z,n,w in cases:need(policy(x,y,z,n)==w,'policy fixture')
    return {'state':'PASS','passed':len(cases),'total':len(cases)}
def run(bridge,router):
    now=dt.datetime.now(dt.timezone.utc)
    need(now<DEADLINE,'authorization expired')
    env=a.read(HERE/'acc-inbox.json');marker=a.read(a.ROOT/'Governance'/'acc-v116-deployment.json')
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
    events=router.api('repos/'+router.REPO+'/events?per_page=100')
    need(isinstance(events,list),'event history invalid')
    state=policy(events,head,used,dt.datetime.now(dt.timezone.utc))
    if state!='ADMITTED':return {**out,'state':state}
    # One new CI per approved SHA and at most 3 reservations for the window.
    a.admission(env,marker,dt.datetime.now(dt.timezone.utc),bridge)
    try:router.exclusive(folder/(head+'.reserved.json'),{'head':head,'acc':acc,'reservedUtc':router.now()})
    except FileExistsError:return {**out,'state':'AUTO_RESERVATION_RECONCILE'}
    ci=router.apply(head,True)
    return {**out,'state':'AUTO_'+ci['state'],'ci':ci,'dispatches':ci['dispatches']}
def main():
    need(hashlib.sha256((HERE/'acc_adapter.py').read_bytes()).hexdigest()==ADAPTER_PIN,'adapter pin changed')
    bridge,router=a.deps()
    if sys.argv[1:]==['test']:return test()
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
