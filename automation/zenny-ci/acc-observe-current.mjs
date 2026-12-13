import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {choose} from './route.mjs';
import {activeRelease,currentObservationProfile} from '../current-release.mjs';
const repo='khoa412729/Fundamentals', workflow='zenny-ci-v1.1.yml';
const need=(ok,msg)=>{if(!ok)throw Error(msg)};
const sha=x=>typeof x==='string'&&/^[a-f0-9]{40}$/.test(x);
const stamp=x=>typeof x==='string'&&Number.isFinite(Date.parse(x));
const digest=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
export function project(acc,github,now){
  need(stamp(now)&&stamp(acc?.observedUtc),'timestamp');
  const age=Date.parse(now)-Date.parse(acc.observedUtc);
  need(age>=-60_000&&age<=15*60_000,'ACC health stale or future');
  const profile=acc.runtimeVersion==='1.1.1'||(acc.runtimeVersion==='1.1.2'&&acc.revision===16&&acc.sourceBlob==='de513b4301c2652f9eba53a80267b6e25dcc15e4'&&['1.1.1','1.1.2'].includes(acc.receiptVersion))||(acc.runtimeVersion==='1.1.3'&&acc.revision===17&&acc.sourceBlob==='3eef0dee45dd4b98ec7a44157e8594730fb593f7'&&['1.1.1','1.1.2','1.1.3'].includes(acc.receiptVersion))||(acc.runtimeVersion==='1.1.4'&&acc.revision===18&&acc.sourceBlob==='7354e03fcdeb972693bef3f81389d3539b168ed6'&&['1.1.1','1.1.2','1.1.3','1.1.4'].includes(acc.receiptVersion))||(['1.1.6','1.1.7'].includes(acc.runtimeVersion)&&acc.revision===(acc.runtimeVersion==='1.1.6'?20:21)&&acc.sourceBlob===(acc.runtimeVersion==='1.1.6'?'935105b2281f70a78f95c92e52a5a77f54e4fac8':'7e7d9cf056d23dbb75cfe1712c3f2c1127249763')&&['1.1.1','1.1.2','1.1.3','1.1.4','1.1.5','1.1.6',...(acc.runtimeVersion==='1.1.7'?['1.1.7']:[])].includes(acc.receiptVersion));
  need((profile||currentObservationProfile(acc))&&acc.workerMode==='RUN'&&acc.workerStatus==='OK','ACC worker not ready');
  need(acc.command==='JOB_OPS_REVIEW'&&acc.status==='DONE'&&acc.outcome==='COMPLETED'&&acc.done===4&&acc.blocked===0&&acc.error===0&&acc.skipped===0,'ACC receipt not accepted');
  need(/^AUTO-V09-\d{8}$/.test(acc.jobId)&&stamp(acc.processedUtc),'ACC job identity');
  need(Date.parse(acc.processedUtc)<=Date.parse(acc.observedUtc)&&Date.parse(now)-Date.parse(acc.processedUtc)<=36*3600_000,'ACC review too old');
  need(typeof acc.receiptDigest==='string'&&/^[a-f0-9]{64}$/.test(acc.receiptDigest),'receipt digest');
  need(github?.repository===repo&&sha(github.head),'GitHub target');
  const decision=choose(github.approval==='all_external_contributors'?github.runners:null);
  need(Array.isArray(github.runs)&&github.runs.length<=5,'run bound');
  const observations=github.runs.map(r=>{
    need(Number.isSafeInteger(r.id)&&r.id>0&&sha(r.head)&&Array.isArray(r.jobs)&&r.jobs.length<=2,'run identity');
    const jobs=r.jobs.filter(j=>j.name==='zenny'||j.name==='cloud').filter(j=>j.conclusion!=='skipped').map(j=>{
      const checks=(j.steps??[]).filter(s=>/^Check \d\d - /.test(s.name));
      const passed=checks.filter(s=>s.conclusion==='success').length;
      const failed=checks.filter(s=>s.conclusion==='failure').length;
      const expected=33;
      const uniqueChecks=new Set(checks.map(s=>s.name.slice(6,8)));
      let state='UNVERIFIED';
      if(j.status!=='completed')state='RUNNING_OR_QUEUED';
      else if(j.conclusion==='success'&&passed===expected&&checks.length===expected&&uniqueChecks.size===expected&&Array.from({length:33},(_,i)=>String(i+1).padStart(2,'0')).every(n=>uniqueChecks.has(n)))state='CI_PASS';
      else if(failed>0)state='TEST_FAILURE';
      else if(j.conclusion==='failure')state='SETUP_OR_INFRA_FAILURE';
      else if(j.conclusion==='cancelled')state='CANCELLED';
      return {target:j.name,state,passed,failed,expected};
    });
    return {runId:r.id,head:r.head,status:r.status,conclusion:r.conclusion,jobs,currentHead:r.head===github.head};
  });
  const body={classification:'ACC_HOST_READ_ONLY_ZENNY_REVIEW',observedUtc:now,acc:{jobId:acc.jobId,processedUtc:acc.processedUtc,receiptDigest:acc.receiptDigest,healthObservedUtc:acc.observedUtc,version:acc.runtimeVersion},github:{head:github.head,runnerDecision:decision,observations},recommendation:observations.some(r=>r.currentHead&&r.jobs.some(j=>j.state==='TEST_FAILURE'))?'REVIEW_TEST_FAILURE_NO_AUTOMATIC_RETRY':decision.target==='zenny'?'ZENNY_AVAILABLE_OWNER_DISPATCH_ONLY':'CLOUD_RECOMMENDED_OWNER_DISPATCH_ONLY',effects:{dispatches:0,cancellations:0,workerWrites:0,sheetsWrites:0,additionalWorkerGets:0},publicRepoIsolationVerified:false};
  return {...body,digest:digest(body)};
}
function test(){
 const now='2026-12-10T18:20:00.000Z',acc={observedUtc:now,runtimeVersion:'1.1.1',workerMode:'RUN',workerStatus:'OK',command:'JOB_OPS_REVIEW',status:'DONE',outcome:'COMPLETED',done:4,blocked:0,error:0,skipped:0,jobId:'AUTO-V09-20261210',processedUtc:'2026-12-10T00:23:00Z',receiptDigest:'a'.repeat(64)};
 const runner={name:'zenny-ci-pilot',status:'online',busy:false,labels:[{name:'zenny-ci-pilot'}]},head='b'.repeat(40);
 const steps=Array.from({length:33},(_,i)=>({name:'Check '+String(i+1).padStart(2,'0')+' - test',conclusion:'success'}));
 const job={name:'zenny',status:'completed',conclusion:'success',steps},run={id:1,head,status:'completed',conclusion:'success',jobs:[job]},gh={repository:repo,head,approval:'all_external_contributors',runners:{runners:[runner]},runs:[run]};
 let n=0;const eq=(a,b)=>{assert.equal(a,b);n++},throws=f=>{assert.throws(f);n++};
 const p=project(acc,gh,now);eq(p.github.runnerDecision.target,'zenny');eq(p.github.observations[0].jobs[0].state,'CI_PASS');eq(p.effects.dispatches,0);eq(p.effects.additionalWorkerGets,0);
 eq(project(acc,{...gh,approval:'first_time_contributors'},now).github.runnerDecision.target,'cloud');
 eq(project(acc,{...gh,runners:{runners:[{...runner,busy:true}]}},now).github.runnerDecision.target,'cloud');
 eq(project(acc,{...gh,runners:{runners:[{...runner,status:'offline'}]}},now).github.runnerDecision.target,'cloud');
 eq(project(acc,{...gh,runs:[{...run,jobs:[{...job,conclusion:'failure',steps:[{name:'Check 01 - test',conclusion:'failure'}]}]}]},now).recommendation,'REVIEW_TEST_FAILURE_NO_AUTOMATIC_RETRY');
 eq(project(acc,{...gh,runs:[{...run,jobs:[{...job,conclusion:'failure',steps:[]}]}]},now).github.observations[0].jobs[0].state,'SETUP_OR_INFRA_FAILURE');
 eq(project(acc,{...gh,runs:[{...run,jobs:[{...job,steps:steps.slice(1)}]}]},now).github.observations[0].jobs[0].state,'UNVERIFIED');
 throws(()=>project({...acc,status:'PENDING'},gh,now));throws(()=>project({...acc,workerMode:'PAUSE'},gh,now));throws(()=>project({...acc,observedUtc:'2026-12-10T17:00:00Z'},gh,now));throws(()=>project({...acc,jobId:'wrong'},gh,now));throws(()=>project(acc,{...gh,repository:'other/repo'},now));throws(()=>project(acc,{...gh,runs:Array(6).fill(run)},now));const migrated={...acc,runtimeVersion:'1.1.2',revision:16,sourceBlob:'de513b4301c2652f9eba53a80267b6e25dcc15e4',receiptVersion:'1.1.1'};eq(project(migrated,gh,now).acc.version,'1.1.2');throws(()=>project({...migrated,sourceBlob:'0'.repeat(40)},gh,now));throws(()=>project({...migrated,receiptVersion:'1.0.0'},gh,now));const migrated113={...migrated,runtimeVersion:'1.1.3',revision:17,sourceBlob:'3eef0dee45dd4b98ec7a44157e8594730fb593f7',receiptVersion:'1.1.2'};eq(project(migrated113,gh,now).acc.version,'1.1.3');throws(()=>project({...migrated113,revision:16},gh,now));throws(()=>project({...migrated113,sourceBlob:'0'.repeat(40)},gh,now));throws(()=>project({...migrated113,receiptVersion:'1.0.0'},gh,now));const migrated114={...migrated113,runtimeVersion:'1.1.4',revision:18,sourceBlob:'7354e03fcdeb972693bef3f81389d3539b168ed6',receiptVersion:'1.1.4'};
 eq(project(migrated114,gh,now).acc.version,'1.1.4');
 eq(project({...migrated114,receiptVersion:'1.1.3'},gh,now).acc.version,'1.1.4');
 throws(()=>project({...migrated114,revision:17},gh,now));
 throws(()=>project({...migrated114,sourceBlob:'0'.repeat(40)},gh,now));
 eq(project(acc,{...gh,runs:[{...run,jobs:[{...job,steps:[...steps.slice(1),steps[1]]}]}]},now).github.observations[0].jobs[0].state,'UNVERIFIED');
 const release=activeRelease(),current={...acc,runtimeVersion:release.version,revision:release.revision,sourceBlob:release.sourceBlob,receiptVersion:release.version};eq(project(current,gh,now).acc.version,release.version);throws(()=>project({...current,sourceBlob:'0'.repeat(40)},gh,now));throws(()=>project({...current,revision:0},gh,now));eq(p.digest,digest(Object.fromEntries(Object.entries(p).filter(([k])=>k!=='digest'))));console.log(JSON.stringify({classification:'unit fixtures',passed:n,total:n}));
}
const gh=(...args)=>JSON.parse(execFileSync('gh',args,{encoding:'utf8',timeout:30000,windowsHide:true,stdio:['ignore','pipe','pipe']}));
function observe(acc){
 const base='repos/'+repo;
 const head=gh('api',base+'/commits/main').sha;
 let runners=null,approval=null;
 try{approval=gh('api',base+'/actions/permissions/fork-pr-contributor-approval').approval_policy;runners=gh('api',base+'/actions/runners');}catch{/* fail closed */}
 const list=gh('run','list','--repo',repo,'--workflow',workflow,'--limit','3','--json','databaseId,headSha,status,conclusion');
 const runs=list.map(r=>{const d=gh('run','view',String(r.databaseId),'--repo',repo,'--json','headSha,status,conclusion,jobs');need(d.headSha===r.headSha,'run identity changed');return {id:r.databaseId,head:d.headSha,status:d.status,conclusion:d.conclusion,jobs:d.jobs};});
 return project(acc,{repository:repo,head,runners,approval,runs},new Date().toISOString());
}
try{
 const args=process.argv.slice(2);
 if(args.length===1&&args[0]==='--self-test')test();
 else if(args.length===2&&args[0]==='--acc-snapshot')console.log(JSON.stringify(observe(JSON.parse(readFileSync(args[1],'utf8')))));
 else throw Error('Use --self-test or --acc-snapshot <private host file>');
}catch(e){console.error(e.message);process.exitCode=1;}
