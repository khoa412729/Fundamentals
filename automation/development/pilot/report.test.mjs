import {test} from 'node:test';
import assert from 'node:assert/strict';
import {buildReport,loadInputs} from './report.mjs';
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
  for(const [path,value] of [['automation/unified-runtime/acceptance.json',a],['automation/release.json',l],['agent-harness/operational/registry.json',r]]){
   const file=join(root,path);
   if(path==='automation/release.json'&&kind==='missing')continue;
   mkdirSync(dirname(file),{recursive:true});
   writeFileSync(file,path==='automation/release.json'&&kind==='malformed'?'{':JSON.stringify(value),'utf8');
  }
  assert.throws(()=>loadInputs(root),kind==='missing'?{code:'ENOENT'}:SyntaxError);
 }finally{rmSync(root,{recursive:true,force:true});}
});
