import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {setTimeout as sleep} from 'node:timers/promises';

const repo = 'khoa412729/Fundamentals';
const runner = 'zenny-ci-pilot';
const workflow = 'zenny-ci-v1.1.yml';
const emit = x => console.log(JSON.stringify(x));
export const choose = (data, forceCloud = false) => {
  if (forceCloud) return {target:'cloud',reason:'explicit_cloud'};
  if (!Array.isArray(data?.runners)) return {target:'cloud',reason:'probe_unavailable'};
  const exact = data.runners.filter(r => r.name === runner);
  if (exact.length !== 1) return {target:'cloud',reason:'runner_missing_or_ambiguous'};
  const r = exact[0];
  if (r.status !== 'online') return {target:'cloud',reason:'runner_offline'};
  if (r.busy !== false) return {target:'cloud',reason:'runner_busy_or_unknown'};
  if (!Array.isArray(r.labels) || !r.labels.some(l => l.name === runner))
    return {target:'cloud',reason:'label_mismatch'};
  return {target:'zenny',reason:'runner_online_idle'};
};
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
function dispatch(target, sha){
  if (mainSha() !== sha) throw Error('main moved; no dispatch against a different revision');
  const out=gh('workflow','run',workflow,'--repo',repo,'--ref','main','-f','target='+target);
  const match=out.match(/https:\/\/github\.com\/khoa412729\/Fundamentals\/actions\/runs\/(\d+)/);
  if(!match) throw Error('Dispatch returned no identifiable run URL; inspect GitHub before retrying');
  const id=Number(match[1]);
  emit({event:'dispatched',target,id,sha,url:match[0]});
  return id;
}
async function main(){
  const args=process.argv.slice(2);
  if(args.length===1&&args[0]==='--self-test'){selfTest();return;}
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
      gh('run','cancel',String(id),'--repo',repo);
      emit({event:'queue_cancel_requested',id});
      dispatch('cloud',sha);
      return;
    }
  }
  throw Error('Runner state could not be verified within bounded observation; inspect run before retrying');
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main().catch(e=>{console.error(e.message);process.exitCode=1;});
