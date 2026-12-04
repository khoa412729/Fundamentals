import {assertState,applyCommand} from './integration.mjs';

const ahOk=(v,m)=>{if(!v)throw Error(m)};
const ahObj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const ahId=x=>typeof x==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,47}$/.test(x)&&!["constructor","prototype","__proto__"].includes(x);
const ahHas=(x,k)=>Object.hasOwn(x,k);
const ahInt=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
const ahKnown=(r,actor)=>r&&(r.visibility==="public"||Array.isArray(r.knownBy)&&r.knownBy.includes(actor));
const ahClamp=(x,min,max)=>Math.max(min,Math.min(max,x));
const ahAxes=["trust","respect","affection","rivalry"];
const ahRecordId=(actor,source)=>"ah:change:"+actor+":"+encodeURIComponent(source);
const ahCopy=x=>JSON.parse(JSON.stringify(x));

function validateAdaptiveProfile(p){
 ahOk(ahObj(p)&&ahObj(p.goals)&&Array.isArray(p.options),"invalid adaptive base");
 const a=p.adaptive??{};
 ahOk(ahObj(a)&&Object.keys(a).every(k=>["skills","beliefTopics","goalWindows","memoryDecayMinutes"].includes(k)),"invalid adaptive profile");
 const skills=a.skills??{},topics=a.beliefTopics??[],windows=a.goalWindows??{};
 ahOk(ahObj(skills)&&Object.keys(skills).length<=20,"invalid skills");
 for(const [k,v] of Object.entries(skills))ahOk(ahId(k)&&ahInt(v,0,100),"invalid skill");
 ahOk(Array.isArray(topics)&&topics.length<=20&&topics.every(ahId)&&new Set(topics).size===topics.length,"invalid belief topics");
 ahOk(ahObj(windows),"invalid goal windows");
 for(const [g,w] of Object.entries(windows)){
  ahOk(ahHas(p.goals,g)&&ahObj(w)&&Object.keys(w).every(k=>["from","until"].includes(k)),"invalid goal window");
  ahOk(ahInt(w.from??0,0,Number.MAX_SAFE_INTEGER)&&ahInt(w.until??Number.MAX_SAFE_INTEGER,1,Number.MAX_SAFE_INTEGER)&&(w.from??0)<(w.until??Number.MAX_SAFE_INTEGER),"invalid goal horizon");
 }
 ahOk(ahInt(a.memoryDecayMinutes??1440,1,Number.MAX_SAFE_INTEGER),"invalid memory decay");
 for(const o of p.options){
  const d=o.adaptive??{};
  ahOk(ahObj(d)&&Object.keys(d).every(k=>["skillMin","beliefRange","relationBias","memoryBias"].includes(k)),"invalid adaptive option");
  const sm=d.skillMin??{},br=d.beliefRange??{};
  ahOk(ahObj(sm)&&ahObj(br),"invalid adaptive gates");
  for(const [k,v] of Object.entries(sm))ahOk(ahHas(skills,k)&&ahInt(v,0,100),"invalid skill requirement");
  for(const [k,v] of Object.entries(br))ahOk(topics.includes(k)&&ahObj(v)&&Object.keys(v).every(x=>["min","max"].includes(x))&&ahInt(v.min??-100,-100,100)&&ahInt(v.max??100,-100,100)&&(v.min??-100)<=(v.max??100),"invalid belief requirement");
  const rb=d.relationBias??[],mb=d.memoryBias??[];
  ahOk(Array.isArray(rb)&&rb.length<=10&&Array.isArray(mb)&&mb.length<=10,"invalid bias list");
  const rkeys=new Set(),mkeys=new Set();
  for(const r of rb){
   ahOk(ahObj(r)&&Object.keys(r).every(k=>["subject","axis","weight"].includes(k))&&ahId(r.subject)&&ahAxes.includes(r.axis)&&ahInt(r.weight,-100,100),"invalid relation bias");
   const k=r.subject+":"+r.axis;ahOk(!rkeys.has(k),"duplicate relation bias");rkeys.add(k);
  }
  for(const m of mb){
   ahOk(ahObj(m)&&Object.keys(m).every(k=>["source","weight"].includes(k))&&typeof m.source==="string"&&m.source.trim()&&m.source.length<=200&&ahInt(m.weight,-100,100),"invalid memory bias");
   ahOk(!mkeys.has(m.source),"duplicate memory bias");mkeys.add(m.source);
  }
 }
 return true;
}

function ahBase(s,actor){
 ahOk(ahId(actor)&&actor!==s.player&&ahHas(s.actors,actor),"invalid adaptive actor");
 const p=s.actors[actor].living;validateAdaptiveProfile(p);return p;
}
function ahValidateChanges(p,changes){
 ahOk(ahObj(changes)&&Object.keys(changes).every(k=>["goals","skills","beliefs"].includes(k)),"invalid adaptation changes");
 const domains={goals:Object.keys(p.goals),skills:Object.keys(p.adaptive?.skills??{}),beliefs:p.adaptive?.beliefTopics??[]};
 let n=0;
 for(const [kind,values] of Object.entries(changes)){
  ahOk(ahObj(values),"invalid change map");
  for(const [k,v] of Object.entries(values)){
   const max=kind==="goals"?25:kind==="skills"?20:100;
   ahOk(domains[kind].includes(k)&&ahInt(v,-max,max)&&v!==0,"invalid or undeclared change");n++;
  }
 }
 ahOk(n>0,"empty adaptation");
}
function recordAdaptation(s,a,{actor,source,changes,reason,expectedRevision}){
 assertState(s,a);ahOk(expectedRevision===s.revision,"stale adaptation revision");
 const p=ahBase(s,actor);
 ahOk(typeof source==="string"&&source.trim()&&source.length<=200&&ahHas(s.facts,source)&&ahKnown(s.facts[source],actor),"adaptation source not known");
 ahOk(!["ah.change","lw.tick"].includes(s.facts[source].kind),"not independent evidence");
 ahOk(typeof reason==="string"&&reason.trim()&&reason.length<=2000,"adaptation reason required");
 ahValidateChanges(p,changes);effectiveHuman(s,actor);
 const id=ahRecordId(actor,source);ahOk(id.length<=200&&!ahHas(s.facts,id),"duplicate or oversized adaptation");
 return applyCommand(s,a,{id,expectedRevision,authority:"gm",ops:[{type:"fact",record:{id,kind:"ah.change",actor,source,changes:ahCopy(changes),reason,at:s.clock.minute,revision:s.revision+1,knownBy:[actor]}}]});
}

function effectiveHuman(s,actor){
 const p=ahBase(s,actor),a=p.adaptive??{};
 const goals=ahCopy(p.goals),skills=ahCopy(a.skills??{}),beliefs=Object.fromEntries((a.beliefTopics??[]).map(k=>[k,null])),evidence=[];
 const records=Object.values(s.facts).filter(r=>r.kind==="ah.change"&&r.actor===actor);
 const revisions=new Set();
 for(const r of records){
  ahOk(ahInt(r.revision,1,s.revision)&&!revisions.has(r.revision),"invalid adaptation revision");revisions.add(r.revision);
 }
 records.sort((x,y)=>x.revision-y.revision);
 for(const r of records){
  ahOk(r.id===ahRecordId(actor,r.source)&&ahKnown(r,actor)&&ahHas(s.facts,r.source)&&ahKnown(s.facts[r.source],actor)&&!["ah.change","lw.tick"].includes(s.facts[r.source].kind),"invalid adaptation evidence");
  ahOk(ahInt(r.at,0,s.clock.minute),"invalid adaptation time");
  ahValidateChanges(p,r.changes);
  for(const [kind,target] of [["goals",goals],["skills",skills],["beliefs",beliefs]])for(const [k,v] of Object.entries(r.changes[kind]??{}))target[k]=ahClamp((target[k]??0)+v,kind==="beliefs"?-100:0,100);
  evidence.push(r.source);
 }
 const activeGoals=Object.keys(goals).filter(k=>{
  const w=a.goalWindows?.[k]??{};
  return s.clock.minute>=(w.from??0)&&s.clock.minute<(w.until??Infinity);
 });
 return {goals,skills,beliefs,activeGoals,evidence};
}
function adaptiveEligible(h,o){
 const d=o.adaptive??{};
 for(const [k,v] of Object.entries(d.skillMin??{}))if(h.skills[k]<v)return false;
 for(const [k,v] of Object.entries(d.beliefRange??{})){
  const b=h.beliefs[k];if(b===null||b===undefined||b<(v.min??-100)||b>(v.max??100))return false;
 }
 return true;
}
function adaptiveUtility(s,actor,p,h,o){
 const d=o.adaptive??{};
 let total=Object.entries(o.impacts).reduce((n,[g,v])=>n+(h.activeGoals.includes(g)?h.goals[g]*v:0),0)-(o.cost??0);
 for(const r of d.relationBias??[]){
  ahOk(r.subject!==actor&&(r.subject===s.player||ahHas(s.actors,r.subject)),"invalid relation bias subject");
  let value=null;
  for(const e of Object.values(s.relations))if(e.kind==="lw.relation"&&e.from===actor&&e.to===r.subject&&ahKnown(e,actor)&&ahHas(e.delta,r.axis))value=ahClamp((value??0)+e.delta[r.axis],-100,100);
  total+=(value??0)*r.weight;
 }
 for(const m of d.memoryBias??[]){
  let relevance=0;
  for(const e of s.memories)if(e.kind==="lw.memory"&&e.observer===actor&&e.source===m.source&&ahKnown(e,actor)){
   relevance=Math.max(relevance,e.salience/(1+Math.max(0,s.clock.minute-e.at)/(p.adaptive?.memoryDecayMinutes??1440)));
  }
  total+=Math.round(relevance*m.weight);
 }
 return total;
}

export {validateAdaptiveProfile,recordAdaptation,effectiveHuman,adaptiveEligible,adaptiveUtility};
