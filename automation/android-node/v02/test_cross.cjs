const vm=require('node:vm'),fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const ctx={Utilities:{Charset:{UTF_8:'UTF-8'},DigestAlgorithm:{SHA_256:'SHA-256'},computeHmacSha256Signature:(v,k)=>[...crypto.createHmac('sha256',k).update(v).digest()],computeDigest:(a,v)=>[...crypto.createHash('sha256').update(v).digest()]}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync('contract.gs','utf8'),ctx);
const g={id:'ANDROID-REQ-'+'1'.repeat(32),key:'ab'.repeat(32)},now='2026-12-12T06:10:01.000Z';
const ticket=JSON.parse(fs.readFileSync('fixture-ticket.json','utf8')),t=JSON.parse(ticket.payload),receipt=fs.readFileSync('fixture-receipt.json','utf8');
const parent=[g.id,'JOB_ANDROID_HEALTH','DONE',JSON.stringify(ticket),t.issuedAt,'',''];
const rec=['ANDROID-REC-'+g.id.slice(12),'ANDROID_HEALTH_RECEIPT','PENDING','','','',receipt];
const out=ctx.androidTransition_(rec,[parent,rec],now,g);assert.equal(out[0],'DONE');assert.equal(JSON.parse(out[1]).status,'ANDROID_RECEIPT_ACCEPTED');
console.log(JSON.stringify({status:'PASS_CROSS_LANGUAGE_FIXTURE',production_jobs:0}));
