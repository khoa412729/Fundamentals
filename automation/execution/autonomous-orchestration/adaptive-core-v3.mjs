export function adaptiveCore(base){
 const need=(ok,m)=>{if(!ok)throw Error(m)},copy=x=>JSON.parse(JSON.stringify(x));
 function init(spec,now){
  need(spec&&Object.keys(spec).sort().join(",")==="expires,id,objective,policy","MANIFEST_FIELDS");
  need(/^ACC-ORCH-[A-Z0-9-]{1,32}$/.test(spec.id)&&spec.objective==="VERIFY_ACC","OBJECTIVE");
  const p=spec.policy;
  need(p&&Object.keys(p).sort().join(",")==="maxPings,minPings,pendingThreshold,taskBudget","POLICY_FIELDS");
  need(Number.isInteger(p.minPings)&&p.minPings===1&&p.maxPings===2&&p.taskBudget===4&&Number.isInteger(p.pendingThreshold)&&p.pendingThreshold>=0&&p.pendingThreshold<=20,"POLICY");
  const s=base.init({id:spec.id,expires:spec.expires,nodes:[{id:"N1",command:"SYSTEM_HEALTH",deps:[]}]},now);
  s.policy=copy(p);s.objective=spec.objective;s.requiredPings=null;return s;
 }
 function choices(state,receipt){
  const n=state.nodes.find(n=>state.active&&n.id===state.active.nodeId);
  need(n&&receipt&&receipt.command===n.command,"CURRENT_RECEIPT");
  if(n.id==="N1"){
   const v=receipt.value;need(v&&v.queue&&Number.isSafeInteger(v.queue.pending)&&v.queue.pending>=0,"QUEUE_METRIC");
   return ["PING"];
  }
  if(n.command==="SYSTEM_HEALTH")return ["FINISH"];
  need(n.command==="PING"&&Number.isInteger(state.requiredPings),"PLAN_STATE");
  const count=state.nodes.filter(x=>x.command==="PING"&&(x.status==="DONE"||x.id===n.id)).length;
  const list=[];
  if(count<state.policy.maxPings&&state.nodes.length+1<state.policy.taskBudget)list.push("PING");
  if(count>=state.requiredPings&&state.nodes.length<state.policy.taskBudget)list.push("SYSTEM_HEALTH");
  need(list.length>0,"PLAN_BUDGET");return list;
 }
 function reduce(state,op,now){
  if(op.type!=="ACK"||state.status!=="ACTIVE"||now>=state.expires||op.decision!=="ACCEPT"||state.events.some(e=>e.eventId===op.eventId))return base.reduce(state,op,now);
  const s=copy(state);
  need(op.expectedRevision===s.revision,"STALE_REVISION");
  const n=s.nodes.find(x=>s.active&&x.id===s.active.nodeId);
  need(n&&s.active.phase==="AWAITING_ACK"&&op.eventId===s.active.eventId&&op.sequence===s.active.sequence&&op.correlationId===s.id&&op.taskId===n.taskId,"ACK_MISMATCH");
  need(choices(s,op.receipt).includes(op.nextAction),"POLICY_DECISION");
  if(n.id==="N1")s.requiredPings=op.receipt.value.queue.pending>s.policy.pendingThreshold?s.policy.maxPings:s.policy.minPings;
  if(op.nextAction!=="FINISH"){
   need(s.nodes.length<s.policy.taskBudget,"PLAN_BUDGET");
   s.nodes.push({id:"N"+(s.nodes.length+1),command:op.nextAction,deps:[n.id],status:"WAITING"});
  }
  return base.reduce(s,op,now);
 }
 return {init,reduce,choices};
}
