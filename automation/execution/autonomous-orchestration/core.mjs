export const orchestrationCore = function orchestrationCore(){
 const copy=x=>JSON.parse(JSON.stringify(x)), need=(x,m)=>{if(!x)throw Error(m)}, id=x=>typeof x==="string"&&/^[A-Z0-9][A-Z0-9_-]{0,63}$/.test(x);
 const validTime=x=>Number.isSafeInteger(x)&&x>=0;
 const commands=["SYSTEM_HEALTH","PING"];
 function init(spec,now){
  need(validTime(now)&&id(spec.id)&&Number.isSafeInteger(spec.expires)&&spec.expires>now&&spec.expires-now<=7200000,"BAD_SCOPE");
  need(Array.isArray(spec.nodes)&&spec.nodes.length>0&&spec.nodes.length<=8,"BUDGET");
  const nodes=spec.nodes.map(n=>{need(id(n.id)&&commands.includes(n.command)&&Array.isArray(n.deps)&&new Set(n.deps).size===n.deps.length,"NODE");return {id:n.id,command:n.command,deps:copy(n.deps),status:"WAITING"}});
  need(new Set(nodes.map(n=>n.id)).size===nodes.length,"DUPLICATE_NODE");
  const done=new Set();for(let i=0;i<nodes.length;i++)for(const n of nodes)if(n.deps.every(d=>done.has(d)))done.add(n.id);
  need(done.size===nodes.length,"CYCLE_OR_UNKNOWN_DEP");
  return {id:spec.id,created:now,expires:spec.expires,revision:0,status:"ACTIVE",nodes,seq:0,events:[],active:null,audit:[]};
 }
 function reduce(state,op,now){
  need(validTime(now)&&now>=state.created,"TIME");
  const s=copy(state); const finish=(code)=>{s.revision++;s.audit.push({at:now,code});return s};
  const hold=reason=>{s.status="HOLD";s.reason=reason;return finish(reason)};
  need(op.expectedRevision===s.revision,"STALE_REVISION");
  if(s.status!=="ACTIVE")return s;
  if(op.type==="STOP")return hold("OWNER_STOP");
  if(now>=s.expires)return hold("EXPIRED");
  const n=s.nodes.find(x=>x.id===op.nodeId);
  const ready=x=>x.status==="WAITING"&&x.deps.every(d=>s.nodes.some(y=>y.id===d&&y.status==="DONE"));
  if(op.type==="DISPATCH"){
   need(!s.active&&!s.nodes.some(x=>x.status==="DISPATCHED")&&n&&ready(n),"NOT_READY");
   n.status="DISPATCHED";n.taskId=s.id+"-"+n.id;n.dispatchedAt=now;return finish("DISPATCH_INTENT");
  }
  if(op.type==="RESULT"){
   need(n&&n.status==="DISPATCHED"&&!s.active&&op.taskId===n.taskId,"UNEXPECTED_RESULT");
   need(op.receipt&&op.receipt.command===n.command&&op.receipt.status==="DONE"&&validTime(op.receipt.processed)&&op.receipt.processed>=n.dispatchedAt&&op.receipt.processed<=now,"INVALID_RECEIPT");
   const value=op.receipt.value;need(n.command==="PING"?value==="PONG":value&&value.runtimeVersion==="1.1.6"&&value.workerTriggers===1&&value.maxBatch===20&&Date.parse(value.checkedAtUtc)===op.receipt.processed,"INVALID_VALUE");
   n.status="AWAITING_ACK";s.seq++;s.active={eventId:s.id+"-E"+s.seq,sequence:s.seq,correlationId:s.id,nodeId:n.id,taskId:n.taskId,attempt:0,nextAt:now,phase:"READY",processed:op.receipt.processed};return finish("OUTBOX_READY");
  }
  if(op.type==="RESERVE"){
   const e=s.active;need(e&&op.eventId===e.eventId&&now>=e.nextAt,"NOT_DUE");
   if(e.attempt>=3)return hold("DLQ_ACK_TIMEOUT");
   e.attempt++;e.phase="AWAITING_ACK";e.nextAt=now+600000*e.attempt;return finish("PUBLISH_INTENT");
  }
  if(op.type==="ACK"){
   if(s.events.some(e=>e.eventId===op.eventId&&e.sequence===op.sequence&&e.correlationId===op.correlationId&&e.taskId===op.taskId))return s;
   const e=s.active;need(e&&e.phase==="AWAITING_ACK"&&op.eventId===e.eventId&&op.sequence===e.sequence&&op.correlationId===e.correlationId&&op.taskId===e.taskId,"ACK_MISMATCH");
   need(op.decision==="ACCEPT"||op.decision==="HOLD","DECISION");
   if(op.decision==="HOLD")return hold("SEMANTIC_HOLD");
   s.nodes.find(x=>x.id===e.nodeId).status="DONE";s.events.push({...e,ackedAt:now});s.active=null;
   if(s.nodes.every(x=>x.status==="DONE"))s.status="DONE";
   return finish("ACK_ACCEPTED");
  }
  throw Error("UNKNOWN_OPERATION");
 }
 return {init,reduce};
};
