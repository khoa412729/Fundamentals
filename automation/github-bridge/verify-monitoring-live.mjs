import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {reconcileCompatibleReceipt} from '../../agent-harness/runtime/compat.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const release={version:'0.7.0',sourceBlob:'8b78b5c823af6ece2bc30f699e67ea3a1f7da88a',preflight:{workbookId:'1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ'}},ev=read('./monitoring-live-evidence.json'),sub=read('./monitoring-smoke-submission.json'),boot=read('./monitoring-bootstrap-submission.json');
const repo='khoa412729/Fundamentals',workbook=release.preflight.workbookId,goal='monitoring-acceptance',header=['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'];
const rows=[header,...ev.historicalRows,...ev.liveRows],checks=[];
function check(name,fn){fn();checks.push(name)}
check('exact six unique IDs and rows',()=>{assert.equal(ev.liveRows.length,6);for(const r of [...boot.rows,...sub.rows]){assert.equal(rows[r.row-1][0],r.id);assert.equal(rows[r.row-1][1],r.command);assert.equal(rows[r.row-1][2],'DONE');assert.equal(rows.filter(x=>x[0]===r.id).length,1)}});
check('live VERSION and PING',()=>{assert.equal(rows[80][3],'0.7.0');assert.equal(rows[81][3],'PONG');assert.ok(Date.parse(rows[80][4])>=Date.parse(boot.submittedUtc));assert.ok(Date.parse(rows[81][4])>=Date.parse(boot.submittedUtc))});
for(const commands of [sub.rows.slice(0,2),sub.rows.slice(2)]){
 const intent={repo,workbook,baseline:ev.baseline,releaseBlob:release.sourceBlob,goal,commands:commands.map(({id,command})=>({id,command}))};
 const grant={authorized:true,goal,mode:'acc-submit-bounded',origin:'user-turn',repo,workbook};
 // Replay already-observed data only. Historical grant is not current authority for writes.
 const result=reconcileCompatibleReceipt(release,intent,grant,{...sub,goal,rows:commands},rows,ev.ops);
 check('real compatible receipt pair '+commands[0].id,()=>assert.equal(result.status,'VERIFIED'));
}
const job=JSON.parse(rows[85][3]),cp=JSON.parse(rows[85][6]);
check('checkpoint SHA-256 independent',()=>assert.equal(createHash('sha256').update(JSON.stringify(cp.state)).digest('hex'),cp.digest));
check('two distinct worker cycles and completed review',()=>{assert.equal(job.outcome,'COMPLETED');assert.equal(job.counts.done,2);assert.equal(job.steps.length,2);const starts=job.events.filter(x=>x.kind==='ATTEMPT_STARTED');assert.equal(starts.length,2);assert.ok(Date.parse(starts[1].atUtc)>Date.parse(starts[0].atUtc));assert.ok(Date.parse(job.finishedAt)>=Date.parse(job.createdAt))});
check('independent exact GitHub run comparison for four reads',()=>{const observed=[JSON.parse(rows[83][3]),JSON.parse(rows[84][3]),...job.steps.map(s=>s.result)];assert.equal(ev.independent.length,4);observed.forEach((o,i)=>{const x=ev.independent[i];assert.equal(o.repository,x.repository);assert.equal(o.workflowId,x.workflowId);assert.equal(o.runId,x.runId);assert.equal(o.headSha,x.headSha);assert.equal(o.branch,x.branch);assert.equal(o.runAttempt,x.runAttempt);assert.equal(o.createdUtc,x.createdUtc);assert.ok(Date.parse(x.updatedUtc)>=Date.parse(o.updatedUtc));if(x.updatedUtc===o.updatedUtc||o.status==='completed'){assert.equal(o.status,x.status);assert.equal(o.conclusion,x.conclusion)}})});
check('no new errors and no pending',()=>{assert.equal(rows.length,86);assert.equal(rows.slice(1).filter(r=>r[2]==='DONE').length,72);assert.equal(rows.slice(1).filter(r=>r[2]==='ERROR').length,13);assert.ok(rows.slice(1).every(r=>['DONE','ERROR'].includes(r[2])));assert.equal(ev.ops[1][1],'RUN');assert.equal(ev.ops[4][1],'OK');assert.equal(String(ev.ops[6][1]),'0')});
check('monitoring only',()=>{assert.ok(ev.liveRows.every(r=>['VERSION','PING','WF_SYSTEM_CHECK','GH_READ_FUND','GH_READ_RIFT','JOB_GH_CI_REVIEW'].includes(r[1])));assert.equal(ev.dispatchSubmitted,false)});
console.log(JSON.stringify({classification:'actual captured live monitoring receipts; offline verification, not a new runtime invocation',passed:checks.length,total:checks.length,checks}));
