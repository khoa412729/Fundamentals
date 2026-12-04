import {uniform} from './core.mjs';
import {assertState,applyCommand} from './integration.mjs';
import {validateAdaptiveProfile,effectiveHuman,adaptiveEligible,adaptiveUtility} from './adaptive-human.mjs';

const ok=(v,m)=>{if(!v)throw Error(m)};
const obj=v=>v!==null&&typeof v==="object"&&!Array.isArray(v);
const str=v=>typeof v==="string"&&v.trim().length>0;
const wid=v=>typeof v==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,47}$/.test(v);
const has=(m,k)=>Object.hasOwn(m,k);
const copy=v=>JSON.parse(JSON.stringify(v));
const known=(r,actor)=>r&&(r.visibility==="public"||Array.isArray(r.knownBy)&&r.knownBy.includes(actor));
const bounded=(n,min,max)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
const axes=["trust","respect","affection","rivalry"];
const key=(kind,...parts)=>"lw:"+kind+":"+parts.join(":");
const actionFacts=s=>Object.values(s.facts).filter(f=>f.kind==="lw.action");
const validateIds=(xs,msg)=>ok(Array.isArray(xs)&&xs.every(wid)&&new Set(xs).size===xs.length,msg);

// Profiles are GM-authored, with domain-specific motives and feasible options.
// Nothing here generates human dialogue or decides a player's behavior.
function validateProfile(p){
 ok(obj(p)&&obj(p.goals)&&Object.keys(p.goals).length<=20,"invalid goals");
 for(const [g,w] of Object.entries(p.goals))ok(wid(g)&&bounded(w,0,100),"invalid goal weight");
 if(p.traits!==undefined)ok(Array.isArray(p.traits)&&p.traits.every(str),"invalid traits");
 ok(Array.isArray(p.options)&&p.options.length<=30,"invalid options");
 const ids=new Set();
 for(const o of p.options){
  ok(obj(o)&&wid(o.id)&&!ids.has(o.id)&&str(o.summary)&&o.summary.length<=1000,"invalid action option");ids.add(o.id);
  ok(["routine","proposal"].includes(o.kind)&&obj(o.impacts),"invalid action kind or impacts");
  for(const [g,v] of Object.entries(o.impacts))ok(has(p.goals,g)&&bounded(v,-100,100),"invalid motive impact");
  ok(bounded(o.cost??0,0,10000)&&bounded(o.cooldown??0,0,Number.MAX_SAFE_INTEGER),"invalid action cost/cooldown");
  for(const k of ["witnesses","claims"])validateIds(o[k]??[],"invalid "+k);
  for(const k of ["requires","excludes"]){
   const refs=o[k]??[];
   ok(Array.isArray(refs)&&refs.length<=100&&refs.every(x=>typeof x==="string"&&x.trim().length>0&&x.length<=200&&!["__proto__","constructor","prototype"].includes(x))&&new Set(refs).size===refs.length,"invalid fact references");
  }
  if(o.once!==undefined)ok(typeof o.once==="boolean","invalid once");
  if(o.requiresStatus!==undefined)ok(str(o.requiresStatus),"invalid status gate");
  if(o.effect!==undefined){
   ok(o.kind==="routine"&&obj(o.effect)&&Object.keys(o.effect).length>0&&Object.keys(o.effect).every(k=>["status","location"].includes(k)),"invalid or binding effect");
   for(const v of Object.values(o.effect))ok(v===null||str(v),"invalid effect value");
  }
 }
 validateAdaptiveProfile(p);
 return true;
}

function actorProfile(s,actor){
 ok(wid(actor)&&actor!==s.player&&has(s.actors,actor),"invalid autonomous actor");
 const p=s.actors[actor].living;validateProfile(p);return p;
}
function knownFacts(s,actor){
 ok(actor===s.player||has(s.actors,actor),"unknown observer");
 return Object.values(s.facts).filter(r=>known(r,actor)).map(copy);
}
function eligible(s,actor,o,now){
 const seen=id=>has(s.facts,id)&&known(s.facts[id],actor);
 if(!(o.requires??[]).every(seen)||(o.excludes??[]).some(seen))return false;
 if(o.requiresStatus!==undefined&&s.actors[actor].status!==o.requiresStatus)return false;
 const past=actionFacts(s).filter(f=>f.actor===actor&&f.option===o.id);
 if(o.once&&past.length)return false;
 if(past.some(f=>now-f.at<(o.cooldown??0)))return false;
 return true;
}
function validateTick(s,a,cadence,tickId){
 assertState(s,a);ok(wid(cadence)&&a.cadences.includes(cadence)&&wid(tickId),"invalid world tick");
 ok(!Object.values(s.agenda).some(r=>r.status==="pending"&&r.due<=s.clock.minute),"resolve due agenda first");
}
function planWorld(s,a,{cadence,tickId,excludedActors=[]}){
 validateTick(s,a,cadence,tickId);
 validateIds(excludedActors,"invalid excluded actors");
 const excluded=new Set(excludedActors);
 const marker=key("tick",cadence,tickId);
 if(has(s.facts,marker)){ok(s.facts[marker].kind==="lw.tick","reserved world id collision");return {duplicate:true,decisions:[]}}
 const actors=Object.keys(s.actors).filter(k=>k!==s.player&&!excluded.has(k)&&s.actors[k].living!==undefined);
 for(const actor of actors)actorProfile(s,actor);
 // Stable seeded arbitration of shared opportunities; actors reason from the same snapshot.
 actors.sort((x,y)=>uniform(s.seed,key("order",cadence,tickId,x))-uniform(s.seed,key("order",cadence,tickId,y))||x.localeCompare(y));
 const claims=new Set(),decisions=[];
 for(const actor of actors){
  const p=actorProfile(s,actor);
  if(s.actors[actor].availability==="unavailable")continue;
  const h=effectiveHuman(s,actor);
  const candidates=p.options.filter(o=>eligible(s,actor,o,s.clock.minute)&&adaptiveEligible(h,o)).map(o=>({o,score:adaptiveUtility(s,actor,p,h,o)}))
   .filter(x=>x.score>0).sort((x,y)=>y.score-x.score||uniform(s.seed,key("choice",cadence,tickId,actor,x.o.id))-uniform(s.seed,key("choice",cadence,tickId,actor,y.o.id))||x.o.id.localeCompare(y.o.id));
  const choice=candidates.find(x=>(x.o.claims??[]).every(c=>!claims.has(c)));
  if(!choice)continue;
  for(const w of choice.o.witnesses??[])ok(w===s.player||has(s.actors,w),"unknown action witness");
  for(const c of choice.o.claims??[])claims.add(c);
  decisions.push({actor,option:copy(choice.o),score:choice.score});
 }
 return {duplicate:false,decisions};
}
function stepWorld(s,a,{cadence,tickId,expectedRevision,excludedActors=[]}){
 ok(expectedRevision===s.revision,"stale world revision");
 assertState(s,a);ok(wid(cadence)&&a.cadences.includes(cadence)&&wid(tickId),"invalid world tick");
 const marker=key("tick",cadence,tickId);
 if(has(s.facts,marker)){ok(s.facts[marker].kind==="lw.tick","reserved world id collision");return copy(s)}
 const plan=planWorld(s,a,{cadence,tickId,excludedActors}),ops=[];
 for(const d of plan.decisions){
  const {actor,option:o}=d,actionId=key("act",cadence,tickId,actor);
  const witnesses=[...new Set([actor,...(o.witnesses??[])])];
  ops.push({type:"fact",record:{id:actionId,kind:"lw.action",actor,option:o.id,summary:o.summary,at:s.clock.minute,knownBy:witnesses}});
  if(o.kind==="routine"&&o.effect)ops.push({type:"actorUpdate",id:actor,...copy(o.effect),reason:actionId});
  if(o.kind==="proposal")ops.push({type:"schedule",record:{id:key("proposal",cadence,tickId,actor),due:s.clock.minute,requiresApproval:true,summary:o.summary,actor,source:actionId,knownBy:[...new Set([...witnesses,s.player])]}});
 }
 ops.push({type:"fact",record:{id:marker,kind:"lw.tick",at:s.clock.minute,cadence,tickId,actionCount:plan.decisions.length,knownBy:[]}});
 return applyCommand(s,a,{id:key("command",cadence,tickId),expectedRevision,authority:"gm",ops});
}

// Interpretations and directional relationship changes are evidence records, not facts about objective truth.
// One observation per observer/subject/source, even across distinct command IDs.
function recordObservation(s,a,{observer,subject,source,interpretation,salience,delta={},expectedRevision}){
 assertState(s,a);ok(expectedRevision===s.revision,"stale observation revision");
 ok(wid(observer)&&wid(subject)&&observer!==subject&&observer!==s.player&&has(s.actors,observer)&&(subject===s.player||has(s.actors,subject)),"invalid participants");
 ok(typeof source==="string"&&source.length<=200&&has(s.facts,source)&&known(s.facts[source],observer),"source not known by observer");
 ok(str(interpretation)&&interpretation.length<=2000&&bounded(salience,0,100),"invalid interpretation");
 ok(obj(delta)&&Object.keys(delta).every(k=>axes.includes(k)&&bounded(delta[k],-100,100)),"invalid relationship delta");
 // Encode source to avoid collisions; cap generated identifiers at integration's limit.
 const memoryId=key("memory",observer,subject,encodeURIComponent(source));
 ok(memoryId.length<=200,"observation key too long");
 ok(!s.memories.some(r=>r.id===memoryId),"observation already recorded");
 const ops=[{type:"memory",record:{id:memoryId,kind:"lw.memory",observer,subject,source,interpretation,salience,knownBy:[observer]}}];
 if(Object.keys(delta).length)ops.push({type:"relation",record:{id:memoryId,kind:"lw.relation",from:observer,to:subject,source,memoryId,delta:copy(delta),at:s.clock.minute,knownBy:[observer]}});
 return applyCommand(s,a,{id:memoryId,expectedRevision,authority:"gm",ops});
}
function relationship(s,observer,subject){
 ok(observer!==s.player&&has(s.actors,observer)&&(subject===s.player||has(s.actors,subject))&&observer!==subject,"invalid participants");
 const records=Object.values(s.relations).filter(r=>r.kind==="lw.relation"&&r.from===observer&&r.to===subject);
 const scores=Object.fromEntries(axes.map(k=>[k,null]));
 for(const r of records)for(const k of axes)if(has(r.delta,k))scores[k]=Math.max(-100,Math.min(100,(scores[k]??0)+r.delta[k]));
 return {from:observer,to:subject,scores,evidence:records.map(r=>r.source)};
}
function recall(s,observer,{subject=null,limit=5,decayMinutes=1440}={}){
 ok(observer===s.player||has(s.actors,observer),"unknown observer");
 ok(bounded(limit,0,50)&&bounded(decayMinutes,1,Number.MAX_SAFE_INTEGER),"invalid recall budget");
 return s.memories.filter(r=>r.kind==="lw.memory"&&r.observer===observer&&known(r,observer)&&(subject===null||r.subject===subject))
  .map(r=>({memory:copy(r),relevance:r.salience/(1+Math.max(0,s.clock.minute-r.at)/decayMinutes)}))
  .sort((a,b)=>b.relevance-a.relevance||b.memory.at-a.memory.at||a.memory.id.localeCompare(b.memory.id)).slice(0,limit);
}
export {validateProfile,knownFacts,planWorld,stepWorld,recordObservation,relationship,recall};
