// ACC development completion gate. Existing Apps Script CI is the event source;
// existing ACC monitor is the durable observer. No dispatch, new scheduler or write scope.
import {execFileSync} from 'node:child_process';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
export const REPO='khoa412729/Fundamentals', WORKFLOW=445008838, GATE='ACC development completion gate';
const need=(v,m)=>{if(!v)throw Error(m)};
const sha=x=>typeof x==='string'&&/^[a-f0-9]{40}$/.test(x);
const id=x=>Number.isSafeInteger(x)&&x>0;
export function verifyDevelopmentCI(head,run,jobs){
 need(sha(head),'reviewed exact head required');
 if(run===null)return {state:'WAITING_CI',head,complete:false,reason:'no matching push run'};
 need(run?.repository?.full_name===REPO&&run.head_sha===head&&run.workflow_id===WORKFLOW&&run.head_branch==='main'&&run.event==='push'&&id(run.id)&&run.run_attempt===1,'run identity/attempt mismatch');
 const base={head,runId:run.id,workflowId:WORKFLOW,complete:false};
 if(['queued','in_progress','waiting','pending','requested'].includes(run.status))return {...base,state:'WAITING_CI'};
 need(run.status==='completed','unknown run status');
 if(run.conclusion!=='success')return {...base,state:'BLOCKED_CI',conclusion:run.conclusion};
 need(jobs?.total_count===1&&Array.isArray(jobs.jobs)&&jobs.jobs.length===1,'complete job evidence required');
 const j=jobs.jobs[0];
 need(j.run_id===run.id&&j.head_sha===head&&j.run_attempt===1&&j.name==='validate'&&j.status==='completed'&&j.conclusion==='success'&&Array.isArray(j.steps),'job identity or terminal evidence mismatch');
 const gate=j.steps.filter(s=>s.name===GATE);
 need(gate.length===1&&gate[0].status==='completed'&&gate[0].conclusion==='success','completion gate absent or not passed');
 need(j.steps.every(s=>s.status==='completed'&&s.conclusion==='success'),'non-success step');
 return {...base,state:'VERIFIED',complete:true,jobId:j.id,checks:j.steps.length,source:'exact-main push; independent provider readback'};
}
const gh=(...args)=>JSON.parse(execFileSync('gh',args,{encoding:'utf8',timeout:30000,windowsHide:true,stdio:['ignore','pipe','pipe']}));
export function readDevelopmentCI(head){
 need(sha(head),'reviewed exact head required');
 const root='repos/'+REPO;
 const list=gh('api','--method','GET',root+'/actions/workflows/'+WORKFLOW+'/runs?head_sha='+head+'&branch=main&event=push&per_page=100');
 need(Number.isSafeInteger(list.total_count)&&list.total_count===list.workflow_runs?.length&&list.total_count<=1,'ambiguous or incomplete CI run lookup');
 if(!list.total_count)return verifyDevelopmentCI(head,null,null);
 const run=gh('api','--method','GET',root+'/actions/runs/'+list.workflow_runs[0].id);
 const jobs=run.status==='completed'&&run.conclusion==='success'?gh('api','--method','GET',root+'/actions/runs/'+run.id+'/jobs?per_page=100'):null;
 return verifyDevelopmentCI(head,run,jobs);
}
function gate(){
 const e=process.env,head=e.GITHUB_SHA;
 need(e.GITHUB_ACTIONS==='true'&&e.GITHUB_REPOSITORY===REPO&&sha(head)&&['push','pull_request','workflow_dispatch'].includes(e.GITHUB_EVENT_NAME),'unexpected CI context');
 need(execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim()===head,'checkout SHA mismatch');
 console.log(JSON.stringify({classification:'ACC_DEVELOPMENT_GATE',head,event:e.GITHUB_EVENT_NAME,mainPush:e.GITHUB_EVENT_NAME==='push'&&e.GITHUB_REF==='refs/heads/main',state:'CHECKS_PASSED_BEFORE_JOB_FINALIZATION'}));
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{const [mode,head,...rest]=process.argv.slice(2);need(!rest.length,'unexpected arguments');if(mode==='--workflow-gate'&&head===undefined)gate();else if(mode==='--verify-head')console.log(JSON.stringify(readDevelopmentCI(head)));else throw Error('unsupported mode');}catch(e){console.error(e.message);process.exitCode=1;}
}
