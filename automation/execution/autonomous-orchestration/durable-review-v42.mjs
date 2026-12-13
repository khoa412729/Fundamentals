export function durableReview(io){
 const need=(x,m)=>{if(!x)throw Error(m)};
 const wf="ACC-V4-20261213-03",protocol="ORCH-V42",actions=["ACC_HEALTH","ZENNY_RESOURCES","POCO_RESOURCES"];
 const task=i=>wf+"-N"+(i+1),event=i=>wf+"-E"+(i+1);
 const marker=i=>`ACC-ORCHESTRATION-V42\nWORKFLOW=${wf}\nEVENT_ID=${event(i)}\nSEQUENCE=${i+1}\nTASK_ID=${task(i)}\nACTION=${actions[i]}`;
 const copy=x=>JSON.parse(JSON.stringify(x));
 function save(s){const raw=JSON.stringify(s);need(raw.length<=8500&&/^[\x00-\x7F]*$/.test(raw),"STATE_SIZE");io.save(raw);need(io.load()===raw,"PERSIST_READBACK");return s}
 const time=x=>Number.isSafeInteger(x)&&x>=0;
 const fresh=(s,now)=>time(now)&&now>=s.created&&now<s.expires;
 function getTask(){
  const rows=io.rows().filter(r=>r[0]===task(0));need(rows.length<=1,"DUPLICATE_ACC_TASK");if(!rows.length)return null;need(rows[0][1]==="SYSTEM_HEALTH","ACC_COMMAND_MISMATCH");return rows[0]
 }
 function receipt(row,s,now){
  need(row&&row[2]==="DONE"&&typeof row[3]==="string"&&typeof row[4]==="string","ACC_RECEIPT");
  const v=JSON.parse(row[3]),t=Date.parse(row[4]);
  need(time(t)&&t>=s.dispatchAt&&t<=now&&v.runtimeVersion==="1.1.6"&&v.workerTriggers===1&&v.maxBatch===20&&Date.parse(v.checkedAtUtc)===t&&v.queue&&Number.isSafeInteger(v.queue.pending)&&v.queue.pending>=0,"ACC_RECEIPT");
  return {result:row[3],processedUtc:row[4]};
 }
 function metrics(i,value){
  if(i===0){need(value==="ACC_OK","ACK_VALUE");return null}
  const name=i===1?"ZENNY":"POCO";
  const m=new RegExp("^V42-"+name+"\\|MEM_KIB=([0-9]{1,12})\\|DISK_KIB=([0-9]{1,12})$").exec(value);
  need(m,"ACK_VALUE");const mem=Number(m[1]),disk=Number(m[2]);
  need(Number.isSafeInteger(mem)&&Number.isSafeInteger(disk)&&mem>0&&disk>=0,"ACK_VALUE");
  return {device:name,memKiB:mem,diskKiB:disk,metric:i===1?"Windows FreePhysicalMemory":"Linux MemAvailable",evidence:"CALLBACK_ASSERTION",ready:mem>=1048576&&disk>=2097152}
 }
 function init(now,expires,priorMarker){
  need(time(now)&&time(expires)&&expires>now&&expires-now<=7200000,"DEADLINE");
  need(!io.load()&&!getTask()&&!io.acks().some(a=>a[0]===wf),"NOT_FRESH");
  return save({workflow:wf,created:now,expires,phase:"ACTIVE",reason:"",revision:0,index:0,priorMarker,dispatch:"NONE",active:null,acc:null,accepted:[],invalidAckCount:0,observations:[],recommendation:null})
 }
 function tick(now){
  const raw=io.load();if(!raw)return "UNCONFIGURED";const s=JSON.parse(raw);if(s.phase!=="ACTIVE")return s.phase;
  const commit=()=>{s.revision++;save(s)};
  const hold=reason=>{s.phase="HOLD";s.reason=reason;commit();return "HOLD"};
  try{
   if(!io.enabled())return hold("OWNER_STOP");
   if(!fresh(s,now))return hold("EXPIRED");
   const rows=io.acks().filter(a=>a[0]===wf);
   let current=null,invalid=0;
   for(const a of rows){
    if(!(a.length===8&&typeof a[1]==="string"&&/^[1-3]$/.test(String(a[2]))&&typeof a[3]==="string"&&a[4]==="ACCEPT"&&typeof a[5]==="string"&&a[6]===""&&a[7]===protocol)){invalid++;continue}
    const n=Number(a[2])-1,v=[wf,a[1],String(a[2]),a[3],a[4],a[5],"",protocol];
    if(a[1]!==event(n)||a[3]!==task(n))return hold("ACK_ID_MISMATCH");
    try{metrics(n,a[5])}catch(_){invalid++;continue}
    if(n<s.index){const accepted=s.accepted[n];if(!accepted||JSON.stringify(accepted)!==JSON.stringify(v))return hold("ACK_HISTORY_CONFLICT");continue}
    if(n!==s.index||!s.active||s.active.attempts===0)return hold("ACK_WRONG_EVENT");
    if(current&&JSON.stringify(current)!==JSON.stringify(v))return hold("ACK_CONFLICT");
    current=v;
   }
   if(invalid!==s.invalidAckCount){s.invalidAckCount=invalid;commit()}
   if(s.index===0&&!s.active){
    if(s.dispatch==="NONE"){
     need(!getTask(),"TASK_EXISTS");s.dispatch="INTENT";s.dispatchAt=now;commit();
     try{io.append(task(0),"SYSTEM_HEALTH")}catch(_){}
     if(!getTask())return hold("DISPATCH_UNCERTAIN_NO_ROW");
     s.dispatch="CONFIRMED";commit();return "DISPATCHED";
    }
    const row=getTask();if(!row)return hold("DISPATCH_UNCERTAIN_NO_ROW");
    if(s.dispatch==="INTENT"){s.dispatch="CONFIRMED";commit()}
    if(["PENDING","RUNNING"].includes(row[2]))return "WAIT_ACC";
    s.acc=receipt(row,s,now);
   }
   if(!s.active){s.active={attempts:0,nextAt:now,settleAttempts:0};commit()}
   if(current){
    if(s.index===0){const actual=receipt(getTask(),s,now);need(JSON.stringify(actual)===JSON.stringify(s.acc),"ACC_RECEIPT_CHANGED")}
    const m=metrics(s.index,current[5]);
    if(s.active.settleAttempts>=3)return hold("SETTLE_LIMIT");
    s.active.settleAttempts++;commit();
    try{io.settle(marker(s.index))}catch(e){if(["PR_IDENTITY","MARKER_MISMATCH","EXPIRED"].includes(e.message))return hold(e.message);return "WAIT_SETTLE"}
    s.accepted.push(current);if(m)s.observations.push(m);
    s.priorMarker=marker(s.index);s.index++;s.active=null;
    if(s.index===actions.length){
     need(JSON.stringify(receipt(getTask(),s,now))===JSON.stringify(s.acc),"ACC_RECEIPT_CHANGED");
     const z=s.observations.find(x=>x.device==="ZENNY"),p=s.observations.find(x=>x.device==="POCO");
     need(z&&p,"MISSING_OBSERVATION");s.recommendation=z.ready?"ZENNY":p.ready?"POCO":"NONE";s.phase="DONE";commit();return "DONE";
    }
    commit();return "ACK_ACCEPTED";
   }
   if(now<s.active.nextAt)return "WAIT_ACK";
   if(s.active.attempts>=3)return hold("DLQ_ACK_TIMEOUT");
   s.active.attempts++;s.active.nextAt=now+s.active.attempts*600000;commit();
   try{io.publish(marker(s.index),s.priorMarker)}catch(e){if(["PR_IDENTITY","MARKER_MISMATCH","EXPIRED"].includes(e.message))return hold(e.message);return "PUBLISH_UNCERTAIN"}
   return "PUBLISHED";
  }catch(e){const code=String(e.message);if(["STATE_SIZE","PERSIST_READBACK"].includes(code))throw e;return hold(/^[A-Z_]{1,64}$/.test(code)?code:"PROVIDER_OR_VALIDATION_FAILURE")}
 }
 return {init,tick,marker,wf,task,event};
}
