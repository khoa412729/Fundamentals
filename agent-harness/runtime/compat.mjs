import {runtimeAdapter} from './adapter.mjs';
import {createRuntimeOS} from './engine.mjs';
import {createHash} from 'node:crypto';
import {verifyDevelopmentCI} from '../../automation/zenny-ci/development-lifecycle.mjs';
const repo='khoa412729/Fundamentals',workbook='1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const profiles=Object.freeze({'0.6.0':'fb97878fe4f2b636df6ac7d908ef2bbd128d36ca','0.7.0':'8b78b5c823af6ece2bc30f699e67ea3a1f7da88a','0.8.0':'1d410f2b2b7668a27e1fc5d4794ebf1ce1b71633','0.8.1':'6e2099c5fa92fb017684a576e6f601ea787cc510','0.9.0':'1f21e76e8b9fbd5505fd4f11379c0fc97113a9f6','1.0.0':'c0372a754e2db3c7c34a6c14bb36a0b74271493e','1.1.0':'4a063e2e8eec3bd9c35c21c698ef54aff5aa4a00','1.1.1':'2ea4af7af21802bd538a029eac9ebfda1f9f9121','1.1.2':'de513b4301c2652f9eba53a80267b6e25dcc15e4','1.1.3':'3eef0dee45dd4b98ec7a44157e8594730fb593f7','1.1.4':'7354e03fcdeb972693bef3f81389d3539b168ed6','1.1.6':'935105b2281f70a78f95c92e52a5a77f54e4fac8','1.1.7':'7e7d9cf056d23dbb75cfe1712c3f2c1127249763','1.1.8':'06abc2e15117911ef0001e04a53cf55f1ae117ec','1.1.9':'04eea8fb139e02cde01cc6b0ff747cc0a202d918','1.1.10':'c0c3a612eea940c5fa3d75e794d798f21b2bf980','1.1.11':'2845dc058512b9087b35cefe599387630f4ac02c','1.1.12':'c4a1046d5f0401f5b8336833922142e939973467'});
const targets={fund:{repository:repo,workflowId:445008838},rift:{repository:'khoa412729/Rift-suite',workflowId:444998482}};
const old=runtimeAdapter(),need=(ok,msg)=>{if(!ok)throw Error(msg)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),sha=x=>typeof x==='string'&&/^[0-9a-f]{40}$/.test(x),utc=x=>typeof x==='string'&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString()===x,blank=x=>x==null||x==='',runId=x=>Number.isSafeInteger(x)&&x>0;
const legacy=['WF_SYSTEM_CHECK','WF_DATA_REVIEW'],github=['GH_READ_FUND','GH_READ_RIFT','JOB_GH_CI_REVIEW','JOB_GH_CROSS_CI'];
export function runtimeProfile(release){need(release&&Object.hasOwn(profiles,release.version)&&profiles[release.version]===release.sourceBlob,'unrecognized release pair');return {version:release.version,sourceBlob:release.sourceBlob};}
function readObservation(x,key){const t=targets[key];need(x&&x.repository===t.repository&&x.workflowId===t.workflowId,'run scope');if(x.status==='NO_RUN'){need(x.conclusion===null,'no run conclusion');return;}need(runId(x.runId)&&sha(x.headSha)&&x.branch==='main'&&Number.isSafeInteger(x.runAttempt)&&x.runAttempt>=1&&Number.isFinite(Date.parse(x.createdUtc))&&Number.isFinite(Date.parse(x.updatedUtc))&&Date.parse(x.updatedUtc)>=Date.parse(x.createdUtc),'run fields');need(['queued','in_progress','completed','waiting','requested','pending'].includes(x.status),'run status');need(x.status==='completed'?['success','failure','cancelled','skipped','timed_out','action_required','neutral','stale','startup_failure'].includes(x.conclusion):x.conclusion===null,'run conclusion');}
function receipt(x,key,head){const t=targets[key];need(x&&x.repository===t.repository&&x.workflowId===t.workflowId&&runId(x.runId)&&x.headSha===head&&sha(head)&&utc(x.submittedUtc),'dispatch receipt');}
function independent(x,r,key){const t=targets[key];need(x&&x.repository?.full_name===t.repository&&x.workflow_id===t.workflowId&&x.id===r.runId&&x.head_sha===r.headSha&&x.head_branch==='main'&&x.event==='workflow_dispatch'&&x.run_attempt===1&&x.status==='completed'&&x.conclusion==='success'&&Date.parse(x.created_at)>=Date.parse(r.submittedUtc)-1000,'independent run readback missing or mismatched');}
function checkpoint(raw,id,command,version){need(typeof raw==='string'&&raw.length<=40000,'checkpoint size');const e=JSON.parse(raw),j=e?.state;need(e?.algorithm==='SHA-256'&&Object.keys(e).length===3&&createHash('sha256').update(JSON.stringify(j)).digest('hex')===e.digest,'checkpoint digest');need(j&&j.schema===2&&j.version===version&&j.id===id&&j.command===command&&j.schedule===''&&Array.isArray(j.steps)&&Array.isArray(j.events)&&j.events.length<=40&&utc(j.createdAt)&&utc(j.nextAt),'checkpoint scope');return j;}
export function compatibleAdapter(release){
 const p=runtimeProfile(release);
 if(p.version==='0.6.0')return old;
 function route(text){const k=String(text).normalize('NFC').trim().toLowerCase();const map={'đọc ci fundamentals':'GH_READ_FUND','đọc ci rift suite':'GH_READ_RIFT','kiểm tra ci hai repository':'JOB_GH_CI_REVIEW','chạy ci xuyên repository':'JOB_GH_CROSS_CI'};if((p.version.startsWith('0.8.')||['0.9.0','1.0.0','1.1.0','1.1.1','1.1.2','1.1.3','1.1.4','1.1.6','1.1.7','1.1.8','1.1.9','1.1.10','1.1.11','1.1.12'].includes(p.version))&&map[k]==='JOB_GH_CROSS_CI')return {kind:'DENIED',reason:'v0.8 monitoring-only'};return Object.hasOwn(map,k)?{kind:'RUNTIME',executor:'apps-script',workbook,command:map[k],requiresOwnerArm:map[k]==='JOB_GH_CROSS_CI'}:old.route(text);}
 function translate(intent,grant){
  need(intent&&intent.releaseBlob===p.sourceBlob&&Array.isArray(intent.commands)&&intent.commands.length>=1&&intent.commands.length<=2&&intent.commands.every(x=>legacy.includes(x.command)||github.includes(x.command)),'v0.7 intent');
  const cross=intent.commands.some(x=>x.command==='JOB_GH_CROSS_CI');
  need(!(p.version.startsWith('0.8.')||['0.9.0','1.0.0','1.1.0','1.1.1','1.1.2','1.1.3','1.1.4','1.1.6','1.1.7','1.1.8','1.1.9','1.1.10','1.1.11','1.1.12'].includes(p.version))||!cross,'v0.8 dispatch disabled');
  need(Object.keys(intent).sort().join(',')===(cross?'approvedHeads,baseline,commands,goal,releaseBlob,repo,workbook':'baseline,commands,goal,releaseBlob,repo,workbook'),'intent shape');
  if(cross)need(intent.commands.length===1&&intent.approvedHeads&&Object.keys(intent.approvedHeads).sort().join(',')==='fund,rift'&&sha(intent.approvedHeads.fund)&&sha(intent.approvedHeads.rift)&&grant?.mode==='acc-submit-cross-ci'&&grant.ownerArmConfirmed===true&&same(grant.approvedHeads,intent.approvedHeads)&&Object.keys(grant).sort().join(',')==='approvedHeads,authorized,goal,mode,origin,ownerArmConfirmed,repo,workbook','explicit cross-CI scope');
  const {approvedHeads,...i}=intent;const {approvedHeads:ignored,ownerArmConfirmed,...g}=grant??{};
  if(!cross)need(Object.keys(grant??{}).sort().join(',')==='authorized,goal,mode,origin,repo,workbook','grant shape');
  const normalized={...i,releaseBlob:profiles['0.6.0'],commands:i.commands.map(c=>{need(Object.keys(c).sort().join(',')==='command,id','command shape');return {...c,command:legacy.includes(c.command)?c.command:'WF_SYSTEM_CHECK'};})};
  const normalizedGrant={...g,mode:cross?'acc-submit-bounded':g.mode};
  old.validate(normalized,normalizedGrant);
  return {normalized,normalizedGrant};
 }
 function rowsFor(intent,rows){need(Array.isArray(rows),'queue');return rows.map((r,i)=>{if(i===0||!Array.isArray(r))return r;const c=intent.commands.find(c=>c.id===r[0]);if(!c)return r;need(r[1]===c.command,'command mismatch');return [r[0],legacy.includes(c.command)?c.command:'WF_SYSTEM_CHECK',...r.slice(2)];});}
 function preflight(intent,grant,ctx){
  const {normalized,normalizedGrant}=translate(intent,grant);
  // Host obtains exact source readback and fresh worker VERSION before new submission; a release pointer alone is insufficient.
  need(ctx?.releaseVersion===p.version&&ctx.releaseBlob===p.sourceBlob&&ctx.verifiedSourceBlob===p.sourceBlob&&ctx.liveVersion===p.version,'live deployment not verified');
  const d=old.preflight(normalized,normalizedGrant,{...ctx,releaseVersion:'0.6.0',releaseBlob:profiles['0.6.0'],rows:rowsFor(intent,ctx.rows)});
  if(d.kind==='SUBMIT')d.requests[0].updateCells.rows.forEach((r,i)=>r.values[1].userEnteredValue.stringValue=intent.commands[i].command);
  return d;
 }
 function legacyReceipt(intent,grant,row,command){
  const {normalized,normalizedGrant}=translate({...intent,commands:[{id:row[0],command}]},grant);
  const adjusted=[...row];if(row[2]==='DONE'){const x=JSON.parse(row[3]);need(x.runtimeVersion===p.version,'legacy worker version');x.runtimeVersion='0.6.0';if(command==='WF_SYSTEM_CHECK'){need(x.steps?.[0]?.result===p.version&&x.steps?.[2]?.result?.runtimeVersion===p.version,'system version');x.steps[0].result='0.6.0';x.steps[2].result.runtimeVersion='0.6.0';}adjusted[3]=JSON.stringify(x);}
  const verified=old.observe(normalized,normalizedGrant,[['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'],adjusted]).receipts[0];
  if(verified.result)verified.result=JSON.parse(row[3]);return verified;
 }
 function ghReceipt(intent,row,proof){
  const [id,c,status,raw,at,schedule,cp]=row;need(blank(schedule),'unexpected schedule');
  const job=c.startsWith('JOB_');const j=job&&!blank(cp)?checkpoint(cp,id,c,p.version):null;
  if(!job)need(blank(cp),'unexpected checkpoint');
  if(status==='PENDING'){need(blank(raw)&&blank(at),'pending output');return {id,status:'WAITING_EXTERNAL'};}
  need(utc(at),'processing timestamp');if(status==='ERROR')return {id,status:'BLOCKED',processedUtc:at};
  need(status==='DONE'&&typeof raw==='string'&&raw.length<=40000,'terminal schema');const x=JSON.parse(raw);
  if(!job){readObservation(x,c==='GH_READ_FUND'?'fund':'rift');return {id,status:'VERIFIED',processedUtc:at,result:x};}
  const cross=c==='JOB_GH_CROSS_CI',plan=cross?[['dispatchfund','GH_DISPATCH_FUND',[],undefined],['pollfund','GH_POLL_FUND',['dispatchfund'],'ghFundSuccess'],['dispatchrift','GH_DISPATCH_RIFT',['pollfund'],undefined],['pollrift','GH_POLL_RIFT',['dispatchrift'],'ghRiftSuccess']]:[['fund','GH_READ_FUND',[],undefined],['rift','GH_READ_RIFT',[],undefined]];
  need(j&&j.cursor===plan.length&&!j.inFlight&&j.attempt===0&&x.jobId===id&&x.command===c&&x.runtimeVersion===p.version&&x.workflow===(cross?'WF_GH_CROSS_CI':'WF_GH_CI_REVIEW')&&x.createdAt===j.createdAt&&x.finishedAt===at&&same(x.steps,j.steps)&&same(x.events,j.events)&&x.steps.length===plan.length&&same(x.steps.map(s=>[s.id,s.command,s.depends,s.gate]),plan),'job identity/checkpoint');
  if(x.outcome==='BLOCKED')return {id,status:'BLOCKED',processedUtc:at};
  need(x.outcome==='COMPLETED'&&x.counts?.done===plan.length&&x.counts.blocked===0&&x.counts.error===0&&x.counts.skipped===0&&x.steps.every(s=>s.status==='DONE'&&Number.isInteger(s.attempts)&&s.attempts>=1&&s.attempts<=3),'job outcome');
  if(cross){for(const [key,i] of [['fund',0],['rift',2]]){const r=x.steps[i].result,v=x.steps[i+1].result;receipt(r,key,intent.approvedHeads[key]);readObservation(v,key);need(v.runId===r.runId&&v.headSha===r.headSha&&v.status==='completed'&&v.conclusion==='success'&&v.runAttempt===1&&Date.parse(v.createdUtc)>=Date.parse(r.submittedUtc)-1000,'poll result mismatch');if(!proof?.[key])return {id,status:'WAITING_VERIFICATION',processedUtc:at};independent(proof[key],r,key);}}else{readObservation(x.steps[0].result,'fund');readObservation(x.steps[1].result,'rift');}
  return {id,status:'VERIFIED',processedUtc:at,result:x};
 }
 function observe(intent,grant,rows,proof){
  const {normalized,normalizedGrant}=translate(intent,grant);
  // Reuse v0.6 queue schema and matching logic via a read-only pending projection, not worker-result substitution for GH.
  const check=rowsFor(intent,rows).map((r,i)=>i&&intent.commands.some(c=>c.id===r[0])?[r[0],r[1],'PENDING','','','','']:r);
  // Explicitly validate original status/formulas before projection.
  need(rows.slice(1).every(r=>Array.isArray(r)&&r.length<=7&&['DONE','ERROR','PENDING'].includes(r[2])&&!r.some(v=>typeof v==='string'&&v.startsWith('='))),'queue row schema');
  const match=old.observe(normalized,normalizedGrant,check);if(match.status==='RECONCILE')return match;
  const receipts=match.receipts.map((m,i)=>{const c=intent.commands[i].command,r=rows[m.row-1];return {...(legacy.includes(c)?legacyReceipt(intent,grant,r,c):ghReceipt(intent,r,proof)),row:m.row};});
  return {status:receipts.every(r=>r.status==='VERIFIED')?'VERIFIED':receipts.some(r=>r.status==='BLOCKED')?'BLOCKED':receipts.some(r=>r.status==='WAITING_VERIFICATION')?'WAITING_VERIFICATION':'WAITING_EXTERNAL',receipts};
 }
 return {route,validate:translate,preflight,observe};
}
// Submission evidence is persisted before observation by the trusted host. No Sheets cell grants authority.
export function reconcileCompatibleReceipt(release,intent,grant,submission,rows,ops,proof){
 const adapter=compatibleAdapter(release);
 need(submission&&submission.releaseBlob===intent.releaseBlob&&submission.goal===intent.goal&&utc(submission.submittedUtc)&&Array.isArray(submission.rows)&&submission.rows.length===intent.commands.length&&submission.rows.every((r,i)=>r.id===intent.commands[i].id&&r.command===intent.commands[i].command&&Number.isInteger(r.row)&&r.row>=2&&r.status==='PENDING'),'submission evidence mismatch');
 const out=adapter.observe(intent,grant,rows,proof);
 if(out.status==='RECONCILE')return out;
 for(let i=0;i<out.receipts.length;i++){const r=out.receipts[i];need(r.row===submission.rows[i].row,'row moved');if(r.processedUtc)need(Date.parse(r.processedUtc)>=Date.parse(submission.submittedUtc),'receipt predates submission');}
 if(out.status==='VERIFIED')need(ops?.[3]?.[0]==='Last worker UTC'&&utc(ops[3][1])&&ops?.[4]?.[0]==='Last worker status'&&ops[4][1]==='OK'&&ops?.[6]?.[0]==='Deferred row errors'&&String(ops[6][1])==='0'&&out.receipts.every(r=>Date.parse(ops[3][1])>=Date.parse(r.processedUtc)),'worker telemetry mismatch');
 return out;
}
export function createCompatibleRuntimeOS(release){const os=createRuntimeOS(),acc=compatibleAdapter(release);return {...os,route:text=>acc.route(text)??os.route(text),runtime:acc,developmentCompletion:(head,run,jobs)=>verifyDevelopmentCI(head,run,jobs)};}
