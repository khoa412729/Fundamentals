import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import vm from 'node:vm';
import {createHash,createHmac,randomUUID} from 'node:crypto';
import {gzipSync} from 'node:zlib';
const root=new URL('../../apps-script/Code-v1.1.6.gs',import.meta.url);
const source=readFileSync(root,'utf8'),hash=x=>createHash('sha256').update(x).digest('hex');
assert.equal(createHash('sha1').update('blob '+Buffer.byteLength(source)+'\0').update(source).digest('hex'),'935105b2281f70a78f95c92e52a5a77f54e4fac8');
let now=Date.parse('2026-12-13T00:30:00.000Z');
class Clock extends Date{constructor(...args){super(...(args.length?args:[now]));}static now(){return now;}}
const id='AUTO-V09-20261213',cloud='a'.repeat(64),host='b'.repeat(64),expires='2026-12-13T03:00:00.000Z',url='https://script.google.com/macros/s/fixture/exec';
const props=entries=>{const m=new Map(Object.entries(entries));return {getProperty:k=>m.get(k)??null,setProperty:(k,v)=>m.set(k,v),m};};
const server=props({ZX_ENABLED:'ON',ZX_ID:id,ZX_CLOUD_KEY:cloud,ZX_HOST_KEY:host,ZX_EXPIRES:expires});
const client=props({ZX_ACC_ENABLED:'ON',ZX_ACC_ID:id,ZX_ACC_CLOUD_KEY:cloud,ZX_ACC_URL:url,ZX_ACC_EXPIRES:expires,ZX_ACC_SOURCE_BLOB:'935105b2281f70a78f95c92e52a5a77f54e4fac8'});
const U={DigestAlgorithm:{SHA_256:'SHA-256'},Charset:{UTF_8:'UTF-8'},computeDigest:(_,x)=>[...createHash('sha256').update(x).digest()],computeHmacSha256Signature:(x,k)=>[...createHmac('sha256',k).update(x).digest()],getUuid:randomUUID,newBlob:x=>({getBytes:()=>[...Buffer.from(x)]}),gzip:x=>({getBytes:()=>[...gzipSync(Buffer.from(x.getBytes()))]}),base64Encode:x=>Buffer.from(x).toString('base64')};
const relay=vm.createContext({Date:Clock,Utilities:U});vm.runInContext(readFileSync(new URL('./Relay.gs',import.meta.url),'utf8')+'\nglobalThis.handle=zxHandle_;',relay);
let failAccept=false,calls=0;
let ctx=vm.createContext({Date:Clock,Utilities:U,console,PropertiesService:{getScriptProperties:()=>client},UrlFetchApp:{fetch:(u,o)=>{assert.equal(u,url);calls++;const q=JSON.parse(o.payload);const answer=relay.handle(server,q.role,q.envelope,now);if(failAccept&&JSON.parse(q.envelope.payload).action==='accept'){failAccept=false;throw Error('simulated lost response after acceptance');}return {getResponseCode:()=>200,getContentText:()=>JSON.stringify(answer)};}}});
vm.runInContext(source,ctx);
const row=JSON.parse(vm.runInContext(String.raw`(()=>{
 const start='2026-12-13T00:00:00.000Z',id='AUTO-V09-20261213',j=newJob_(id,'JOB_OPS_REVIEW',start,start);let output;
 for(let i=0;i<4;i++){const at=new Date(Date.parse(start)+1000*(i+1)).toISOString();const exec=c=>{const targets=MON_TARGETS.map(key=>{const t=ghTarget_(key);return {target:key,state:'VERIFIED',outcome:'SUCCESS',slotUtc:start,finishedUtc:start,attemptId:monId_(key,start,1),hash:'a'.repeat(64),observation:{repository:t.repo,workflowId:t.workflow,status:'completed',conclusion:'success',runId:1,headSha:'b'.repeat(40),branch:'main'}}});const x=c==='SYSTEM_HEALTH'?{runtimeVersion:BRIDGE_VERSION,workerTriggers:1,maxBatch:20}:c==='OPS_MON_SNAPSHOT'?{asOfUtc:at,targets}:c==='OPS_CAPACITY'?{queueRows:10,monitorRows:10,queueSoft:AUTO_QUEUE_SOFT,monitorSoft:AUTO_MON_SOFT,asOfUtc:at}:{classification:'FIXTURE_ONLY'};return ['DONE',JSON.stringify(x),at];};jobTick_(j,at,exec,(s,at)=>{output=jobOutput_(s,at)});}
 return JSON.stringify([id,'JOB_OPS_REVIEW',...output]);
})()`,ctx));
const candidateSource=readFileSync(new URL('../../apps-script/Code-v1.1.8.gs',import.meta.url),'utf8');
assert.equal(createHash('sha1').update('blob '+Buffer.byteLength(candidateSource)+'\0').update(candidateSource).digest('hex'),'4757b9ee5cd5187248f3daafcecec8c692cded7c');
ctx=vm.createContext({Date:Clock,Utilities:U,console,PropertiesService:ctx.PropertiesService,UrlFetchApp:ctx.UrlFetchApp});
vm.runInContext(candidateSource,ctx);
vm.runInContext('\nglobalThis.hook=zennyExecutionRelayLocked_;globalThis.select=zxSelect_;',ctx);
let rows=[row],formula=false,mode='RUN',status='OK',stale=false;
const noFormula=()=>rows.map(()=>Array(7).fill(formula?'=1':''));
const sheet={getParent:()=>({getId:()=> '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ'}),getName:()=> 'Commands',getLastRow:()=>rows.length+1,getRange:()=>({getValues:()=>rows,getFormulas:noFormula})};
const ops={getRange:(r,c,n)=>({getValues:()=>r===2?[[mode]]:r===4?[[new Date(now-(stale?16000:0)).toISOString()],[status]]:[],getFormulas:()=>r===2?[['']]:[[''],['']]})};
// Use actual worker selection and sealed receipt validator; mock only sheet and transport.
let count=0;const check=(a,b)=>{assert.equal(a,b);count++},reject=f=>{assert.throws(f);count++};
check(ctx.select([],[],id,now),null);
check(ctx.select([row],[Array(7).fill('')],id,now).digest,JSON.parse(row[6]).digest);
reject(()=>ctx.select([row,row],[Array(7).fill(''),Array(7).fill('')],id,now));
reject(()=>ctx.select([row],[Array(7).fill('=1')],id,now));
const bad=[...row];bad[6]=bad[6].replace(/"digest":"[a-f0-9]{64}"/,'"digest":"'+'0'.repeat(64)+'"');reject(()=>ctx.select([bad],[Array(7).fill('')],id,now));
// Worker Ops mode implementation expects exact label and value; emulate that range.
const runOps={getRange:(r,c,n,w)=>r===1?{getValues:()=>[['Setting','Value'],['Worker mode',mode]],getFormulas:()=>[['',''],['','']]}:ops.getRange(r,c,n,w)};
const tick=()=>ctx.hook(sheet,runOps,now+120000);
client.m.set('ZX_ACC_ENABLED','OFF');check(tick(),'DISABLED');client.m.set('ZX_ACC_ENABLED','ON');
mode='PAUSE';reject(tick);mode='RUN';stale=true;reject(tick);stale=false;
check(tick(),'PUBLISHED');check(tick(),'PUBLISHED');
const t=JSON.parse(client.m.get('ZX_ACC_TICKET')),r={id,receiptDigest:t.receiptDigest,ticketDigest:hash(JSON.stringify(t)),jobs:[{task:'workspace_verify',jobId:'1'.repeat(32),sha256:'d'.repeat(64)},{task:'knowledge_stats',jobId:'2'.repeat(32),sha256:'e'.repeat(64)}],finishedUtc:new Date(now).toISOString()};
const payload=JSON.stringify({id,ts:Math.floor(now/1000),nonce:'f'.repeat(32),action:'ack',receipt:r});
relay.handle(server,'host',{payload,mac:createHmac('sha256',host).update('acc-zenny-relay-v1:host-req:'+payload).digest('hex')},now);
failAccept=true;reject(tick);check(JSON.parse(client.m.get('ZX_ACC_ACCEPTANCE')).confirmed,false);
check(tick(),'VERIFIED');check(JSON.parse(client.m.get('ZX_ACC_ACCEPTANCE')).confirmed,true);
const before=calls;check(tick(),'VERIFIED');check(calls,before);
console.log(JSON.stringify({suite:'ACC hook with exact worker receipt validator; simulated services and fixture job outputs',passed:count,total:count}));

// Optional synthetic fixture for native Python admission checks, never production data.
if(process.argv.length===3)writeFileSync(process.argv[2],JSON.stringify(row));

// Forward recovery accepts the exact v116 sealed terminal receipt, never invokes the relay.
const recoverySource=readFileSync(new URL('../../apps-script/Code-v1.1.7.gs',import.meta.url),'utf8');
assert.equal(createHash('sha1').update('blob '+Buffer.byteLength(recoverySource)+'\0').update(recoverySource).digest('hex'),'7e7d9cf056d23dbb75cfe1712c3f2c1127249763');
const recovery=vm.createContext({Date:Clock,Utilities:U,console});
vm.runInContext(recoverySource,recovery);recovery.terminalFixture=row;
assert.equal(vm.runInContext('autoTerminal_(terminalFixture)',recovery),'COMPLETED');
assert.equal(vm.runInContext('typeof zennyExecutionRelayLocked_',recovery),'undefined');
assert.ok(!recoverySource.includes('zennyExecutionRelayLocked_('));
console.log('Forward recovery: 4 checks PASS (source pin, historical terminal, hook absent, no invocation)');
