import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {operational} from '../../agent-harness/operational/engine.mjs';
import {createUnifiedRuntime} from './observe.mjs';
import {unifiedGrant,blobOf} from './lifecycle.mjs';
const path=p=>new URL('../../'+p,import.meta.url),raw=p=>readFileSync(path(p),'utf8'),json=p=>JSON.parse(raw(p)),format=x=>JSON.stringify(x,null,2)+'\n';
const o=operational(),dir='agent-harness/operational/',rp=dir+'registry.json',snapshot=n=>dir+'snapshots/'+String(n).padStart(3,'0')+'.json',receiptPath=dir+'evidence/v2-unified-operations-review.json',id='acc-v2-unified-operations-review';
const current=json(rp),base=json(snapshot(30));o.validate(current);assert.equal(blobOf(raw(snapshot(30))),'2f5de3c35eed523cde7c95835a337d07569a1c5f');assert.equal(raw(rp),raw(snapshot(current.revision)));
for(let n=1;n<=current.revision;n++)o.verifyLink(json(snapshot(n-1)),blobOf(raw(snapshot(n-1))),json(snapshot(n)));
const release=json('automation/unified-runtime/v2-accepted-release.json'),grant=unifiedGrant(id),facade=createUnifiedRuntime(release);
const register=facade.registerUnified(id,grant),apply=(s,b,c)=>{const n=o.apply(s,b,c);o.verifyLink(s,b,n);return n},start=s=>({op:'start',id});
const localRead=async pin=>{const content=raw(pin.path);assert.equal(blobOf(content),pin.blob);return {sha:pin.blob,content}};
const a=apply(base,blobOf(raw(snapshot(30))),register),b=apply(a,blobOf(format(a)),start(a));
assert.throws(()=>facade.registerUnified(id,{...grant,dispatch:true}));
assert.throws(()=>apply(a,blobOf(format(a)),register));
await assert.rejects(()=>o.execute(a,id,grant,null,null,{github:localRead}));
await assert.rejects(()=>o.execute(b,id,{...grant,authorized:false},null,null,{github:localRead}));
const bad=await o.execute(b,id,grant,null,null,{github:async()=>({sha:'a'.repeat(40),content:'bad'})});assert.equal(bad.status,'BLOCKED');
const fixture=await o.execute(b,id,grant,null,null,{github:localRead});assert.equal(fixture.status,'PASS');assert.equal(fixture.calls,6);assert.equal(fixture.result.rift.releaseAuthorized,false);assert.equal(fixture.result.domainExecution,false);
const finish=(x,r,sha)=>({op:'finish',id,receipt:r,evidenceBlob:sha,trustedDigest:r.digest});
const complete=sha=>({op:'complete',id,evidenceBlob:sha});
assert.throws(()=>apply(b,blobOf(format(b)),finish(b,{...fixture,result:{...fixture.result,productionPromotion:true}},blobOf(format(fixture)))));
const c=apply(b,blobOf(format(b)),finish(b,fixture,blobOf(format(fixture)))),d=apply(c,blobOf(format(c)),complete(blobOf(format(fixture))));assert.equal(d.jobs.at(-1).status,'COMPLETED');assert.deepEqual(d.jobs.slice(0,-1),base.jobs);assert.deepEqual(d.history,base.history);assert.throws(()=>apply(d,blobOf(format(d)),start(d)));
console.log('Unified lifecycle guard fixtures PASS; historical registry chain verified through '+current.revision);
// CI proposes exact pure transitions. It has read-only credentials and never writes registry.
// Host must independently authorize, CAS, persist snapshot and read back each stage before proceeding.
function emit(s,next){const j=next.jobs.find(x=>x.id===id);console.log('UNIFIED_STAGE '+JSON.stringify({parentBlob:blobOf(format(s)),revision:next.revision,parentDigest:next.parentDigest,digest:next.digest,event:next.event,job:j,blob:blobOf(format(next))}));}
if(current.revision===30){emit(current,a);}
else if(current.revision===31){assert.deepEqual(current,a);emit(current,b);}
else if(current.revision===32){
 assert.deepEqual(current,b);
 // The held intent was already persisted; read actual checked-out immutable Git blobs.
 const receipt=await o.execute(current,id,grant,null,null,{github:localRead});assert.equal(receipt.status,'PASS');assert.deepEqual(receipt,fixture);
 const sha=blobOf(format(receipt));
 console.log('UNIFIED_HELD_RECEIPT '+JSON.stringify({receipt,blob:sha,heldBlob:blobOf(raw(rp)),scope:'actual immutable Git evidence read at held registry revision 32; not fresh provider telemetry'}));
 if(existsSync(fileURLToPath(path(receiptPath)))){assert.equal(raw(receiptPath),format(receipt));emit(current,apply(current,blobOf(raw(rp)),finish(current,receipt,sha)));}
}
else if(current.revision===33){
 const r=json(receiptPath),sha=blobOf(raw(receiptPath));assert.deepEqual(current,c);assert.equal(sha,blobOf(format(fixture)));assert.deepEqual(r,fixture);emit(current,apply(current,blobOf(raw(rp)),complete(sha)));
}else if(current.revision>=34){
 const r=json(receiptPath),sha=blobOf(raw(receiptPath));assert.deepEqual(json(snapshot(34)),d);assert.equal(sha,blobOf(format(fixture)));assert.deepEqual(r,fixture);assert.equal(current.jobs.find(x=>x.id===id).status,'COMPLETED');
 console.log('UNIFIED_PERSISTED_LIFECYCLE_PASS '+JSON.stringify({revision:current.revision,completedRevision:34,receiptBlob:sha,receiptDigest:r.digest,job:id,sourceReads:r.calls,domainReleaseAuthorized:false,additionalWorkerGets:0,registryBlob:blobOf(raw(rp))}));
}
