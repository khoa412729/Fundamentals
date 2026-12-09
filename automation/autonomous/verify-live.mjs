import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
import {runtimeProfile} from '../../agent-harness/runtime/compat.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const ev=read('./live-evidence.json'),release=ev.release;
const source=readFileSync(new URL('../apps-script/Code-v0.8.1.gs',import.meta.url),'utf8');
const ctx=vm.createContext({console,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,s)=>Array.from(createHash('sha256').update(s).digest(),b=>b>127?b-256:b)}});
vm.runInContext(source,ctx);
const checks=[];function check(name,fn){fn();checks.push(name)}
check('exact supported source profile',()=>{runtimeProfile(release);assert.equal(release.version,'0.8.1');assert.equal(createHash('sha1').update('blob '+Buffer.byteLength(source)+'\0').update(source).digest('hex'),release.sourceBlob)});
check('independent SHA-256 of all captured monitor rows',()=>{for(const r of ev.monitorRows)assert.equal(createHash('sha256').update(JSON.stringify(r.slice(0,6))).digest('hex'),r[6])});
check('worker replay validates ledger',()=>{ctx.rows=ev.monitorRows;ctx.at=ev.ops[3][1];vm.runInContext('monValidate_(rows,at)',ctx)});
check('two targets autonomously closed without queue insertion',()=>{assert.deepEqual([...new Set(ev.monitorRows.filter(r=>r[4]==='VERIFIED').map(r=>r[1]))].sort(),['fund','rift']);assert.equal(ev.monitorRows.some(r=>r[4]==='RESERVED'),false);assert.equal(ev.bootstrapRows.length,3);assert.deepEqual(ev.bootstrapRows.slice(0,2).map(r=>r.slice(1,4)),[['VERSION','DONE','0.8.1'],['PING','DONE','PONG']]);const legacy=JSON.parse(ev.bootstrapRows[2][3]);assert.equal(ev.bootstrapRows[2][1],'WF_SYSTEM_CHECK');assert.equal(ev.bootstrapRows[2][2],'DONE');assert.equal(legacy.runtimeVersion,'0.8.1');assert.equal(legacy.outcome,'COMPLETED');assert.equal(legacy.counts.done,3);assert.equal(legacy.steps[0].result,'0.8.1');assert.equal(legacy.steps[1].result,'PONG');assert.equal(legacy.steps[2].result.workerTriggers,1);assert.equal(ev.queueCounts.PENDING??0,0);assert.equal(ev.queueCounts.ERROR,13)});
check('exact independent GitHub readback',()=>{const verified=ev.monitorRows.filter(r=>r[4]==='VERIFIED');assert.equal(verified.length,ev.independent.length);verified.forEach((r,i)=>{const a=JSON.parse(r[5]).observation,b=ev.independent[i];assert.equal(a.repository,b.repository);assert.equal(a.workflowId,b.workflowId);assert.equal(a.runId,b.runId);assert.equal(a.headSha,b.headSha);assert.equal(a.branch,b.branch);assert.equal(a.runAttempt,b.runAttempt);assert.equal(a.createdUtc,b.createdUtc);assert.ok(Date.parse(b.updatedUtc)>=Date.parse(a.updatedUtc));if(a.status==='completed'||a.updatedUtc===b.updatedUtc){assert.equal(a.status,b.status);assert.equal(a.conclusion,b.conclusion)}})});
check('control and telemetry',()=>{assert.deepEqual(ev.ops[1],['Worker mode','RUN']);assert.equal(ev.ops[4][1],'OK');assert.equal(String(ev.ops[6][1]),'0');assert.deepEqual(ev.ops[8],['Monitor mode','ON']);assert.ok(ev.ops[9][1].startsWith('CHECKED ')||ev.ops[9][1].startsWith('NO_NEW_ATTEMPT '));assert.equal(ev.dispatchSubmitted,false)});
check('dedup state and quota',()=>{const ids=ev.monitorRows.map(r=>r[0]);assert.equal(new Set(ids).size,ids.length);assert.ok(ev.monitorRows.length<=5000);const counts={};for(const r of ev.monitorRows)counts[r[3].slice(0,10)]=(counts[r[3].slice(0,10)]||0)+2;assert.ok(Object.values(counts).every(n=>n<=240))});
console.log(JSON.stringify({classification:'offline replay of actual autonomous monitor receipts, not a new network test',passed:checks.length,total:checks.length,checks}));
