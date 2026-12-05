import {assertState,applyCommand} from './integration.mjs';
import {effectiveHuman} from './adaptive-human.mjs';

const ok=(v,m)=>{if(!v)throw Error(m)};
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const has=(m,k)=>Object.hasOwn(m,k);
const id=x=>typeof x==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,47}$/.test(x)&&!["constructor","prototype","__proto__"].includes(x);
const text=(x,n=1000)=>typeof x==="string"&&x.trim().length>0&&x.length<=n;
const nat=x=>Number.isSafeInteger(x)&&x>=0;
const copy=x=>JSON.parse(JSON.stringify(x));
const key=(kind,...parts)=>"org:"+kind+":"+parts.join(":");
const known=(r,actor)=>r&&(r.visibility==="public"||Array.isArray(r.knownBy)&&r.knownBy.includes(actor));
const actorOk=(s,x)=>id(x)&&x!==s.player&&has(s.actors,x);
const ready=(s,x)=>actorOk(s,x)&&s.actors[x].availability!=="unavailable";
const rows=(s,kind)=>Object.values(s.facts).filter(x=>x.orgType===kind);
const get=(s,kind,...parts)=>{const k=key(kind,...parts);return has(s.facts,k)?s.facts[k]:null};
const checkRev=(s,a,r)=>{assertState(s,a);ok(r===s.revision,"stale organization revision")};
const approval=ref=>ok(text(ref,2000),"explicit player approval required");
const sourceKnown=(s,source,actor)=>typeof source==="string"&&source.length<=200&&has(s.facts,source)&&known(s.facts[source],actor)&&!s.facts[source].orgType&&s.facts[source].kind!=="lw.tick"&&s.facts[source].kind!=="ah.change";
const resourceOk=(s,r)=>r===null||id(r)&&has(s.resources,r);
const unique=(s,k)=>ok(!has(s.facts,k),"duplicate organization record");
function submit(s,a,commandId,revision,ops,approvalRef){
 return applyCommand(s,a,{id:commandId,expectedRevision:revision,authority:approvalRef===undefined?"gm":"player",...(approvalRef===undefined?{}:{approvalRef}),ops});
}
function grantShape(s,g){
 ok(id(g.grantId)&&actorOk(s,g.actor)&&Array.isArray(g.scopes)&&g.scopes.length>0&&g.scopes.length<=30&&g.scopes.every(id)&&new Set(g.scopes).size===g.scopes.length,"invalid mandate scope");
 ok(resourceOk(s,g.resource)&&nat(g.totalCap)&&nat(g.perActionCap)&&g.perActionCap<=g.totalCap&&(g.resource!==null||g.totalCap===0),"invalid mandate budget");
 ok(nat(g.from)&&(g.until===null||nat(g.until)&&g.until>g.from),"invalid mandate dates");
}
function grantMandate(s,a,{grantId,actor,scopes,resource=null,totalCap=0,perActionCap=totalCap,until=null,reason,approvalRef,expectedRevision}){
 checkRev(s,a,expectedRevision);approval(approvalRef);ok(text(reason),"mandate reason required");
 const g={grantId,actor,scopes,resource,totalCap,perActionCap,from:s.clock.minute,until};
 grantShape(s,g);
 const k=key("grant",grantId);unique(s,k);
 return submit(s,a,k,expectedRevision,[{type:"commitment",record:{id:k,orgType:"grant",...copy(g),reason,knownBy:[s.player,actor]}}],approvalRef);
}
function findGrant(s,gid){
 const g=get(s,"grant",gid);ok(g&&g.orgType==="grant"&&g.kind==="commitment"&&g.grantId===gid&&text(g.approvalRef,2000),"unknown or invalid mandate");grantShape(s,g);return g;
}
function revokeMandate(s,a,{grantId,reason,approvalRef,expectedRevision}){
 checkRev(s,a,expectedRevision);approval(approvalRef);ok(text(reason),"revocation reason required");
 const g=findGrant(s,grantId),k=key("revoke",grantId);unique(s,k);
 return submit(s,a,k,expectedRevision,[{type:"commitment",record:{id:k,orgType:"revoke",grantId,at:s.clock.minute,reason,knownBy:[s.player,g.actor]}}],approvalRef);
}
function grantUsage(s,g){
 let used=0;
 for(const r of rows(s,"outcome").filter(x=>x.grantId===g.grantId&&x.status==="done")){
  ok(nat(r.amount)&&r.resource===g.resource&&r.actor===g.actor,"invalid mandate accounting");
  if(r.amount>0){const l=s.ledger.find(x=>x.id===key("ledger",r.taskId));ok(l&&l.delta===-r.amount&&l.resource===r.resource,"missing delegated ledger");}
  used+=r.amount;ok(nat(used)&&used<=g.totalCap,"mandate overrun");
 }
 const now=s.clock.minute,revoked=get(s,"revoke",g.grantId);
 return {grantId:g.grantId,actor:g.actor,resource:g.resource,scopes:copy(g.scopes),totalCap:g.totalCap,perActionCap:g.perActionCap,used,remaining:g.totalCap-used,active:!revoked&&now>=g.from&&(g.until===null||now<g.until)};
}
function mandateStatus(s,a,grantId){assertState(s,a);return grantUsage(s,findGrant(s,grantId))}

function taskShape(s,t){
 ok(id(t.taskId)&&actorOk(s,t.actor)&&id(t.scope)&&text(t.summary)&&resourceOk(s,t.resource)&&nat(t.amount)&&(t.resource!==null||t.amount===0),"invalid task");
 ok(nat(t.priority)&&t.priority<=100&&["routine","proposal"].includes(t.mode)&&typeof t.escalate==="boolean","invalid task policy");
 ok(t.until===null||nat(t.until),"invalid task deadline");
 ok(Array.isArray(t.helpers)&&t.helpers.length<=8&&t.helpers.every(x=>actorOk(s,x)&&x!==t.actor)&&new Set(t.helpers).size===t.helpers.length,"invalid helpers");
 ok(obj(t.impacts)&&Object.keys(t.impacts).length<=20,"invalid task impacts");
 if(Object.keys(t.impacts).length){
  const p=s.actors[t.actor].living;ok(p&&obj(p.goals),"task impacts require living profile");
  for(const [k,v] of Object.entries(t.impacts))ok(has(p.goals,k)&&Number.isSafeInteger(v)&&v>=-100&&v<=100,"invalid motive impact");
 }
}
function queueTask(s,a,{taskId,actor,scope,summary,source,resource=null,amount=0,priority=50,mode="routine",escalate=false,until=null,helpers=[],impacts={},expectedRevision}){
 checkRev(s,a,expectedRevision);
 const t={taskId,actor,scope,summary,source,resource,amount,priority,mode,escalate,until,helpers,impacts};
 taskShape(s,t);ok(sourceKnown(s,source,actor),"task source not known by lead");ok(until===null||until>s.clock.minute,"task already expired");
 const k=key("task",taskId);unique(s,k);
 return submit(s,a,k,expectedRevision,[{type:"fact",record:{id:k,orgType:"task",...copy(t),at:s.clock.minute,knownBy:[actor,...helpers]}}]);
}
function findTask(s,taskId){
 const t=get(s,"task",taskId);ok(t&&t.orgType==="task"&&t.taskId===taskId,"unknown task");taskShape(s,t);ok(sourceKnown(s,t.source,t.actor),"invalid task evidence");return t;
}
function recordConsent(s,a,{taskId,helper,source,expectedRevision}){
 checkRev(s,a,expectedRevision);const t=findTask(s,taskId);
 ok(t.helpers.includes(helper)&&sourceKnown(s,source,helper),"helper consent not evidenced");
 ok(!get(s,"outcome",taskId)&&!get(s,"request",taskId),"task no longer open");
 const k=key("consent",taskId,helper);unique(s,k);
 return submit(s,a,k,expectedRevision,[{type:"fact",record:{id:k,orgType:"consent",taskId,helper,source,at:s.clock.minute,knownBy:[t.actor,helper]}}]);
}
function peopleReady(s,t){
 return ready(s,t.actor)&&t.helpers.every(h=>{const c=get(s,"consent",t.taskId,h);return ready(s,h)&&c?.orgType==="consent"&&c.helper===h&&c.taskId===t.taskId&&known(c,t.actor)&&sourceKnown(s,c.source,h)});
}
function want(s,t){
 if(!Object.keys(t.impacts).length)return true;
 const h=effectiveHuman(s,t.actor);
 return Object.entries(t.impacts).reduce((n,[k,v])=>n+(h.activeGoals.includes(k)?h.goals[k]*v:0),0)>0;
}
function funds(s,t,reserved=0n){
 if(t.amount===0)return true;
 const r=s.resources[t.resource],floor=r.min??0;
 // No implicit credit if the adapter omitted a floor.
 return BigInt(r.amount)-BigInt(floor)-reserved>=BigInt(t.amount);
}
function validateTick(s,a,cadence,tickId){ok(id(cadence)&&a.cadences.includes(cadence)&&id(tickId),"invalid organization tick")}
function planOrganization(s,a,{cadence,tickId}){
 assertState(s,a);validateTick(s,a,cadence,tickId);
 const marker=get(s,"tick",cadence,tickId);
 if(marker){ok(marker.orgType==="tick","reserved tick collision");return {duplicate:true,decisions:[],blocked:[]}}
 ok(!Object.values(s.agenda).some(x=>x.status==="pending"&&x.due<=s.clock.minute),"resolve due agenda first");
 const tasks=rows(s,"task").filter(t=>!get(s,"outcome",t.taskId)&&!get(s,"request",t.taskId)).map(t=>findTask(s,t.taskId));
 tasks.sort((x,y)=>y.priority-x.priority||(x.until??Infinity)-(y.until??Infinity)||x.taskId.localeCompare(y.taskId));
 const grants=rows(s,"grant").map(g=>({g:findGrant(s,g.grantId),usage:grantUsage(s,findGrant(s,g.grantId))})).sort((x,y)=>x.g.grantId.localeCompare(y.g.grantId));
 const decisions=[],blocked=[],busy=new Set(),reservedFunds=new Map(),reservedCaps=new Map();
 const block=(t,reason)=>blocked.push({taskId:t.taskId,reason});
 for(const t of tasks){
  if(t.until!==null&&s.clock.minute>=t.until){block(t,"expired");continue}
  if(!peopleReady(s,t)){block(t,"participants unavailable or consent missing");continue}
  if(!want(s,t)){block(t,"lead unwilling");continue}
  const people=[t.actor,...t.helpers];
  if(people.some(x=>busy.has(x))){block(t,"participant occupied");continue}
  if(!funds(s,t,reservedFunds.get(t.resource)??0n)){block(t,"insufficient funds");continue}
  let match=null;
  if(t.mode==="routine")match=grants.find(({g,usage:u})=>u.active&&g.actor===t.actor&&g.scopes.includes(t.scope)&&g.resource===t.resource&&t.amount<=g.perActionCap&&t.amount<=u.remaining-(reservedCaps.get(g.grantId)??0));
  if(!match&&t.mode!=="proposal"&&!t.escalate){block(t,"outside mandate");continue}
  if(match){
   const gid=match.g.grantId;
   reservedCaps.set(gid,(reservedCaps.get(gid)??0)+t.amount);
   reservedFunds.set(t.resource,(reservedFunds.get(t.resource)??0n)+BigInt(t.amount));
   decisions.push({taskId:t.taskId,action:"execute",grantId:gid});
  }else decisions.push({taskId:t.taskId,action:"request",grantId:null});
  for(const x of people)busy.add(x);
 }
 return {duplicate:false,decisions,blocked};
}
function outcomeOps(s,t,{status,grantId=null,binding=false}){
 const ops=[];
 if(status==="done"&&t.amount>0)ops.push({type:"ledger",id:key("ledger",t.taskId),resource:t.resource,delta:-t.amount,reason:t.summary,binding});
 ops.push({type:"fact",record:{id:key("outcome",t.taskId),orgType:"outcome",taskId:t.taskId,actor:t.actor,helpers:copy(t.helpers),scope:t.scope,summary:t.summary,status,grantId,resource:t.resource,amount:status==="done"?t.amount:0,at:s.clock.minute,knownBy:[s.player,t.actor,...t.helpers]}});
 return ops;
}
function stepOrganization(s,a,{cadence,tickId,expectedRevision}){
 checkRev(s,a,expectedRevision);validateTick(s,a,cadence,tickId);
 const plan=planOrganization(s,a,{cadence,tickId});if(plan.duplicate)return copy(s);
 const ops=[];
 for(const d of plan.decisions){
  const t=findTask(s,d.taskId);
  if(d.action==="execute")ops.push(...outcomeOps(s,t,{status:"done",grantId:d.grantId}));
  else{
   const k=key("request",t.taskId);
   ops.push({type:"fact",record:{id:k,orgType:"request",taskId:t.taskId,actor:t.actor,summary:t.summary,amount:t.amount,resource:t.resource,at:s.clock.minute,knownBy:[s.player,t.actor]}});
   ops.push({type:"schedule",record:{id:k,due:s.clock.minute,requiresApproval:true,summary:t.summary+" — "+t.amount+" "+(t.resource===null?"(no resource)":s.resources[t.resource].unit),actor:t.actor,knownBy:[s.player,t.actor]}});
  }
 }
 const participants=[...new Set(plan.decisions.flatMap(d=>{const t=findTask(s,d.taskId);return [t.actor,...t.helpers]}))].sort();
 ops.push({type:"fact",record:{id:key("tick",cadence,tickId),orgType:"tick",at:s.clock.minute,participants,knownBy:[]}});
 return submit(s,a,key("step",cadence,tickId),expectedRevision,ops);
}
function resolveTaskRequest(s,a,{taskId,decision,approvalRef,expectedRevision}){
 checkRev(s,a,expectedRevision);approval(approvalRef);ok(["approve","decline"].includes(decision),"invalid player decision");
 const t=findTask(s,taskId),k=key("request",taskId);
 ok(get(s,"request",taskId)?.orgType==="request"&&has(s.agenda,k)&&s.agenda[k].status==="pending"&&s.agenda[k].requiresApproval&&!get(s,"outcome",taskId),"request not pending");
 if(decision==="approve"){
  ok((t.until===null||s.clock.minute<t.until)&&peopleReady(s,t)&&want(s,t),"task no longer feasible");
  ok(funds(s,t),"insufficient funds");
 }
 // Declining closes the agenda without spending; approval posts a binding ledger and outcome atomically.
 return submit(s,a,key("decision",taskId),expectedRevision,[{type:"resolve",id:k,binding:true},...outcomeOps(s,t,{status:decision==="approve"?"done":"declined",binding:true})],approvalRef);
}
// A nonbinding decision closes the old agenda, not the underlying task.
function reviewAgenda(s,t,due){
 return {id:key("review",t.taskId,String(s.revision+1)),taskId:t.taskId,due,requiresApproval:false,summary:"Review prepared proposal: "+t.summary,actor:t.actor,knownBy:[s.player,t.actor,...t.helpers]};
}
function deferTaskRequest(s,a,{taskId,stage="defer",conditions=[],reviewAt,reason,approvalRef,expectedRevision}){
 checkRev(s,a,expectedRevision);approval(approvalRef);
 const t=findTask(s,taskId),k=key("request",taskId),d=key("defer",taskId);
 ok(["in-principle","revise","defer"].includes(stage)&&text(reason),"invalid decision stage");
 ok(Array.isArray(conditions)&&conditions.length<=20&&conditions.every(x=>text(x))&&new Set(conditions).size===conditions.length,"invalid conditions");
 ok(nat(reviewAt)&&reviewAt>s.clock.minute,"review must be future");
 ok(get(s,"request",taskId)?.orgType==="request"&&s.agenda[k]?.status==="pending"&&s.agenda[k].due<=s.clock.minute&&s.agenda[k].requiresApproval&&!get(s,"outcome",taskId)&&!get(s,"defer",taskId),"request not deferable");
 const ag=reviewAgenda(s,t,reviewAt);
 return submit(s,a,d,expectedRevision,[{type:"cancel",id:k,binding:true,reason:"nonbinding "+stage},{type:"fact",record:{id:d,orgType:"defer",taskId,stage,conditions:copy(conditions),reviewAt,reviewId:ag.id,reason,approvalRef,at:s.clock.minute,knownBy:[s.player,t.actor,...t.helpers]}},{type:"schedule",record:ag}],approvalRef);
}
function activeReview(s,t){
 const d=get(s,"defer",t.taskId);
 ok(d?.orgType==="defer"&&!get(s,"outcome",t.taskId),"no open deferred request");
 const ag=Object.values(s.agenda).filter(r=>r.taskId===t.taskId&&r.id.startsWith(key("review",t.taskId)+":")&&r.status==="pending");
 ok(ag.length===1,"invalid review state");return {d,ag:ag[0]};
}
function reviewTaskRequest(s,a,{taskId,decision,reason,approvalRef,reviewAt,revisedTaskId,source,summary,amount,conditionEvidence=[],helperEvidence=[],expectedRevision}){
 checkRev(s,a,expectedRevision);
 const t=findTask(s,taskId),{d,ag}=activeReview(s,t);
 ok(ag.due<=s.clock.minute&&["resubmit","decline","postpone"].includes(decision)&&text(reason),"review not due or invalid");
 const k=key("reviewDecision",taskId,String(s.revision+1));
 const ch={id:k,orgType:"reviewDecision",taskId,reviewId:ag.id,decision,reason,at:s.clock.minute,knownBy:[s.player,t.actor,...t.helpers]};
 if(decision==="postpone"){
  approval(approvalRef);ok(nat(reviewAt)&&reviewAt>s.clock.minute,"review must be future");
  return submit(s,a,k,expectedRevision,[{type:"resolve",id:ag.id,binding:true},{type:"fact",record:{...ch,reviewAt}},{type:"schedule",record:reviewAgenda(s,t,reviewAt)}],approvalRef);
 }
 if(decision==="decline"){
  approval(approvalRef);
  return submit(s,a,k,expectedRevision,[{type:"resolve",id:ag.id,binding:true},{type:"fact",record:ch},...outcomeOps(s,t,{status:"declined",binding:true})],approvalRef);
 }
 ok(approvalRef===undefined,"resubmission is not approval");
 ok(id(revisedTaskId)&&revisedTaskId!==taskId&&!get(s,"task",revisedTaskId)&&!get(s,"request",revisedTaskId)&&!get(s,"outcome",revisedTaskId),"invalid revised task ID");
 ok(sourceKnown(s,source,t.actor)&&known(s.facts[source],s.player),"revised proposal needs known evidence");
 ok(Array.isArray(conditionEvidence)&&conditionEvidence.length===d.conditions.length&&conditionEvidence.every((e,j)=>obj(e)&&e.condition===d.conditions[j]&&sourceKnown(s,e.source,t.actor)&&known(s.facts[e.source],s.player)),"all conditions require known evidence");
 ok(text(summary)&&nat(amount),"invalid revised proposal");
 const nt={taskId:revisedTaskId,actor:t.actor,scope:t.scope,summary,source,resource:t.resource,amount,priority:t.priority,mode:"proposal",escalate:true,until:t.until,helpers:copy(t.helpers),impacts:copy(t.impacts),revises:taskId};
 taskShape(s,nt);ok(nt.until===null||nt.until>s.clock.minute,"task expired; decline or revise separately");
 ok(Array.isArray(helperEvidence)&&helperEvidence.length===nt.helpers.length&&nt.helpers.every((h,j)=>helperEvidence[j]?.helper===h&&sourceKnown(s,helperEvidence[j].source,h)),"renewed helper consent required");
 const consentOps=helperEvidence.map(e=>({type:"fact",record:{id:key("consent",revisedTaskId,e.helper),orgType:"consent",taskId:revisedTaskId,helper:e.helper,source:e.source,at:s.clock.minute,knownBy:[t.actor,e.helper]}}));
 const rk=key("request",revisedTaskId);
 return submit(s,a,k,expectedRevision,[
  {type:"resolve",id:ag.id},
  {type:"fact",record:{...ch,revisedTaskId,conditionEvidence:copy(conditionEvidence),abovePriorQuote:amount>t.amount}},
  ...outcomeOps(s,t,{status:"superseded"}),
  {type:"fact",record:{id:key("task",revisedTaskId),orgType:"task",...nt,at:s.clock.minute,knownBy:[t.actor,...t.helpers]}},
  ...consentOps,
  {type:"fact",record:{id:rk,orgType:"request",taskId:revisedTaskId,actor:t.actor,summary,amount,resource:t.resource,at:s.clock.minute,knownBy:[s.player,t.actor]}},
  {type:"schedule",record:{id:rk,due:s.clock.minute,requiresApproval:true,summary:summary+" — "+amount+" "+(t.resource===null?"(no resource)":s.resources[t.resource].unit),actor:t.actor,knownBy:[s.player,t.actor]}}
 ]);
}
function organizationReport(s,a){
 assertState(s,a);
 const mandates=rows(s,"grant").map(g=>grantUsage(s,findGrant(s,g.grantId)));
 const outcomes=rows(s,"outcome").filter(r=>known(r,s.player)).map(r=>({taskId:r.taskId,actor:r.actor,helpers:copy(r.helpers),scope:r.scope,summary:r.summary,status:r.status,grantId:r.grantId,resource:r.resource,amount:r.amount,at:r.at}));
 const pending=rows(s,"request").filter(r=>!get(s,"outcome",r.taskId)&&s.agenda[r.id]?.status==="pending"&&known(r,s.player)).map(r=>({taskId:r.taskId,actor:r.actor,summary:r.summary,amount:r.amount,resource:r.resource}));
 const deferred=rows(s,"defer").filter(r=>!get(s,"outcome",r.taskId)&&known(r,s.player)).map(r=>{const t=findTask(s,r.taskId),{ag}=activeReview(s,t);return {taskId:r.taskId,stage:r.stage,conditions:copy(r.conditions),reviewAt:ag.due,summary:t.summary,amount:t.amount,resource:t.resource}});
 return {campaignId:s.id,revision:s.revision,mandates,outcomes,pending,deferred};
}

export {grantMandate,revokeMandate,mandateStatus,queueTask,recordConsent,planOrganization,stepOrganization,resolveTaskRequest,organizationReport,deferTaskRequest,reviewTaskRequest};
