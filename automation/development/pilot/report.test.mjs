import {test} from 'node:test';
import assert from 'node:assert/strict';
import {buildReport,loadInputs,buildUnifiedReport,loadUnifiedInputs,gitBlobSha} from './report.mjs';
const [a,l,r]=loadInputs();
test('accepted baseline',()=>assert.deepEqual(buildReport(a,l,r),{host:{version:'2.0.0',status:'PASS_ACCEPTED_TECHNICAL_SCOPE'},worker:{version:'1.1.1',revision:15,evidence:'accepted snapshot, not live telemetry'},registry:{revision:34,reviewId:'acc-v2-unified-operations-review',status:'COMPLETED'},rift:{empiricalValidationRequired:false,productReleaseAuthorized:false}}));
for(const [name,args] of [['missing acceptance',[null,l,r]],['worker mismatch',[a,{...l,revision:16},r]],['registry mismatch',[a,l,{...r,revision:35}]],['missing review',[a,l,{...r,jobs:[]}]],['Rift scope mismatch',[{...a,ownerScope:{...a.ownerScope,riftClientExperimentsRequired:true}},l,r]]])test(name,()=>assert.throws(()=>buildReport(...args)));

import {mkdtempSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname} from 'node:path';
const review=r.jobs.find(j=>j.id===a.job.id);
const withReceipt=patch=>({...r,jobs:r.jobs.map(j=>j.id===a.job.id?{...j,receipt:{...j.receipt,...patch}}:j)});
test('duplicate review rejected',()=>assert.throws(()=>buildReport(a,l,{...r,jobs:[...r.jobs,review]}),/review receipt mismatch/));
test('wrong receipt digest rejected',()=>assert.throws(()=>buildReport(a,l,withReceipt({digest:'0'.repeat(64)})),/review receipt mismatch/));
test('wrong receipt blob rejected',()=>assert.throws(()=>buildReport(a,l,withReceipt({blob:'0'.repeat(40)})),/review receipt mismatch/));
test('wrong source blob rejected',()=>assert.throws(()=>buildReport(a,{...l,sourceBlob:'0'.repeat(40)},r),/worker mismatch/));
test('missing release rejected',()=>assert.throws(()=>buildReport(a,null,r),/invalid release/));
for(const kind of ['missing','malformed'])test(`${kind} JSON input rejected`,()=>{
 const root=mkdtempSync(join(tmpdir(),'acc-v21-input-'));
 try{
  for(const [path,value] of [['automation/unified-runtime/acceptance.json',a],['automation/unified-runtime/v2-accepted-release.json',l],['agent-harness/operational/registry.json',r]]){
   const file=join(root,path);
   if(path==='automation/unified-runtime/v2-accepted-release.json'&&kind==='missing')continue;
   mkdirSync(dirname(file),{recursive:true});
   writeFileSync(file,path==='automation/unified-runtime/v2-accepted-release.json'&&kind==='malformed'?'{':JSON.stringify(value),'utf8');
  }
  assert.throws(()=>loadInputs(root),kind==='missing'?{code:'ENOENT'}:SyntaxError);
 }finally{rmSync(root,{recursive:true,force:true});}
});

const unified=loadUnifiedInputs();
const current=unified[3], observed=unified[4];
test('current manifest and actual source file',()=>{
 const out=buildUnifiedReport(...unified);
 assert.equal(out.acceptedWorker.version,'1.1.1');
 assert.equal(out.acceptedWorker.revision,15);
 assert.deepEqual(out.currentRelease,{version:'1.1.2',revision:16,evidence:'repository manifest and source blob verified; not live telemetry'});
 assert.equal(out.integration,'LIVE_REV16_RECEIPT_NOT_VERIFIED');
 assert.equal(out.runtimePromotionAuthorized,false);
 assert.equal(observed,current.sourceBlob);
});
for(const [name,patch] of [
 ['version',{version:'2.1.0'}],['revision',{revision:17}],['old revision',{revision:15}],
 ['previous version',{previousVersion:'unknown'}],['previous blob',{previousBlob:'0'.repeat(40)}],
 ['previous source',{previousSource:'other'}],['source',{source:'../outside.gs'}],
 ['intent',{intent:'rollback'}],['source blob',{sourceBlob:'0'.repeat(40)}]
])test('reject '+name,()=>assert.throws(()=>buildUnifiedReport(a,l,r,{...current,...patch},observed),/manifest transition not verified/));
test('actual source hash mismatch rejected',()=>assert.throws(()=>buildUnifiedReport(a,l,r,current,'0'.repeat(40)),/manifest transition not verified/));
test('current release cannot substitute for accepted history',()=>assert.throws(()=>buildUnifiedReport(a,current,r,current,observed),/worker mismatch/));
test('registry mismatch in unified report',()=>assert.throws(()=>buildUnifiedReport(a,l,{...r,revision:35},current,observed),/registry mismatch/));
test('Rift scope remains excluded',()=>assert.throws(()=>buildUnifiedReport({...a,ownerScope:{...a.ownerScope,riftClientExperimentsRequired:true}},l,r,current,observed),/Rift scope mismatch/));
test('missing acceptance remains blocked',()=>assert.throws(()=>buildUnifiedReport(null,l,r,current,observed),/technical acceptance missing/));
test('Git blob hashing known vector',()=>assert.equal(gitBlobSha(Buffer.from('hello\n')),'ce013625030ba8dba906f756967f9e9ca394464a'));
test('loader rejects unreviewed source before opening it',()=>{
 const root=mkdtempSync(join(tmpdir(),'acc-v21-source-'));
 try{
  for(const [path,value] of [['automation/unified-runtime/acceptance.json',a],['automation/unified-runtime/v2-accepted-release.json',l],['agent-harness/operational/registry.json',r],['automation/release.json',{...current,source:'../../other.gs'}]]){
   const file=join(root,path);mkdirSync(dirname(file),{recursive:true});writeFileSync(file,JSON.stringify(value),'utf8');
  }
  assert.throws(()=>loadUnifiedInputs(root),/unreviewed release source/);
 }finally{rmSync(root,{recursive:true,force:true});}
});
