const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const pins={'1.1.3':'3eef0dee45dd4b98ec7a44157e8594730fb593f7','1.1.4':'7354e03fcdeb972693bef3f81389d3539b168ed6','1.1.5':'4a338c0597b73b28bc6b3d4a8ed9a84bdcb6094e'};
Object.assign(pins,{'1.1.6':'935105b2281f70a78f95c92e52a5a77f54e4fac8','1.1.7':'7e7d9cf056d23dbb75cfe1712c3f2c1127249763','1.1.8':'4757b9ee5cd5187248f3daafcecec8c692cded7c'});
const contexts={},fixtures={};let checks=0;
const check=(v)=>{assert.ok(v);checks++};
for(const [version,pin] of Object.entries(pins)){
 const path=require('node:path');
 const name='Code-v'+version+'.gs';
 const src=fs.readFileSync(fs.existsSync(name)?name:path.join(__dirname,'../../../../apps-script',name),'utf8');
 check(crypto.createHash('sha1').update('blob '+Buffer.byteLength(src)+'\0').update(src).digest('hex')===pin);
 const ctx=contexts[version]=vm.createContext({console,Utilities:{DigestAlgorithm:{SHA_256:'SHA-256'},Charset:{UTF_8:'UTF-8'},computeDigest:(a,s)=>[...crypto.createHash('sha256').update(s).digest()]}});
 vm.runInContext(src,ctx);vm.runInContext('selfTest()',ctx);
 fixtures[version]=JSON.parse(vm.runInContext(`(()=>{
  const start='2026-12-12T00:00:00.000Z',id='AUTO-V09-20261212',j=newJob_(id,'JOB_OPS_REVIEW',start,start);
  let output;
  for(let i=0;i<4;i++){
   const now=new Date(Date.parse(start)+1000*(i+1)).toISOString();
   const exec=c=>{
    const targets=MON_TARGETS.map(key=>{const t=ghTarget_(key);return {target:key,state:'VERIFIED',outcome:'SUCCESS',slotUtc:start,finishedUtc:start,attemptId:monId_(key,start,1),hash:'a'.repeat(64),observation:{repository:t.repo,workflowId:t.workflow,status:'completed',conclusion:'success',runId:1,headSha:'b'.repeat(40),branch:'main'}}});
    const x=c==='SYSTEM_HEALTH'?{runtimeVersion:BRIDGE_VERSION,workerTriggers:1,maxBatch:20}:c==='OPS_MON_SNAPSHOT'?{asOfUtc:now,targets}:c==='OPS_CAPACITY'?{queueRows:10,monitorRows:10,queueSoft:AUTO_QUEUE_SOFT,monitorSoft:AUTO_MON_SOFT,asOfUtc:now}:{classification:'FIXTURE_ONLY'};
    return ['DONE',JSON.stringify(x),now];
   };
   jobTick_(j,now,exec,(s,at)=>{output=jobOutput_(s,at)});
  }
  return JSON.stringify([id,'JOB_OPS_REVIEW',...output]);
 })()`,ctx));
 check(JSON.parse(fixtures[version][3]).outcome==='COMPLETED');
}
const verify=(version,row)=>{const c=contexts[version];c.fixtureRow=row;return vm.runInContext('autoTerminal_(fixtureRow)',c)};
for(const v of ['1.1.3','1.1.4','1.1.5'])check(verify('1.1.5',fixtures[v])==='COMPLETED');
for(const v of Object.keys(pins))check(verify('1.1.8',fixtures[v])==='COMPLETED');
check(verify('1.1.4',fixtures['1.1.3'])==='COMPLETED');
assert.throws(()=>verify('1.1.3',fixtures['1.1.4']),/Invalid terminal task receipt/);checks++;
const bad=[...fixtures['1.1.4']];bad[6]=bad[6].replace(/"digest":"[a-f0-9]{64}"/,'"digest":"'+'0'.repeat(64)+'"');
assert.throws(()=>verify('1.1.5',bad),/Checkpoint checksum mismatch/);checks++;
check(fs.readFileSync(fs.existsSync('Code-v1.1.5.gs')?'Code-v1.1.5.gs':require('node:path').join(__dirname,'../../../../apps-script/Code-v1.1.5.gs'),'utf8').includes("output=['ERROR','Android admission disabled in recovery runtime',now]"));
fs.writeFileSync('fixture-daily.json',JSON.stringify(fixtures));
console.log(JSON.stringify({status:'PASS_REAL_SEALED_FIXTURES',checks,production_jobs:0}));
