import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const b=read('./run-now-live.json'),s=read('./scheduled-live.json'),e=read('./soak-v1.1.1-endpoint.json');
const source=readFileSync(new URL('../apps-script/Code-v1.1.1.gs',import.meta.url),'utf8');
const blob=x=>createHash('sha1').update('blob '+Buffer.byteLength(x)+'\0').update(x).digest('hex');
for(const [p,pin] of [['./run-now-live.json',e.anchorBlob],['./scheduled-live.json',e.interimBlob]])assert.equal(blob(readFileSync(new URL(p,import.meta.url),'utf8')),pin);
assert.equal(blob(source),'2ea4af7af21802bd538a029eac9ebfda1f9f9121');
assert.equal(e.release.sourceBlob,blob(source));assert.equal(e.release.revision,15);assert.deepEqual(e.release,b.release);assert.deepEqual(e.release,s.release);
assert.equal(e.repository,'khoa412729/Fundamentals');assert.equal(e.workbookId,'1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ');
assert.deepEqual(e.dailyRows,s.dailyRows);assert.deepEqual(e.manualRow,b.manualRow);assert.deepEqual(e.queueCounts,{DONE:93,ERROR:13});
const slot=t=>Math.floor(Date.parse(t)/300000),utc=t=>typeof t==='string'&&new Date(t).toISOString()===t,n=(h,k)=>{assert.match(h[k],/^\d+$/);return Number(h[k])};
function parse(x,completeAudit){
 const h=Object.fromEntries(x.health),o=Object.fromEntries(x.ops.filter(r=>r.length));
 const first=h['Soak first UTC'],last=h['Soak last UTC'],worker=o['Last worker UTC'];
 assert.equal(h['Runtime version'],'1.1.1');assert.ok(utc(first)&&utc(last)&&utc(worker));assert.equal(h['Worker observed UTC'],last);
 assert.ok(Date.parse(worker)>=Date.parse(last)&&Date.parse(worker)-Date.parse(last)<300000);
 const cycles=n(h,'Soak observed cycles'),gaps=n(h,'Soak gap count'),exceptions=n(h,'Soak exception cycles');
 assert.equal(cycles+gaps,slot(last)-slot(first)+1);
 assert.equal(o['Worker mode'],'RUN');assert.equal(o['Last worker status'],'OK');assert.equal(o['Deferred row errors'],'0');
 for(const key of ['Monitor mode','Task mode','Reliability mode'])assert.equal(o[key],'ON');
 assert.equal(h['Exception inbox'],'NONE');assert.equal(h['Fundamentals latest'],'SUCCESS');assert.equal(h['Rift-suite latest'],'SUCCESS');
 assert.equal(h['Daily task status'],o['Task status']);assert.match(o['Task status'],/ COMPLETED$/);
 assert.equal(h['Archive status'],o['Reliability status']);assert.match(h['Archive status'],/^ARCHIVE_(READY|VERIFIED_([1-9]|[12]\d|3[0-2]))$/);
 if(completeAudit){assert.match(h['Archive audit'],/^FULL_CHAIN_VERIFIED /);const t=h['Archive audit'].slice(20);assert.ok(utc(t)&&Date.parse(last)>=Date.parse(t)&&Date.parse(last)-Date.parse(t)<3600000)}
 assert.ok(n(h,'Queue rows')<900&&n(h,'Active monitor rows')<4500&&n(h,'Archived chunks')<1800&&n(h,'Reserved GETs UTC day')<=240);
 assert.equal(n(h,'Active monitor rows'),x.monitor.length-1);assert.equal(n(h,'Archived chunks'),x.archive.length-1);
 return {first,last,worker,cycles,gaps,exceptions,h};
}
const a=parse(b,true),m=parse(s,false),z=parse(e,true);
assert.equal(a.first,m.first);assert.equal(a.first,z.first);
for(const [p,q] of [[a,m],[m,z]]){assert.ok(q.cycles>=p.cycles&&q.gaps>=p.gaps&&q.exceptions>=p.exceptions);assert.equal(q.cycles-p.cycles+q.gaps-p.gaps,slot(q.last)-slot(p.last))}
const elapsedMs=Date.parse(z.last)-Date.parse(a.last),cycles=z.cycles-a.cycles,gaps=z.gaps-a.gaps,exceptions=z.exceptions-a.exceptions;
assert.ok(elapsedMs>=86400000&&cycles>=276&&gaps<=12&&exceptions===0);
assert.deepEqual({elapsedMs,cycles,gaps,exceptions},{elapsedMs:101998665,cycles:339,gaps:1,exceptions:0});
const ctx=vm.createContext({s:e,now:z.worker,console,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,x)=>Array.from(createHash('sha256').update(x).digest(),v=>v>127?v-256:v)}});
vm.runInContext(source,ctx);
assert.equal(vm.runInContext('s.dailyRows.every(r=>autoIdentity_(r[0],r[5])&&autoTerminal_(r)==="COMPLETED")',ctx),true);
const full=JSON.parse(vm.runInContext('(()=>{monAssert_(JSON.stringify(s.monitor[0])===JSON.stringify(MON_HEADERS)&&JSON.stringify(s.archive[0])===JSON.stringify(REL_HEADER));let seed=relEmpty_(),previous="",all=[];for(const row of s.archive.slice(1)){monAssert_(row[1]===previous);const c=relDecode_(row,now);monAssert_(JSON.stringify(c.before)===JSON.stringify(seed));seed=c.after;previous=row[3];all.push(...c.rows)}const active=s.monitor.slice(1),whole=monValidate_([...all,...active],now),tail=monValidate_(active,now,seed.total?seed:null);monAssert_(whole.reserved===tail.reserved&&JSON.stringify(Array.from(whole.last))===JSON.stringify(Array.from(tail.last)));return JSON.stringify({rows:[...all,...active],reserved:whole.reserved,archived:all.length})})()',ctx));
for(const p of [b,s]){const rows=[...p.archive.slice(1).flatMap(r=>JSON.parse(r[2]).rows),...p.monitor.slice(1)];assert.deepEqual(full.rows.slice(0,rows.length),rows);assert.deepEqual(e.archive.slice(0,p.archive.length),p.archive)}
assert.equal(full.rows.length,144);assert.equal(full.archived,134);assert.equal(full.reserved,104);
assert.equal(full.archived,n(z.h,'Archived attempts'));assert.equal(full.reserved,n(z.h,'Reserved GETs UTC day'));
assert.equal(full.rows.length-full.archived,e.monitor.length-1);
assert.equal(full.rows.slice(-2).every(r=>r[4]==='VERIFIED'&&JSON.parse(r[5]).outcome==='SUCCESS'),true);
console.log('FINAL V1.1.1 SOAK REPLAY PASS '+JSON.stringify({elapsedMs,cycles,gaps,exceptions,ledgerRows:full.rows.length,archived:full.archived,reservedGets:full.reserved,scheduled:'COMPLETED',scope:'observed aggregate counters, not continuous uptime'}));
