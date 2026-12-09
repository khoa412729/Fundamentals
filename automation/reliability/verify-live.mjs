import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const cp=read('./checkpoint.json'),ev=read(process.argv[2]||'./activation-readback.json'),prior=read('../orchestration/live-evidence.json');
const src=readFileSync(new URL('../apps-script/Code-v1.0.gs',import.meta.url),'utf8');
const hash=s=>createHash('sha256').update(s,'utf8').digest('hex');
const json=JSON.stringify,eq=(a,b,m)=>assert.equal(json(a),json(b),m);
const ctx=vm.createContext({console,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,s)=>Array.from(createHash('sha256').update(s,'utf8').digest(),b=>b>127?b-256:b)}});
vm.runInContext(src,ctx);
const run=s=>vm.runInContext(s,ctx), checks=[],check=(n,fn)=>{fn();checks.push(n)};
const now=ev.ops[3][1],health=Object.fromEntries(ev.health),archive=ev.archiveRows,active=ev.activeRows;
check('pinned release and CD readback',()=>{assert.equal(ev.release.version,'1.0.0');assert.equal(ev.release.revision,13);assert.equal(createHash('sha1').update('blob '+Buffer.byteLength(src)+'\0').update(src).digest('hex'),ev.release.sourceBlob);assert.equal(ev.sourceReadback.conclusion,'success');assert.equal(ev.sourceReadback.message,'HEAD source synchronized and read back: 1.0.0');assert.equal(ev.sourceReadback.manifestPreserved,true)});
check('activation and unique submissions',()=>{assert.equal(ev.controlsReadback.worker,'RUN');assert.equal(ev.controlsReadback.reliability,'ON');eq(ev.smokeRows.map(r=>r.slice(0,2)),cp.bootstrap);assert.equal(ev.dispatchSubmitted,false)});
check('unchanged v0.9 terminal receipt; replay with v1.0 runtime',()=>{eq(ev.legacyTaskRow,prior.taskRow);const e=JSON.parse(ev.legacyTaskRow[6]);assert.equal(hash(json(e.state)),e.digest);ctx.r=ev.legacyTaskRow;assert.equal(run('autoTerminal_(r)'),'COMPLETED')});
let seed=run('relEmpty_()'),previous='',recovered=[];
check('archive SHA-256 and complete chain replay',()=>{for(const r of archive){assert.equal(r[1],previous);assert.equal(r[3],hash(json(r.slice(0,3))));ctx.r=r;ctx.at=now;const p=run('relDecode_(r,at)');eq(p.before,seed);seed=p.after;previous=r[3];recovered.push(...p.rows)}});
const all=[...recovered,...active];ctx.all=all;ctx.active=active;ctx.seed=archive.length?seed:null;ctx.at=now;
check('reconstructed historical prefix and all receipt SHA-256',()=>{assert.equal(cp.preArchiveRows.length,12);eq(all.slice(0,cp.preArchiveRows.length),cp.preArchiveRows);for(const r of all)assert.equal(hash(json(r.slice(0,6))),r[6]);assert.equal(new Set(all.map(r=>r[0])).size,all.length);run('monValidate_(all,at)')});
check('quota and fingerprint continuity from archive seed',()=>{const full=run('monValidate_(all,at)'),tail=run('monValidate_(active,at,seed)');assert.equal(full.reserved,tail.reserved);eq(Array.from(full.last),Array.from(tail.last));assert.equal(seed.total,recovered.length)});
if(ev.classification==='LIVE_SNAPSHOT_PENDING_OFFLINE_REPLAY'){
 check('three runtime smoke receipts',()=>{eq(ev.smokeRows.slice(0,2).map(r=>r.slice(1,4)),[['VERSION','DONE','1.0.0'],['PING','DONE','PONG']]);const r=ev.smokeRows[2],v=JSON.parse(r[3]);assert.equal(r[2],'DONE');assert.equal(v.runtimeVersion,'1.0.0');assert.equal(v.outcome,'COMPLETED');assert.equal(v.counts.done,3)});
 check('actual archive movement and dashboard',()=>{assert.ok(archive.length>0&&recovered.length>0);assert.equal(health['Runtime version'],'1.0.0');assert.equal(Number(health['Archived chunks']),archive.length);assert.equal(Number(health['Archived attempts']),recovered.length);assert.equal(Number(health['Active monitor rows']),active.length);assert.equal(Number(health['Reserved GETs UTC day']),run('monValidate_(all,at)').reserved);const latest=['fund','rift'].map(k=>active.filter(r=>r[1]===k).at(-1));const issues=[];for(const [i,r] of latest.entries()){const p=JSON.parse(r[5]),state=r[4]==='VERIFIED'?p.outcome:r[4]+':'+(p.diagnostic||p.reason||'RESERVED');assert.equal(health[i===0?'Fundamentals latest':'Rift-suite latest'],state);if(state!=='SUCCESS')issues.push(r[1]+':'+state);else if(Date.parse(health['Worker observed UTC'])-Date.parse(p.finishedUtc)>40*60000)issues.push(r[1]+':STALE');}assert.equal(health['Exception inbox'],issues.join(' | ')||'NONE');assert.equal(health['Daily task status'],ev.legacyTaskRow[0]+' COMPLETED');assert.ok(Number(health['Soak observed cycles'])>=1);assert.equal(ev.ops[4][1],'OK');assert.equal(ev.queueCounts.PENDING??0,0);assert.equal(ev.queueCounts.ERROR,13)});
}
if(ev.recoveryOf){
 const initial=read(ev.recoveryOf),before=[...initial.archiveRows.flatMap(r=>JSON.parse(r[2]).rows),...initial.activeRows],initialHealth=Object.fromEntries(initial.health);
 check('next-slot recovery and runtime audit with original fault preserved',()=>{eq(all.slice(0,before.length),before);assert.equal(initialHealth['Exception inbox'],'fund:RETRY:TRANSIENT_HTTP');const failure=before.filter(r=>r[1]==='fund').at(-1),success=all.filter(r=>r[1]==='fund').at(-1);assert.equal(failure[4],'RETRY');assert.equal(JSON.parse(failure[5]).diagnostic,'TRANSIENT_HTTP');assert.equal(success[4],'VERIFIED');assert.equal(JSON.parse(success[5]).outcome,'SUCCESS');assert.ok(success[2]>failure[2]);assert.equal(health['Exception inbox'],'NONE');assert.ok(health['Archive audit'].startsWith('FULL_CHAIN_VERIFIED '));assert.equal(health['Soak first UTC'],initialHealth['Soak first UTC']);assert.ok(Number(health['Soak exception cycles'])>=1);assert.ok(Number(health['Soak observed cycles'])>=2);assert.equal(health['Soak status'],'COLLECTING_OR_REVIEW')});
}
console.log(JSON.stringify({classification:ev.classification,checks,passed:checks.length,archiveChunks:archive.length,archivedAttempts:recovered.length,totalReceipts:all.length,soak:health['Soak status']||'NOT_STARTED'}));
