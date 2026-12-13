"""Bounded CI router, using the existing owner-authorized GH CLI and workflow.
Read-only by default. One dispatch per exact main SHA; never retry uncertainty."""
import argparse, ctypes, datetime as dt, json, os, re, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REPO='khoa412729/Fundamentals'
WORKFLOW='zenny-ci-v1.1.yml'
BLOB='7b3834ac55289cc4a4ff8c71ac1a11626ac8410c'
GH=r'C:\Program Files\GitHub CLI\gh.exe'
RUNNER='zenny-ci-pilot'
def need(ok,msg):
    if not ok: raise ValueError(msg)
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def gh(*args):
    p=subprocess.run([GH,*args],capture_output=True,encoding='utf-8',errors='replace',timeout=30)
    need(p.returncode==0 and len(p.stdout)<2000000,'GitHub operation unavailable or uncertain')
    return p.stdout.strip()
def api(path):return json.loads(gh('api',path))
def exact(job):
    checks=[s for s in job.get('steps',[]) if re.match(r'^Check \d\d - ',s.get('name',''))]
    return (job.get('status')=='completed' and job.get('conclusion')=='success'
        and sorted(int(s['name'][6:8]) for s in checks)==list(range(1,34))
        and all(s.get('conclusion')=='success' for s in checks)
        and (job.get('name')!='zenny' or any(s.get('name')=='Verify dedicated Windows service' and s.get('conclusion')=='success' for s in job.get('steps',[]))))
def choose(runs,runner,resource,reserved,allow_cloud):
    if any(r['status']!='completed' for r in runs):return 'WAIT_ACTIVE_RUN',None
    if any(r['conclusion'] not in ('success','skipped') for r in runs):return 'BLOCKED_PRIOR_FAILURE',None
    for r in runs:
        for j in r['jobs']:
            if j.get('name') in ('zenny','cloud') and exact(j):
                return 'ALREADY_VERIFIED',j['name']
    if runs:return 'BLOCKED_UNVERIFIED_HISTORY',None
    if reserved:return 'RESERVED_RECONCILE',None
    if runner.get('status')=='online' and runner.get('busy') is False and resource:return 'READY','zenny'
    if runner.get('status')=='online' and runner.get('busy') is True:return 'WAIT_BUSY',None
    if runner.get('status') not in ('online','offline'):return 'BLOCKED_UNKNOWN_RUNNER',None
    if allow_cloud:return 'READY','cloud'
    return 'WAIT_ZENNY_OR_CLOUD_GRANT',None
def resources():
    class Mem(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ('total','avail','page','availpage','virtual','availvirtual','extended')]
    class Power(ctypes.Structure):
        _fields_=[('ac',ctypes.c_ubyte),('flag',ctypes.c_ubyte),('percent',ctypes.c_ubyte),('reserved',ctypes.c_ubyte),('life',ctypes.c_ulong),('full',ctypes.c_ulong)]
    m=Mem();m.length=ctypes.sizeof(m);p=Power()
    need(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) and ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p)),'resource observation failed')
    return {'availableMiB':m.avail//1048576,'memoryLoad':m.load,'ac':p.ac,'ok':m.avail>=2*1024**3 and m.load<=85 and p.ac==1}
def snapshot(head,allow_cloud):
    need(re.fullmatch(r'[a-f0-9]{40}',head or ''),'exact SHA required')
    need(api('user').get('login')=='khoa412729','owner mismatch')
    need(api('repos/'+REPO+'/commits/main').get('sha')==head,'main changed')
    need(api('repos/'+REPO+'/contents/.github/workflows/'+WORKFLOW+'?ref='+head).get('sha')==BLOB,'workflow pin changed')
    raw=api('repos/'+REPO+'/actions/runners?per_page=100')
    need(isinstance(raw.get('total_count'),int) and raw['total_count']<=100,'runner inventory incomplete')
    rr=[r for r in raw['runners'] if r.get('name')==RUNNER]
    need(len(rr)==1 and RUNNER in [x['name'] for x in rr[0]['labels']],'runner identity mismatch')
    runner={k:rr[0].get(k) for k in ('name','status','busy')}
    raw=api('repos/'+REPO+'/actions/workflows/'+WORKFLOW+'/runs?head_sha='+head+'&per_page=30')
    need(isinstance(raw.get('total_count'),int) and raw['total_count']<=30,'history incomplete')
    runs=[]
    for r in raw['workflow_runs']:
        need(r.get('head_sha')==head and r.get('head_branch')=='main','run identity mismatch')
        j=api('repos/'+REPO+'/actions/runs/'+str(r['id'])+'/jobs?per_page=30')
        need(j.get('total_count',100)<=30,'jobs incomplete')
        runs.append(dict(id=r['id'],status=r['status'],conclusion=r['conclusion'],jobs=j['jobs']))
    resource=resources()
    reserved=(ROOT/'receipts'/f'{head}.reserved.json').exists()
    state,target=choose(runs,runner,resource['ok'],reserved,allow_cloud)
    evidence=[{'runId':r['id'],'jobId':j['id'],'target':j['name'],'successfulSteps':33} for r in runs for j in r['jobs'] if j.get('name') in ('zenny','cloud') and exact(j)]
    return dict(state=state,target=target,head=head,runner=runner,resources=resource,runIds=[r['id'] for r in runs],evidence=evidence,observedUtc=now(),dispatches=0,cloudAllowed=allow_cloud)
def exclusive(path,obj):
    with path.open('x',encoding='utf-8') as f:
        json.dump(obj,f,sort_keys=True);f.flush();os.fsync(f.fileno())
def apply(head,allow_cloud):
    s=snapshot(head,allow_cloud)
    if s['state']!='READY':return s
    s=snapshot(head,allow_cloud)
    if s['state']!='READY':return s
    folder=ROOT/'receipts';folder.mkdir(exist_ok=True)
    try:exclusive(folder/f'{head}.reserved.json',s)
    except FileExistsError:return {**s,'state':'RESERVED_RECONCILE'}
    try:
        out=gh('workflow','run',WORKFLOW,'--repo',REPO,'--ref','main','-f','target='+s['target'],'-f','expected_head='+head)
        m=re.fullmatch(r'https://github\.com/khoa412729/Fundamentals/actions/runs/(\d+)',out)
        need(m is not None,'dispatch response uncertain')
        result={**s,'state':'DISPATCHED','dispatches':1,'runId':int(m[1])}
        exclusive(folder/f'{head}.dispatch.json',result)
        return result
    except (ValueError,OSError,subprocess.SubprocessError):
        return {**s,'state':'DISPATCH_UNCERTAIN_RECONCILE','reservationConsumed':True}
def self_test():
    z={'status':'online','busy':False};b={'status':'online','busy':True};o={'status':'offline','busy':False}
    steps=[{'name':f'Check {i:02} - fixture','conclusion':'success'} for i in range(1,34)]
    job={'name':'zenny','status':'completed','conclusion':'success','steps':steps+[{'name':'Verify dedicated Windows service','conclusion':'success'}]}
    r={'status':'completed','conclusion':'success','jobs':[job]}
    cases=[
        ([],z,True,False,False,('READY','zenny')),
        ([],o,True,False,True,('READY','cloud')),
        ([],o,True,False,False,('WAIT_ZENNY_OR_CLOUD_GRANT',None)),
        ([],b,True,False,True,('WAIT_BUSY',None)),
        ([],z,False,False,True,('READY','cloud')),
        ([],z,False,False,False,('WAIT_ZENNY_OR_CLOUD_GRANT',None)),
        ([],{},True,False,True,('BLOCKED_UNKNOWN_RUNNER',None)),
        ([],z,True,True,True,('RESERVED_RECONCILE',None)),
        ([r],z,True,False,True,('ALREADY_VERIFIED','zenny')),
        ([{**r,'status':'in_progress'}],z,True,False,True,('WAIT_ACTIVE_RUN',None)),
        ([{**r,'conclusion':'failure'}],z,True,False,True,('BLOCKED_PRIOR_FAILURE',None)),
        ([{**r,'jobs':[]}],z,True,False,True,('BLOCKED_UNVERIFIED_HISTORY',None)),
        ([{**r,'jobs':[{**job,'steps':steps}]}],z,True,False,True,('BLOCKED_UNVERIFIED_HISTORY',None)),
        ([{**r,'jobs':[{**job,'steps':job['steps'][:-2]+job['steps'][-1:]}]}],z,True,False,True,('BLOCKED_UNVERIFIED_HISTORY',None)),
        ([{**r,'jobs':[{**job,'name':'cloud','steps':steps}]}],o,True,False,True,('ALREADY_VERIFIED','cloud'))]
    for *args,want in cases:need(choose(*args)==want,'policy fixture failure')
    import tempfile
    with tempfile.TemporaryDirectory() as f:
        p=Path(f)/'test';exclusive(p,{'a':1})
        try:exclusive(p,{'a':2})
        except FileExistsError:pass
        else:raise ValueError('duplicate reservation')
        need(json.loads(p.read_text())=={'a':1},'reservation changed')
    return {'state':'PASS','passed':len(cases)+2,'total':len(cases)+2}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['test','plan','apply']);ap.add_argument('--head');ap.add_argument('--allow-cloud',action='store_true');a=ap.parse_args()
    try:
        if a.mode=='test':result=self_test()
        else:
            head=a.head or (api('repos/'+REPO+'/commits/main')['sha'] if a.mode=='plan' else None)
            result=snapshot(head,a.allow_cloud) if a.mode=='plan' else apply(head,a.allow_cloud)
        print(json.dumps(result,ensure_ascii=True))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print(json.dumps({'state':'BLOCKED','reason':str(e)[:180]}));sys.exit(1)
