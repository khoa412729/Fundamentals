"""ACC v1.1.6 -> CI Router candidate. Host-mediated, one explicit commit, no scheduler."""
import argparse,base64,copy,datetime as dt,hashlib,json,sqlite3,sys
from pathlib import Path
ROOT=Path(r'D:\AI-Workspace')
HERE=Path(__file__).resolve().parent
BASE=ROOT/'Sandbox'/'acc-zenny-relay-v116'
PINS={HERE/'router.py':'27fb902b04d532614892995c635e282d16a10786e94c3694982a5a8f686e2670',BASE/'acc_bridge_v116.py':'f9a810c00cb896fb3a32a41f3c00f687afed35aa7ea4d546b63b2c909954480b',BASE/'run_acc_bridge_v116.py':'208f3b2f7c5cc4b8c90fdda5800ab74182725d30306949030824606c8da3fda9'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=200000,'input file invalid')
    return json.loads(p.read_text(encoding='utf-8-sig'))
def deps():
    for p,h in PINS.items():
        need(p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==h,'source pin mismatch: '+p.name)
    sys.path.insert(0,str(BASE))
    import run_acc_bridge_v116 as bridge
    import router
    return bridge,router
def project_release(r):
    return {k:r[k] for k in ('version','revision','sourceBlob')}
def admission(env,marker,now,bridge):
    e=copy.deepcopy(env)
    e['release']=project_release(e['release'])
    return bridge.validate_admission(e,marker,now)
def verify_receipt(accepted):
    key=accepted['acc_id']
    folder=ROOT/'Logs'/'ACCBridgeReceipts'
    need(read(folder/(key+'.binding.json'))==accepted,'binding mismatch')
    receipt=read(folder/(key+'.verified.json'))
    need(all(receipt.get(k)==v for k,v in accepted.items()) and receipt.get('status')=='VERIFIED' and receipt.get('worker')=='PAUSED','local receipt mismatch')
    tasks=('workspace_verify','knowledge_stats')
    need(set(receipt['results'])==set(tasks),'local tasks mismatch')
    db=ROOT/'Runtime'/'automation-v1.4.sqlite3'
    c=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=5)
    try:
        need(c.execute('PRAGMA quick_check').fetchone()==('ok',),'local queue integrity')
        need(c.execute("SELECT v FROM config WHERE k='paused'").fetchone()==('1',),'local queue not paused')
        need(not c.execute("SELECT 1 FROM jobs WHERE status IN ('running','queued','uncertain','failed') LIMIT 1").fetchone(),'local queue pending')
        for task in tasks:
            x=receipt['results'][task]
            row=c.execute('SELECT ikey,workflow,status,result,digest FROM jobs WHERE id=?',(x['job_id'],)).fetchone()
            need(row and row[:3]==('acc-bridge:'+key+':'+task,task,'succeeded') and hashlib.sha256(row[3].encode()).hexdigest()==row[4]==x['sha256'],'local evidence mismatch')
    finally:c.close()
    return len(tasks)
def live(head,env,marker,bridge,router):
    accepted=admission(env,marker,dt.datetime.now(dt.timezone.utc),bridge)
    count=verify_receipt(accepted)
    release=json.loads(base64.b64decode(router.api('repos/'+router.REPO+'/contents/automation/release.json?ref='+head)['content']))
    need(release==env['release'],'live release mismatch')
    cd=router.api('repos/'+router.REPO+'/actions/runs/'+str(marker['cdRunId']))
    need(cd['status']=='completed' and cd['conclusion']=='success' and cd['path'].split('@')[0]=='.github/workflows/apps-script-cd.yml','deployment not verified')
    result=router.snapshot(head,False)
    return {'state':'ACC_CI_RECONCILED' if result['state']=='ALREADY_VERIFIED' else 'ACC_CI_PLAN_ONLY','acc':accepted,'localJobsVerified':count,'release':marker['release'],'ci':result,'dispatches':0,'sourcePinsVerified':len(PINS)}
def tests(env,marker,bridge):
    import acc_bridge_v116 as b
    t=b.utc(env['health']['observedUtc'])+dt.timedelta(seconds=1)
    accepted=admission(env,marker,t,bridge)
    count=1
    def deny(e,m,at):
        nonlocal count
        try:admission(e,m,at,bridge)
        except (ValueError,KeyError,TypeError):count+=1;return
        raise ValueError('expected denial')
    deny(env,marker,t+dt.timedelta(minutes=11))
    for key,value in [('mode','PAUSE'),('status','ERROR'),('version','1.1.5')]:
        e=copy.deepcopy(env);e['health'][key]=value;deny(e,marker,t)
    for key,value in [('revision',19),('sourceBlob','0'*40)]:
        e=copy.deepcopy(env);e['release'][key]=value;deny(e,marker,t)
    for idx,value in [(0,'wrong'),(1,'JOB_ZALO_READ_SUMMARY'),(2,'PENDING'),(6,'{}')]:
        e=copy.deepcopy(env);e['row'][idx]=value;deny(e,marker,t)
    for key,value in [('cdConclusion','failure'),('manifestUnchanged',False),('sourceReadback','0'*40)]:
        m=copy.deepcopy(marker);m[key]=value;deny(env,m,t)
    return {'state':'PASS','passed':count,'total':14,'localJobsVerified':verify_receipt(accepted)}
def apply_once(head,env,marker,bridge,router):
    # Host must invoke explicitly for one exact commit in the current turn.
    result=live(head,env,marker,bridge,router)
    if result['ci']['state']!='READY':return result
    admission(env,marker,dt.datetime.now(dt.timezone.utc),bridge)
    ci=router.apply(head,False)
    return {**result,'state':'ACC_CI_'+ci['state'],'ci':ci,'dispatches':ci['dispatches']}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('mode',choices=['test','plan','apply-once']);a.add_argument('--head');args=a.parse_args()
    try:
        bridge,router=deps()
        env=read(HERE/'acc-inbox.json');marker=read(ROOT/'Governance'/'acc-v116-deployment.json')
        out=tests(env,marker,bridge) if args.mode=='test' else (apply_once(args.head,env,marker,bridge,router) if args.mode=='apply-once' else live(args.head,env,marker,bridge,router))
        print(json.dumps(out,ensure_ascii=True))
    except (ValueError,KeyError,TypeError,OSError,sqlite3.Error) as e:
        print(json.dumps({'state':'BLOCKED','reason':str(e)[:160]}));sys.exit(1)
