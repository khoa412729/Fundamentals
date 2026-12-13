export function makeAdapter(core,io){
 const clone=x=>JSON.parse(JSON.stringify(x)), need=(x,m)=>{if(!x)throw Error(m)}, ready=(s,n)=>n.status==="WAITING"&&n.deps.every(d=>s.nodes.some(v=>v.id===d&&v.status==="DONE"));
 const marker=e=>`ACC-ORCHESTRATION-V3\nWORKFLOW=${e.correlationId}\nEVENT_ID=${e.eventId}\nSEQUENCE=${e.sequence}\nTASK_ID=${e.taskId}`;
 function save(w){const raw=JSON.stringify(w);need(raw.length<=8500&&/^[\x00-\x7F]*$/.test(raw),"STATE_SIZE");io.save(raw);need(io.load()===raw,"PERSIST_READBACK");return w}
 function init(spec,now,initialMarker,firstNode){need(!io.load(),"STATE_EXISTS");const state=core.init(spec,now);need(state.nodes.some(n=>n.id===firstNode&&ready(state,n)),"INITIAL_NODE");const rows=io.rows();need(!rows.some(r=>state.nodes.some(n=>r[0]===state.id+"-"+n.id)),"TASK_ID_EXISTS");return save({state,phase:"ACTIVE",reason:"",nextNode:firstNode,priorMarker:initialMarker,decisions:[],receipts:[],dispatch:null})}
 function tick(now){
  const raw=io.load();if(!raw)return "UNCONFIGURED";let w=JSON.parse(raw);
  if(w.phase!=="ACTIVE")return w.phase;
  const hold=code=>{w.phase="HOLD";w.reason=code;save(w);return "HOLD"};
  const apply=(type,props={})=>{w.state=core.reduce(w.state,{type,expectedRevision:w.state.revision,...props},now)};
  const rowsFor=id=>io.rows().filter(r=>r[0]===id);
  const rowFor=(id,command)=>{const rows=rowsFor(id);need(rows.length<=1,"DUPLICATE_TASK");if(!rows.length)return null;need(rows[0][1]===command,"COMMAND_MISMATCH");return rows[0]};
  try{
   if(!io.enabled())return hold("OWNER_STOP");
   if(now>=w.state.expires)return hold("EXPIRED");
   const acks=io.acks().filter(a=>a[0]===w.state.id);
   const normalized=[];let invalidCount=0;
   for(const a of acks){
    // V2 decision envelope: column G MUST be empty. Timestamp/result are never supplied by the model.
    if(!(a.length===8&&typeof a[1]==="string"&&/^[1-8]$/.test(String(a[2]))&&typeof a[3]==="string"&&["ACCEPT","HOLD"].includes(a[4])&&typeof a[5]==="string"&&a[6]===""&&a[7]==="ORCH-V3")){invalidCount++;continue}
    const v=[a[0],a[1],Number(a[2]),a[3],a[4],a[5],"","ORCH-V3"];
    const old=w.decisions.find(x=>x[1]===v[1]);
    if(old){need(JSON.stringify(old)===JSON.stringify(v),"ACK_HISTORY_CONFLICT");continue}
    const e=w.state.active;
    if(!(e&&e.phase==="AWAITING_ACK"&&v[1]===e.eventId&&v[2]===e.sequence&&v[3]===e.taskId)){return hold("ACK_WRONG_EVENT")}
    const prior=normalized.find(x=>x[1]===v[1]);need(!prior||JSON.stringify(prior)===JSON.stringify(v),"CONFLICTING_ACK");if(!prior)normalized.push(v)
   }
   if(invalidCount!== (w.invalidAckCount||0)){w.invalidAckCount=invalidCount;save(w)}
   const e=w.state.active;
   if(e){
    const a=normalized.find(x=>x[1]===e.eventId);
    if(a&&!w.decisions.some(x=>x[1]===a[1])){
     const n=w.state.nodes.find(x=>x.id===e.nodeId),snapshot=w.receipts.find(x=>x.eventId===e.eventId);need(n&&snapshot,"RECEIPT_SNAPSHOT_MISSING");const row=rowFor(e.taskId,n.command);need(row&&row[2]==="DONE"&&Date.parse(row[4])===e.processed&&row[4]===snapshot.processedUtc&&row[3]===snapshot.value,"RECEIPT_CHANGED");
     if((w.settleAttempts||0)>=3)return hold("PR_SETTLE_LIMIT");w.settleAttempts=(w.settleAttempts||0)+1;save(w);try{io.settle(marker(e))}catch(err){if(["PR_IDENTITY","MARKER_MISMATCH"].includes(String(err.message)))return hold(String(err.message));return "WAIT_PR_SETTLE"}w.settleAttempts=0;
     const receipt={command:n.command,value:n.command==="PING"?row[3]:JSON.parse(row[3])};
     apply("ACK",{eventId:e.eventId,sequence:e.sequence,correlationId:e.correlationId,taskId:e.taskId,decision:a[4],nextAction:a[5],receipt});
     w.decisions.push(a);w.priorMarker=marker(e);w.dispatch=null;
     if(w.state.status==="HOLD")return hold("SEMANTIC_HOLD");
     if(w.state.status==="DONE"){need(a[5]==="FINISH","FINAL_NEXT_NODE");w.phase="DONE";w.nextNode="";save(w);return "DONE"}
     const next=w.state.nodes.find(n=>ready(w.state,n));need(next&&next.command===a[5],"NEXT_NODE_NOT_READY");w.nextNode=next.id;save(w)
    }else{
     if(now<e.nextAt)return "WAIT_ACK";
     apply("RESERVE",{eventId:e.eventId});if(w.state.status==="HOLD")return hold("DLQ_ACK_TIMEOUT");save(w);
     try{io.publish(marker(e),w.priorMarker)}catch(err){if(["PR_IDENTITY","MARKER_MISMATCH"].includes(String(err.message)))return hold(String(err.message));return "PUBLISH_UNCERTAIN"}
     return "PUBLISHED";
    }
   }
   let n=w.state.nodes.find(x=>x.status==="DISPATCHED");
   if(!n){
    n=w.state.nodes.find(x=>x.id===w.nextNode&&ready(w.state,x));need(n,"NEXT_NODE_NOT_READY");
    need(!rowFor(w.state.id+"-"+n.id,n.command),"TASK_ID_EXISTS");
    apply("DISPATCH",{nodeId:n.id});n=w.state.nodes.find(x=>x.id===n.id);
    w.dispatch={taskId:n.taskId,phase:"INTENT"};save(w);
    try{io.append(n.taskId,n.command)}catch(_){}
    const row=rowFor(n.taskId,n.command);if(!row)return hold("DISPATCH_UNCERTAIN_NO_ROW");
    w.dispatch.phase="CONFIRMED";save(w);return "DISPATCHED"
   }
   need(w.dispatch&&w.dispatch.taskId===n.taskId,"DISPATCH_JOURNAL");
   const row=rowFor(n.taskId,n.command);if(!row)return hold("DISPATCH_UNCERTAIN_NO_ROW");
   if(w.dispatch.phase==="INTENT"){w.dispatch.phase="CONFIRMED";save(w)}
   if(row[2]==="PENDING"||row[2]==="RUNNING")return "WAIT_RESULT";
   if(row[2]!=="DONE")return hold("TASK_NOT_DONE");
   const processed=Date.parse(row[4]);const value=n.command==="PING"?row[3]:JSON.parse(row[3]);
   apply("RESULT",{nodeId:n.id,taskId:n.taskId,receipt:{command:n.command,status:row[2],processed,value}});w.receipts.push({eventId:w.state.active.eventId,taskId:n.taskId,processedUtc:row[4],value:row[3]});save(w);
   const event=w.state.active;apply("RESERVE",{eventId:event.eventId});save(w);
   try{io.publish(marker(event),w.priorMarker)}catch(err){if(["PR_IDENTITY","MARKER_MISMATCH"].includes(String(err.message)))return hold(String(err.message));return "PUBLISH_UNCERTAIN"}
   return "PUBLISHED";
  }catch(e){const code=String(e.message);if(["PERSIST_READBACK","STATE_SIZE"].includes(code))throw e;return hold(/^[A-Z_]{1,64}$/.test(code)?code:"VALIDATION_OR_IO_FAILURE")}
 }
 return {init,tick,marker};
}
