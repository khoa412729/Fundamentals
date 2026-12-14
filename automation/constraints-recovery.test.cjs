const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict'),path=require('node:path');
const source=fs.readFileSync(process.argv[2]||path.join(__dirname,'apps-script/Code-v1.1.12.gs'),'utf8');
const ctx=vm.createContext({console,assert,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,s)=>Array.from(crypto.createHash('sha256').update(s).digest(),b=>b>127?b-256:b)}});
vm.runInContext(source,ctx);
const run=s=>vm.runInContext(s,ctx);
run(`
const morning='2026-12-14T00:13:00.000Z',evening='2026-12-14T12:23:00.000Z',day='2026-12-14T00:00:00.000Z',now='2026-12-14T17:13:00.000Z';
const make=(id,command,schedule,at,good,fault='EXCEPTION:TRANSIENT_HTTP')=>{
 const j=newJob_(id,command,schedule,at);
 const output=c=>{
  const value=c==='SYSTEM_HEALTH'?{runtimeVersion:BRIDGE_VERSION,workerTriggers:1,maxBatch:20}:c==='OPS_MON_SNAPSHOT'?{asOfUtc:at,targets:MON_TARGETS.map((key,i)=>good?{target:key,state:'VERIFIED',outcome:'SUCCESS',slotUtc:monSlot_(at),finishedUtc:at,attemptId:monId_(key,monSlot_(at),1),hash:'a'.repeat(64),observation:{repository:ghTarget_(key).repo,workflowId:ghTarget_(key).workflow,status:'completed',conclusion:'success',runId:100+i,headSha:'b'.repeat(40),branch:'main'}}:{target:key,state:'EXCEPTION'})}:c==='OPS_CAPACITY'?{asOfUtc:at,queueRows:1501,monitorRows:5500,queueSoft:AUTO_QUEUE_SOFT,monitorSoft:AUTO_MON_SOFT,capacityPolicy:'OWNER_APPEND_V1'}:{classification:good?'NO_CURRENT_FINDINGS':'REVIEW_REQUIRED',findings:good?[]:[{target:'fund',code:fault}]};
  return ['DONE',JSON.stringify(value),at];
 };
 while(j.cursor<jobPlan_(command).length)jobTick_(j,at,output,()=>{});
 return [id,command,...jobOutput_(j,at)];
};
const old=make('AUTO-V09-20261214',AUTO_COMMAND,day,morning,false),fresh=make('NOW-OPS-20261214',NOW_COMMAND,'',evening,true),rows=[old,fresh],forms=rows.map(r=>r.map(()=>''));
const status=old[0]+' BLOCKED';
assert.equal(autoTerminal_(old),'BLOCKED');assert.equal(JSON.parse(fresh[3]).outcome,'COMPLETED');
assert.equal(dailyReviewRecovery_(status,rows,forms,now).receiptId,fresh[0]);
assert.equal(dailyReviewRecovery_(status,[old],forms.slice(0,1),now),null);
assert.equal(dailyReviewRecovery_(status,[old,fresh,fresh],[...forms,forms[1]],now),null);
assert.equal(dailyReviewRecovery_(status,rows,[forms[0],['=1','','','','','','']],now),null);
assert.equal(dailyReviewRecovery_(status,rows,forms,morning),null);
assert.equal(dailyReviewRecovery_(status,[old,[...fresh.slice(0,3),'{}',...fresh.slice(4)]],forms,now),null);
assert.equal(dailyReviewRecovery_(status,[make(old[0],AUTO_COMMAND,day,morning,false,'EXCEPTION:PERMANENT'),fresh],forms,now),null);
assert.equal(dailyReviewRecovery_(old[0]+' FAILED',rows,forms,now),null);
`);
console.log('Daily review recovery fixtures 8/8 PASS');
