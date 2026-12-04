import {assertState,applyCommand} from './integration.mjs';
import {stepOrganization} from './organization.mjs';
import {stepWorld} from './living-world.mjs';
import {closeInitiative} from './factions.mjs';

const ok=(v,m)=>{if(!v)throw Error(m)};
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const id=x=>typeof x==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,47}$/.test(x)&&!["constructor","prototype","__proto__"].includes(x);
const factId=x=>typeof x==="string"&&x.trim().length>0&&x.length<=200&&!["constructor","prototype","__proto__"].includes(x);
const nat=x=>Number.isSafeInteger(x)&&x>=0;
const has=(m,k)=>Object.hasOwn(m,k);
const copy=x=>JSON.parse(JSON.stringify(x));
const key=(phase,c,t)=>"orch:"+phase+":"+c+":"+t;
const get=(s,k)=>has(s.facts,k)?s.facts[k]:null;
const knows=(r,x)=>r&&(r.visibility==="public"||Array.isArray(r.knownBy)&&r.knownBy.includes(x));
function stable(x){if(Array.isArray(x))return "["+x.map(stable).join(",")+"]";if(obj(x))return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+stable(x[k])).join(",")+"}";return JSON.stringify(x)}
const openAgenda=s=>Object.values(s.agenda).filter(r=>r.status==="pending"&&r.due<=s.clock.minute).sort((a,b)=>a.due-b.due||a.id.localeCompare(b.id));
const initiatives=s=>Object.values(s.facts).filter(r=>r.facType==="initiative"&&!get(s,"fac:result:"+r.initiative)).sort((a,b)=>a.closes-b.closes||a.initiative.localeCompare(b.initiative));
const dueInitiatives=s=>initiatives(s).filter(r=>r.closes<=s.clock.minute||get(s,"fac:end:"+r.group));
const starts=s=>Object.values(s.facts).filter(r=>r.orchType==="start");
const done=(s,r)=>get(s,key("done",r.cadence,r.tickId));
const ownPhase=(s,r,phase)=>get(s,key(phase,r.cadence,r.tickId));
const submit=(s,a,commandId,ops)=>applyCommand(s,a,{id:commandId,expectedRevision:s.revision,authority:"gm",ops});
const privateFact=(id,fields)=>({type:"fact",record:{id,...fields,knownBy:[]}});
function validateRules(s,rules){
 ok(Array.isArray(rules)&&rules.length<=30,"invalid consequence list");
 const ids=new Set();
 for(const r of rules){
  ok(obj(r)&&Object.keys(r).every(k=>["id","source","match","summary","knownBy"].includes(k))&&id(r.id)&&!ids.has(r.id),"invalid consequence ID");ids.add(r.id);
  ok(factId(r.source)&&typeof r.summary==="string"&&r.summary.trim()&&r.summary.length<=1000,"invalid consequence source/summary");
  ok(Array.isArray(r.knownBy)&&r.knownBy.length<=50&&new Set(r.knownBy).size===r.knownBy.length&&r.knownBy.every(x=>x===s.player||id(x)&&has(s.actors,x)),"invalid consequence recipients");
  if(r.match!==undefined){
   ok(obj(r.match)&&Object.keys(r.match).length>0&&Object.keys(r.match).every(k=>["status","option","scope","issue","kind","orgType","facType"].includes(k))&&Object.values(r.match).every(v=>typeof v==="string"),"invalid consequence match");
  }
 }
}
function sourceEligible(r){
 return r&&(r.kind==="lw.action"||r.orgType==="outcome"||r.facType==="result"||r.facType==="report"||r.kind==="orch.effect");
}
function consequenceOps(s,start){
 const out=[];
 // Snapshot only: newly generated effects cannot recursively feed another rule in this phase.
 for(const rule of start.consequences){
  const source=get(s,rule.source);
  if(!sourceEligible(source)||!Object.entries(rule.match??{}).every(([k,v])=>source[k]===v))continue;
  ok(rule.knownBy.every(x=>knows(source,x)),"consequence cannot disclose unknown source");
  const k=key("effect",start.cadence,start.tickId)+":"+rule.id;
  ok(!has(s.facts,k),"consequence ID collision");
  out.push({type:"fact",record:{id:k,kind:"orch.effect",source:rule.source,summary:rule.summary,at:s.clock.minute,knownBy:copy(rule.knownBy)}});
 }
 return out;
}
function intervalView(s,a){
 assertState(s,a);
 return starts(s).map(r=>({cadence:r.cadence,tickId:r.tickId,from:r.from,target:r.target,completed:!!done(s,r)})).sort((x,y)=>x.target-y.target||x.cadence.localeCompare(y.cadence)||x.tickId.localeCompare(y.tickId));
}
function runInterval(original,a,{cadence,tickId,target,expectedRevision,consequences,maxTransitions=200}){
 assertState(original,a);ok(expectedRevision===original.revision,"stale interval revision");
 ok(id(cadence)&&a.cadences.includes(cadence)&&id(tickId)&&nat(target)&&nat(maxTransitions)&&maxTransitions>=1&&maxTransitions<=200,"invalid interval");
 let s=original,transitions=0;
 const startKey=key("start",cadence,tickId),doneKey=key("done",cadence,tickId);
 const orgKey="org:tick:"+cadence+":"+tickId,lwKey="lw:tick:"+cadence+":"+tickId,eventKey=JSON.stringify([cadence,tickId]);
 let start=get(s,startKey);
 const result=(status,phase,pending=[])=>({state:copy(s),status,phase,transitions,pending:copy(pending)});
 function commit(commandId,ops){s=submit(s,a,commandId,ops);transitions++}
 if(start){
  ok(start.orchType==="start"&&start.target===target&&start.cadence===cadence&&start.tickId===tickId,"interval identity or target changed");
  validateRules(s,start.consequences);
  if(consequences!==undefined){validateRules(s,consequences);ok(stable(consequences)===stable(start.consequences),"interval consequences changed")}
  if(get(s,doneKey)){ok(get(s,doneKey).orchType==="done","invalid completion marker");return result("complete","done")}
 }else{
  const rules=consequences??[];validateRules(s,rules);
  ok(target>s.clock.minute,"new interval must advance time");
  ok(!starts(s).some(r=>!done(s,r)),"another interval is in progress");
  ok(!get(s,orgKey)&&!get(s,lwKey)&&!has(s.completedTicks??{},eventKey)&&!get(s,doneKey)&&!get(s,key("effects",cadence,tickId)),"interval phase already processed outside orchestrator");
  ok(!starts(s).some(r=>r.cadence===cadence&&r.target===target),"interval boundary already registered");
  commit(startKey,[privateFact(startKey,{orchType:"start",cadence,tickId,from:s.clock.minute,target,consequences:copy(rules)})]);
  start=get(s,startKey);
 }
 ok(s.clock.minute>=start.from&&s.clock.minute<=start.target,"clock outside open interval");
 const validateOrder=()=>{
  const o=get(s,orgKey),l=get(s,lwKey),e=ownPhase(s,start,"effects"),v=has(s.completedTicks??{},eventKey);
  ok(!l||o,"human phase precedes organization");
  ok(!e||o&&l,"effects precede required phases");
  ok(!v||o&&l&&e,"events precede required phases");
 };
 validateOrder();
 while(transitions<maxTransitions){
  const pending=openAgenda(s);
  if(pending.length)return result("blocked","agenda",pending.map(r=>r.id));
  const due=dueInitiatives(s)[0];
  if(due){s=closeInitiative(s,a,{initiative:due.initiative,expectedRevision:s.revision});transitions++;continue}
  if(s.clock.minute<target){
   ok(!get(s,orgKey)&&!get(s,lwKey)&&!ownPhase(s,start,"effects")&&!has(s.completedTicks??{},eventKey),"phase processed before interval boundary");
   const next=initiatives(s).find(r=>r.closes>s.clock.minute);
   const to=next?Math.min(target,next.closes):target;
   const old=s.clock.minute;
   commit(key("advance",cadence,tickId)+":"+String(old),[{type:"advance",to}]);
   ok(s.clock.minute>old,"interval made no clock progress");continue;
  }
  if(!get(s,orgKey)){s=stepOrganization(s,a,{cadence,tickId,expectedRevision:s.revision});transitions++;continue}
  const org=get(s,orgKey);
  ok(org.orgType==="tick"&&org.at===target&&Array.isArray(org.participants)&&org.participants.every(id),"invalid organization phase marker");
  if(!get(s,lwKey)){s=stepWorld(s,a,{cadence,tickId,excludedActors:org.participants,expectedRevision:s.revision});transitions++;continue}
  const lw=get(s,lwKey);ok(lw.kind==="lw.tick"&&lw.at===target,"invalid human phase marker");
  if(!ownPhase(s,start,"effects")){
   const marker=key("effects",cadence,tickId);
   commit(marker,[...consequenceOps(s,start),privateFact(marker,{orchType:"effects",cadence,tickId,at:target})]);continue;
  }
  if(!has(s.completedTicks??{},eventKey)){
   commit(key("events",cadence,tickId),[{type:"evaluate",tick:cadence,tickId}]);continue;
  }
  ok(s.completedTicks[eventKey].at===target,"invalid event phase marker");
  commit(doneKey,[privateFact(doneKey,{orchType:"done",cadence,tickId,at:target})]);
  return result("complete","done");
 }
 // A newly created decision barrier is more important than the transition budget.
 const pending=openAgenda(s);
 if(pending.length)return result("blocked","agenda",pending.map(r=>r.id));
 return result("paused","budget");
}
export {runInterval,intervalView};
