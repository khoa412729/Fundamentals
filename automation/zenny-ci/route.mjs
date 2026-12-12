import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {existsSync,writeFileSync,readFileSync,lstatSync,realpathSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {setTimeout as sleep} from 'node:timers/promises';

const repo = 'khoa412729/Fundamentals';
const runner = 'zenny-ci-pilot';
const workflow = 'zenny-ci-v1.1.yml';
const emit = x => console.log(JSON.stringify(x));
export {selectCI as choose} from '../routing-policy.mjs';
import {selectCI as choose} from '../routing-policy.mjs';
const next = (job, elapsed) => {
  if (!job || typeof job.status !== 'string') return 'unknown';
  if (job.status === 'completed') return 'completed';
  if (job.status === 'in_progress') return 'started';
  if (['queued','pending','waiting','requested'].includes(job.status))
    return elapsed >= 90_000 ? 'queue_timeout' : 'wait';
  return 'unknown';
};
function selfTest(){
  const good={name:runner,status:'online',busy:false,labels:[{name:runner}]};
  let n=0;
  const check=(actual,expected)=>{assert.equal(actual,expected);n++;};
  check(choose({runners:[good]}).target,'zenny');
  check(choose({runners:[{...good,status:'offline'}]}).reason,'runner_offline');
  check(choose({runners:[{...good,busy:true}]}).target,'cloud');
  check(choose({runners:[{...good,busy:null}]}).target,'cloud');
  check(choose(null).reason,'probe_unavailable');
  check(choose({runners:[]}).target,'cloud');
  check(choose({runners:[good,good]}).target,'cloud');
  check(choose({runners:[{...good,labels:[]}]}).target,'cloud');
  check(choose({runners:[good]},true).reason,'explicit_cloud');
  check(next({status:'queued'},89_999),'wait');
  check(next({status:'queued'},90_000),'queue_timeout');
  check(next({status:'in_progress'},120_000),'started');
  check(next({status:'completed',conclusion:'failure'},120_000),'completed');
  check(next(null,120_000),'unknown');
  const h='a'.repeat(40),run={id:42,head_sha:h,head_branch:'main',event:'workflow_dispatch',run_attempt:1};
  check(recurringDecision(h,[],false).state,'ADMIT_ONCE');
  check(recurringDecision(h,[],true).state,'HOLD_UNCERTAIN_DISPATCH');
  check(recurringDecision(h,[run],true).state,'OBSERVE_EXISTING');
  check(recurringDecision(h,[run,{...run,id:43}],false).state,'HOLD_MULTIPLE_RUNS');
  assert.throws(()=>recurringDecision(h,[{...run,head_sha:'b'.repeat(40)}],false));n++;
  for(const invalid of [{head_branch:'other'},{event:'push'},{run_attempt:2}]){assert.throws(()=>recurringDecision(h,[{...run,...invalid}],false));n++;}
  emit({classification:'routing policy unit fixtures; not a physical outage',passed:n,total:n});
}
const gh = (...args) => execFileSync('gh',args,{encoding:'utf8',timeout:30_000,windowsHide:true,stdio:['ignore','pipe','pipe']}).trim();
const api = endpoint => JSON.parse(gh('api',endpoint));
const mainSha = () => {
  const s=api('repos/'+repo+'/commits/main').sha;
  if(!/^[a-f0-9]{40}$/.test(s)) throw Error('Unverified main SHA');
  return s;
};
const runState = id => JSON.parse(gh('run','view',String(id),'--repo',repo,'--json','headSha,status,conclusion,jobs,url'));
function dispatch(target, sha, pinned=false){
  if (mainSha() !== sha) throw Error('main moved; no dispatch against a different revision');
  const out=gh('workflow','run',workflow,'--repo',repo,'--ref','main','-f','target='+target,...(pinned?['-f','expected_head='+sha]:[]));
  const match=out.match(/https:\/\/github\.com\/khoa412729\/Fundamentals\/actions\/runs\/(\d+)/);
  if(!match) throw Error('Dispatch returned no identifiable run URL; inspect GitHub before retrying');
  const id=Number(match[1]);
  emit({event:'dispatched',target,id,sha,url:match[0]});
  return id;
}
// Existing GitHub workflow history is the run ledger; a host-local exclusive
// reservation only prevents a second admission after a lost dispatch response.
// No new timer, queue, credential, or automatic retry.
export function recurringDecision(head,runs,reserved){
  if(!/^[a-f0-9]{40}$/.test(head)||!Array.isArray(runs))throw Error('invalid CI evidence');
  if(runs.some(r=>r.head_sha!==head||r.head_branch!=='main'||r.event!=='workflow_dispatch'||r.run_attempt!==1||!Number.isSafeInteger(r.id)||r.id<1))throw Error('run evidence mismatch');
  if(runs.length>1)return {state:'HOLD_MULTIPLE_RUNS'};
  if(runs.length===1)return {state:'OBSERVE_EXISTING',id:runs[0].id};
  if(reserved)return {state:'HOLD_UNCERTAIN_DISPATCH'};
  return {state:'ADMIT_ONCE'};
}
function recurring(head,dir,force,dry){
  if(mainSha()!==head)throw Error('approved main moved');
  const root=resolve(dir);
  const st=lstatSync(root);
  if(!st.isDirectory()||st.isSymbolicLink()||realpathSync(root)!==root)throw Error('canonical host ledger directory required');
  const path=resolve(root,'ci-'+head+'.json');
  const historic=resolve(root,'pilot-'+head+'.reserved.json');
  const data=api('repos/'+repo+'/actions/workflows/'+workflow+'/runs?head_sha='+head+'&per_page=100');
  if(!Number.isSafeInteger(data.total_count)||data.total_count!==data.workflow_runs?.length)throw Error('incomplete run lookup');
  const decision=recurringDecision(head,data.workflow_runs,existsSync(path)||existsSync(historic));
  emit({event:'acc_ci_admission',head,...decision,dryRun:dry});
  if(decision.state==='OBSERVE_EXISTING'){
    const state=runState(decision.id);
    if(state.headSha!==head)throw Error('run identity mismatch');
    emit({event:'acc_ci_observation',id:decision.id,status:state.status,conclusion:state.conclusion,jobs:state.jobs?.map(j=>({name:j.name,status:j.status,conclusion:j.conclusion}))});
    return;
  }
  if(decision.state!=='ADMIT_ONCE')throw Error(decision.state);
  let runners=null;
  if(!force){try{if(api('repos/'+repo+'/actions/permissions/fork-pr-contributor-approval').approval_policy==='all_external_contributors')runners=api('repos/'+repo+'/actions/runners');}catch{/* cloud safe default */}}
  // Public-repository self-hosted runner remains a finite pilot, not a standing security boundary.
  // Cloud is mandatory in recurring mode until a separately reviewed isolation gate exists.
  const route=choose(runners,true);
  emit({event:'acc_ci_route',head,...route,dryRun:dry});
  if(dry)return;
  // Reservation persists even when dispatch fails or its response is lost.
  writeFileSync(path,JSON.stringify({head,target:route.target,reservedUtc:new Date().toISOString()}),{flag:'wx',mode:0o600});
  const id=dispatch(route.target,head,true);
  const receipt=JSON.parse(readFileSync(path,'utf8'));
  emit({event:'acc_ci_reserved',...receipt,id});
}
async function main(){
  const args=process.argv.slice(2);
  if(args.length===1&&args[0]==='--self-test'){selfTest();return;}
  if(args[0]==='--acc-head'){
    if(args.length<3||args.length>5||!args.slice(3).every(a=>['--dry-run','--force-cloud'].includes(a)))throw Error('Use --acc-head <approved main SHA> <existing private host state directory> [--dry-run] [--force-cloud]');
    if(api('user').login!=='khoa412729')throw Error('Owner-authenticated gh required');
    return recurring(args[1],args[2],args.includes('--force-cloud'),args.includes('--dry-run'));
  }
  if(args.some(a=>!['--dry-run','--force-cloud'].includes(a)))throw Error('Unsupported option');
  const force=args.includes('--force-cloud'),dry=args.includes('--dry-run');
  if(api('user').login!=='khoa412729')throw Error('Owner-authenticated gh required; do not store a token in the runner');
  const sha=mainSha();
  let data=null;
  if(!force){
    try {
      // Never select this public-repo pilot if the external-contributor approval guard is absent.
      const policy=api('repos/'+repo+'/actions/permissions/fork-pr-contributor-approval');
      if(policy.approval_policy==='all_external_contributors')
        data=api('repos/'+repo+'/actions/runners');
    } catch { /* fail closed to cloud */ }
  }
  const decision=choose(data,force);
  emit({event:'decision',...decision,sha,dryRun:dry});
  if(dry)return;
  const id=dispatch(decision.target,sha);
  if(decision.target==='cloud')return;
  const start=Date.now();
  while(Date.now()-start<120_000){
    await sleep(5000);
    let state;
    try{state=runState(id);}catch{continue;}
    if(state.headSha!==sha)throw Error('Dispatched revision mismatch; no automatic fallback');
    if(state.status==='completed'){emit({event:'completed',id,conclusion:state.conclusion});return;}
    const job=state.jobs?.find(j=>j.name==='zenny');
    // A queued workflow may not yet have a job record.
    const action=next(job??{status:state.status},Date.now()-start);
    if(action==='started'||action==='completed'){emit({event:'runner_received_job',id,action});return;}
    if(action==='queue_timeout'){
      // Recheck just before cancellation; never suppress a completed test failure.
      const last=runState(id),j=last.jobs?.find(j=>j.name==='zenny');
      if(last.headSha!==sha||last.status==='completed'||next(j??{status:last.status},90_000)!=='queue_timeout'){
        emit({event:'fallback_not_needed_or_uncertain',id});return;
      }
      if(mainSha()!==sha)throw Error('main moved; fallback not dispatched');
      emit({event:'queue_timeout_hold',id,reason:'reconcile existing run before any fallback'});
      return;
    }
  }
  throw Error('Runner state could not be verified within bounded observation; inspect run before retrying');
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main().catch(e=>{console.error(e.message);process.exitCode=1;});
