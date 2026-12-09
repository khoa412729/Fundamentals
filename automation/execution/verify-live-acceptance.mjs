import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const e=read('./acceptance-live.json'),s=read('../reliability/short-soak-endpoint.json'),b=read('./bootstrap-live.json'),old=read('../reliability/live-evidence.json').legacyTaskRow;
const source=readFileSync(new URL('../apps-script/Code-v1.1.gs',import.meta.url),'utf8');
assert.equal(createHash('sha1').update('blob '+Buffer.byteLength(source)+'\0').update(source).digest('hex'),e.release.sourceBlob);
assert.equal(e.release.revision,14);
const h=Object.fromEntries(e.health),o=Object.fromEntries(e.ops.filter(r=>r.length));
assert.equal(h['Runtime version'],'1.1.0');assert.equal(o['Worker mode'],'RUN');assert.equal(o['Last worker status'],'OK');
assert.deepEqual(e.smoke,b.smoke);assert.deepEqual(e.dailyRows,[old]);
assert.equal(e.smoke[0][3],'1.1.0');assert.equal(e.smoke[1][3],'PONG');
const w=JSON.parse(e.smoke[2][3]);assert.equal(w.outcome,'COMPLETED');assert.equal(w.counts.done,3);assert.equal(w.steps[2].result.workerTriggers,1);
assert.deepEqual(e.queueCounts,{DONE:88,ERROR:13});
const ctx=vm.createContext({s:e,now:o['Last worker UTC'],console,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,x)=>Array.from(createHash('sha256').update(x).digest(),b=>b>127?b-256:b)}});
vm.runInContext(source,ctx);
const actual=JSON.parse(vm.runInContext('(()=>{monAssert_(JSON.stringify(s.monitor[0])===JSON.stringify(MON_HEADERS)&&JSON.stringify(s.archive[0])===JSON.stringify(REL_HEADER));let seed=relEmpty_(),previous="",all=[];for(const row of s.archive.slice(1)){monAssert_(row[1]===previous);const c=relDecode_(row,now);monAssert_(JSON.stringify(c.before)===JSON.stringify(seed));seed=c.after;previous=row[3];all.push(...c.rows)}const active=s.monitor.slice(1),full=monValidate_([...all,...active],now),tail=monValidate_(active,now,seed.total?seed:null);monAssert_(full.reserved===tail.reserved&&JSON.stringify(Array.from(full.last))===JSON.stringify(Array.from(tail.last)));return JSON.stringify({rows:[...all,...active],archived:all.length,reserved:full.reserved,daily:autoTerminal_(s.dailyRows[0])})})()',ctx));
const prefix=[...s.archive.slice(1).flatMap(r=>JSON.parse(r[2]).rows),...s.monitor.slice(1)];
assert.deepEqual(actual.rows.slice(0,prefix.length),prefix);
assert.equal(actual.rows.length,26);assert.equal(actual.archived,6);assert.equal(actual.reserved,52);assert.equal(actual.daily,'COMPLETED');
assert.deepEqual(actual.rows.slice(-2).map(r=>[r[1],r[4],JSON.parse(r[5]).diagnostic]),[['fund','RETRY','TRANSIENT_HTTP'],['rift','RETRY','TRANSIENT_HTTP']]);
assert.equal(h['Reserved GETs UTC day'],'52');assert.equal(h['Exception inbox'],'fund:RETRY:TRANSIENT_HTTP | rift:RETRY:TRANSIENT_HTTP');
console.log('Live limited acceptance replay PASS: 26 ledger receipts; 24 original preserved; legacy task valid; 3 bootstrap commands; 2 transient failures preserved. New autonomous receipt and recovery OPEN.');

// Replay the later production recovery with the same pinned source and validator.
const rec=read('./recovery-v1.1.json');
assert.equal(rec.release.sourceBlob,e.release.sourceBlob);
ctx.s={...rec,dailyRows:e.dailyRows};ctx.now=Object.fromEntries(rec.ops.filter(r=>r.length))['Last worker UTC'];
const recovered=JSON.parse(vm.runInContext('(()=>{monAssert_(JSON.stringify(s.monitor[0])===JSON.stringify(MON_HEADERS)&&JSON.stringify(s.archive[0])===JSON.stringify(REL_HEADER));let seed=relEmpty_(),previous="",all=[];for(const row of s.archive.slice(1)){monAssert_(row[1]===previous);const c=relDecode_(row,now);monAssert_(JSON.stringify(c.before)===JSON.stringify(seed));seed=c.after;previous=row[3];all.push(...c.rows)}const active=s.monitor.slice(1),full=monValidate_([...all,...active],now),tail=monValidate_(active,now,seed.total?seed:null);monAssert_(full.reserved===tail.reserved&&JSON.stringify(Array.from(full.last))===JSON.stringify(Array.from(tail.last)));return JSON.stringify({rows:[...all,...active],archived:all.length,reserved:full.reserved,daily:autoTerminal_(s.dailyRows[0])})})()',ctx));
assert.deepEqual(recovered.rows.slice(0,actual.rows.length),actual.rows);
assert.equal(recovered.rows.length,30);assert.equal(recovered.archived,6);assert.equal(recovered.reserved,60);assert.equal(recovered.daily,'COMPLETED');
assert.deepEqual(rec.queueCounts,e.queueCounts);
const rh=Object.fromEntries(rec.health);assert.equal(rh['Exception inbox'],'NONE');assert.equal(rh['Soak exception cycles'],'3');
for(const target of ['fund','rift']){const one=recovered.rows.find(r=>r[0]===target+'-20261209073000000-1'),two=recovered.rows.find(r=>r[0]===target+'-20261209073000000-2');assert.equal(one[4],'RETRY');assert.equal(two[4],'VERIFIED');assert.equal(one[2],two[2]);assert.equal(JSON.parse(two[5]).outcome,'SUCCESS');assert.ok(Date.parse(JSON.parse(two[5]).finishedUtc)>Date.parse(JSON.parse(one[5]).finishedUtc));}
console.log('Recovery replay PASS: 30 ledger receipts, original 26 preserved, both same-slot retries recovered, 60 reserved GETs. No new execution claimed.');
