const vm=require('node:vm'),fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const ctx={Utilities:{Charset:{UTF_8:'UTF-8'},DigestAlgorithm:{SHA_256:'SHA-256'},computeHmacSha256Signature:(v,k)=>[...crypto.createHmac('sha256',k).update(v).digest()],computeDigest:(a,v)=>[...crypto.createHash('sha256').update(v).digest()]}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync('contract.gs','utf8'),ctx);
let checks=0;const check=x=>{assert.ok(x);checks++};
const g={id:'ANDROID-REQ-'+'1'.repeat(32),key:'ab'.repeat(32)},now='2026-12-12T06:09:00.000Z',later='2026-12-12T06:10:00.000Z';
const r=[g.id,'JOB_ANDROID_HEALTH','PENDING','','','',''];
const tr=(row,rows,t=now,grant=g)=>ctx.androidTransition_(row,rows,t,grant);
check(tr(r,[r,r])[0]==='ERROR');check(tr(r,[r],now,{...g,id:'ANDROID-REQ-'+'2'.repeat(32)})[0]==='ERROR');
check(tr(r,[r],now,null)[0]==='ERROR');check(tr([...r.slice(0,6),'shell'],[[...r.slice(0,6),'shell']])[0]==='ERROR');
const issued=tr(r,[r]);check(issued[0]==='DONE');const ticket=JSON.parse(issued[1]);const t=JSON.parse(ticket.payload);check(t.target==='ANDROID'&&t.revision===17);
const parent=[g.id,r[1],...issued,'',''];
const result={id:g.id,target:'ANDROID',scope:t.scope,ticketDigest:crypto.createHash('sha256').update(ticket.payload).digest('hex'),finishedAt:later,integrity:true};
const make=(q)=>['ANDROID-REC-'+g.id.slice(12),'ANDROID_HEALTH_RECEIPT','PENDING','','','',JSON.stringify(ctx.androidSign_(g.key,'receipt',q))];
const rec=make(result);check(tr(rec,[parent,rec],later)[0]==='DONE');check(tr(rec,[parent,rec,rec],later)[0]==='ERROR');check(tr(rec,[rec],later)[0]==='ERROR');check(tr(rec,[parent,rec],'2026-12-12T06:24:00.000Z')[0]==='ERROR');
for(const patch of [{target:'ZENNY'},{scope:'SHELL'},{ticketDigest:'0'.repeat(64)},{integrity:false},{finishedAt:'2026-12-12T06:11:00.000Z'}]){let q=make({...result,...patch});check(tr(q,[parent,q],later)[0]==='ERROR')}
const tam=[...rec];let x=JSON.parse(tam[6]);x.mac='0'.repeat(64);tam[6]=JSON.stringify(x);check(tr(tam,[parent,tam],later)[0]==='ERROR');
fs.writeFileSync('fixture-ticket.json',JSON.stringify(ticket));console.log(JSON.stringify({status:'PASS_CONTRACT_FIXTURES',checks,production_jobs:0}));
