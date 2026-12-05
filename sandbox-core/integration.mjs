import {newCampaign,transact,validate,migrate} from './core.mjs';

const check=(ok,msg)=>{if(!ok)throw Error(msg)};
const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const id=x=>typeof x==="string"&&x.trim().length>0&&x.length<=200&&!["__proto__","constructor","prototype"].includes(x);
const str=x=>typeof x==="string"&&x.trim().length>0;
const copy=x=>JSON.parse(JSON.stringify(x));
const ops=new Set(["advance","schedule","resolve","cancel","resource","ledger","fact","actor","relation","thread","threadUpdate","actorUpdate","event","memory","history","commitment","roll","evaluate"]);
const mapNames=["actors","relations","facts","resources","threads","events","agenda"];
const arrayNames=["memories","chronicle"];
const visible=(r,viewer)=>r.visibility==="public"||Array.isArray(r.knownBy)&&r.knownBy.includes(viewer);

// JSON-only input; reject values that silently change on serialization.
function jsonValue(x,seen=new Set()){
 if(x===null||typeof x==="string"||typeof x==="boolean")return;
 if(typeof x==="number"){check(Number.isFinite(x),"nonfinite JSON number");return}
 check(typeof x==="object"&&!seen.has(x),"invalid/cyclic JSON value");
 check(Array.isArray(x)||Object.getPrototypeOf(x)===Object.prototype||Object.getPrototypeOf(x)===null,"non-JSON object");
 seen.add(x);
 if(Array.isArray(x)){for(let i=0;i<x.length;i++){check(Object.hasOwn(x,i),"sparse array");jsonValue(x[i],seen)}}
 else for(const [k,v] of Object.entries(x)){check(!["__proto__","constructor","prototype"].includes(k),"unsafe JSON key");jsonValue(v,seen)}
 seen.delete(x);
}

// Adapter descriptors are data, not executable code. No generic AP/money/calendar.
function validateAdapter(a){
 jsonValue(a);
 check(object(a)&&id(a.id)&&id(a.version)&&object(a.setting)&&str(a.setting.genre),"invalid adapter identity");
 check(Array.isArray(a.cadences)&&a.cadences.every(id)&&new Set(a.cadences).size===a.cadences.length,"invalid cadences");
 check(object(a.resources)&&Array.isArray(a.allowedOps)&&a.allowedOps.every(x=>ops.has(x))&&new Set(a.allowedOps).size===a.allowedOps.length,"invalid operations");
 check(Array.isArray(a.bindingOps)&&a.bindingOps.every(x=>a.allowedOps.includes(x)),"invalid binding operations");
 for(const [k,r] of Object.entries(a.resources))check(id(k)&&object(r)&&str(r.unit)&&Number.isSafeInteger(r.initial)&&(r.min===undefined||Number.isSafeInteger(r.min)&&r.initial>=r.min),"invalid resource definition");
 return true;
}

function assertState(s,a){
 validate(s);validateAdapter(a);jsonValue(s);
 check(id(s.id)&&id(s.player)&&id(s.seed),"invalid campaign identity");
 check(object(s.setting)&&s.setting.adapterId===a.id&&s.setting.adapterVersion===a.version&&s.setting.genre===a.setting.genre,"adapter mismatch");
 for(const [k,r] of Object.entries(s.resources)){
  check(Object.hasOwn(a.resources,k),"undeclared resource "+k);
  const d=a.resources[k];check(r.unit===d.unit&&r.min===d.min,"resource unit or floor mismatch");
 }
 for(const name of ["actors","relations","facts","threads","events","agenda"])for(const [k,r] of Object.entries(s[name]))check(r.id===k,"record identity mismatch "+name);
 for(const name of arrayNames){const ids=new Set();for(const r of s[name]){check(object(r)&&id(r.id)&&!ids.has(r.id),"invalid history record");ids.add(r.id)}}
 for(const rule of s.rules)check(a.cadences.includes(rule.tick),"undeclared rule cadence");
 return true;
}

function startCampaign(a,{id:campaignId,player,seed,minute=0,initialOps=[]}){
 validateAdapter(a);
 check(id(campaignId)&&id(player)&&id(seed)&&Array.isArray(initialOps),"invalid start");
 let s=newCampaign(campaignId,{...copy(a.setting),adapterId:a.id,adapterVersion:a.version},player,minute,seed);
 const init=Object.entries(a.resources).map(([k,r])=>({type:"resource",id:k,record:{amount:r.initial,unit:r.unit,...(r.min===undefined?{}:{min:r.min}),knownBy:[player]}}));
 if(init.length)s=transact(s,{id:"adapter-init",expectedRevision:s.revision,ops:init});
 if(initialOps.length)s=applyCommand(s,a,{id:"scenario-init",expectedRevision:s.revision,ops:initialOps});
 assertState(s,a);return s;
}

function applyCommand(s,a,cmd){
 assertState(s,a);jsonValue(cmd);
 check(object(cmd)&&Array.isArray(cmd.ops),"invalid command");
 // Exact committed replay must remain equivalent, even after new policy checks.
 if(Object.hasOwn(s.applied,cmd.id))return transact(s,cmd);
 // Organization approvals must close the request and record its matching outcome/expense atomically.
 for(const op of cmd.ops){
  if(!object(op)||!["resolve","cancel"].includes(op.type)||typeof op.id!=="string"||!op.id.startsWith("org:request:"))continue;
  const tid=op.id.slice("org:request:".length),t=s.facts["org:task:"+tid];
  if(op.type==="cancel"&&cmd.id==="org:defer:"+tid){
   const d=cmd.ops.find(x=>x?.type==="fact"&&x.record?.id===cmd.id)?.record;
   const ag=cmd.ops.find(x=>x?.type==="schedule")?.record;
   check(t?.orgType==="task"&&s.facts[op.id]?.orgType==="request"&&s.agenda[op.id]?.status==="pending"&&!s.facts["org:outcome:"+tid]&&cmd.authority==="player"&&str(cmd.approvalRef)&&op.binding===true,"invalid deferral");
   check(d?.orgType==="defer"&&d.taskId===tid&&["in-principle","revise","defer"].includes(d.stage)&&str(d.reason)&&Array.isArray(d.conditions)&&d.conditions.every(str)&&Number.isSafeInteger(d.reviewAt)&&d.reviewAt>s.clock.minute&&d.reviewId==="org:review:"+tid+":"+(s.revision+1),"invalid deferral record");
   check(ag?.id===d.reviewId&&ag.taskId===tid&&ag.due===d.reviewAt&&ag.requiresApproval===false&&cmd.ops.length===3,"deferral needs future review and no expense");
   continue;
  }
  check(op.type==="resolve"&&t?.orgType==="task"&&s.facts[op.id]?.orgType==="request"&&cmd.id==="org:decision:"+tid&&cmd.authority==="player"&&str(cmd.approvalRef),"use resolveTaskRequest");
  const outcomes=cmd.ops.filter(x=>x?.type==="fact"&&x.record?.id==="org:outcome:"+tid);
  check(outcomes.length===1,"missing organization outcome");
  const r=outcomes[0].record;
  check(r.orgType==="outcome"&&r.taskId===tid&&r.actor===t.actor&&r.grantId===null&&r.resource===t.resource&&["done","declined"].includes(r.status)&&r.amount===(r.status==="done"?t.amount:0),"organization outcome mismatch");
  const postings=cmd.ops.filter(x=>x?.type==="ledger");
  check(r.status==="done"&&t.amount>0?postings.length===1&&postings[0].id==="org:ledger:"+tid&&postings[0].resource===t.resource&&postings[0].delta===-t.amount&&postings[0].binding===true:postings.length===0,"organization expense mismatch");
  check(cmd.ops.length===2+postings.length,"unexpected organization decision operation");
 }
 // A review milestone cannot be silently resolved or cancelled.
 for(const op of cmd.ops){
  if(!object(op)||!["resolve","cancel"].includes(op.type)||typeof op.id!=="string"||!op.id.startsWith("org:review:"))continue;
  const ag=s.agenda[op.id],tid=ag?.taskId,t=s.facts["org:task:"+tid],d=s.facts["org:defer:"+tid];
  check(op.type==="resolve"&&ag?.status==="pending"&&ag.due<=s.clock.minute&&t?.orgType==="task"&&d?.orgType==="defer"&&cmd.id==="org:reviewDecision:"+tid+":"+(s.revision+1),"use reviewTaskRequest");
  const ch=cmd.ops.find(x=>x?.type==="fact"&&x.record?.id===cmd.id)?.record;
  check(ch?.orgType==="reviewDecision"&&ch.taskId===tid&&ch.reviewId===op.id&&["resubmit","decline","postpone"].includes(ch.decision)&&str(ch.reason)&&!cmd.ops.some(x=>x?.type==="ledger"),"invalid review closure");
  if(ch.decision==="resubmit"){
   const n=ch.revisedTaskId,nt=cmd.ops.find(x=>x?.type==="fact"&&x.record?.id==="org:task:"+n)?.record,req=cmd.ops.find(x=>x?.type==="fact"&&x.record?.id==="org:request:"+n)?.record,out=cmd.ops.find(x=>x?.type==="fact"&&x.record?.id==="org:outcome:"+tid)?.record,sch=cmd.ops.find(x=>x?.type==="schedule")?.record;
   check(cmd.authority==="gm"&&str(n)&&nt?.orgType==="task"&&nt.taskId===n&&nt.revises===tid&&nt.actor===t.actor&&nt.scope===t.scope&&nt.resource===t.resource&&nt.mode==="proposal"&&req?.orgType==="request"&&req.taskId===n&&req.amount===nt.amount&&sch?.id===req.id&&sch.due===s.clock.minute&&sch.requiresApproval===true&&out?.orgType==="outcome"&&out.taskId===tid&&out.status==="superseded"&&out.amount===0&&Array.isArray(nt.helpers)&&JSON.stringify(nt.helpers)===JSON.stringify(t.helpers)&&nt.helpers.every(h=>cmd.ops.some(x=>x?.type==="fact"&&x.record?.id==="org:consent:"+n+":"+h&&x.record.orgType==="consent"&&x.record.helper===h&&x.record.taskId===n))&&cmd.ops.length===6+nt.helpers.length,"incomplete revised proposal");
  }else if(ch.decision==="decline"){
   const out=cmd.ops.find(x=>x?.type==="fact"&&x.record?.id==="org:outcome:"+tid)?.record;
   check(cmd.authority==="player"&&str(cmd.approvalRef)&&op.binding===true&&out?.orgType==="outcome"&&out.taskId===tid&&out.status==="declined"&&out.amount===0&&cmd.ops.length===3,"invalid review decline");
  }else{
   const sch=cmd.ops.find(x=>x?.type==="schedule")?.record;
   check(cmd.authority==="player"&&str(cmd.approvalRef)&&op.binding===true&&Number.isSafeInteger(ch.reviewAt)&&ch.reviewAt>s.clock.minute&&sch?.id==="org:review:"+tid+":"+(s.revision+1)&&sch.taskId===tid&&sch.due===ch.reviewAt&&sch.requiresApproval===false&&cmd.ops.length===3,"invalid review postponement");
  }
 }
 for(const op of cmd.ops){
  check(object(op)&&a.allowedOps.includes(op.type),"adapter operation not allowed");
  if(a.bindingOps.includes(op.type))check(cmd.authority==="player"&&str(cmd.approvalRef),"adapter approval required");
  if(op.type==="resource")check(Object.hasOwn(a.resources,op.id)&&op.record?.unit===a.resources[op.id].unit&&op.record?.min===a.resources[op.id].min,"undeclared resource or inconsistent units");
  if(op.type==="ledger")check(Object.hasOwn(a.resources,op.resource),"undeclared ledger resource");
  if(op.type==="evaluate")check(a.cadences.includes(op.tick),"undeclared cadence");
 }
 const next=transact(s,cmd);assertState(next,a);return next;
}

// Full checkpoint is GM-only. Deterministic noncryptographic checksum catches accidental corruption.
function stable(x){if(Array.isArray(x))return "["+x.map(stable).join(",")+"]";if(object(x))return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+stable(x[k])).join(",")+"}";return JSON.stringify(x)}
function checksum(x){let h=2166136261;for(const c of stable(x)){h=Math.imul(h^c.codePointAt(0),16777619)}return (h>>>0).toString(16).padStart(8,"0")}
function validateScene(scene){
 check(object(scene)&&id(scene.id)&&Array.isArray(scene.actorIds)&&scene.actorIds.every(id)&&Array.isArray(scene.factIds)&&scene.factIds.every(id),"invalid scene refs");
 check(Object.keys(scene).every(k=>["id","actorIds","factIds","locationId","pendingAgendaId"].includes(k)),"scene accepts references only");
 for(const k of ["locationId","pendingAgendaId"])if(scene[k]!==undefined&&scene[k]!==null)check(id(scene[k]),"invalid scene reference");
}
function validateSceneState(scene,s){
 validateScene(scene);
 for(const k of scene.actorIds)check(Object.hasOwn(s.actors,k),"missing scene actor");
 for(const k of scene.factIds)check(Object.hasOwn(s.facts,k),"missing scene fact");
 if(scene.pendingAgendaId)check(Object.hasOwn(s.agenda,scene.pendingAgendaId)&&s.agenda[scene.pendingAgendaId].status==="pending","invalid pending decision");
}
function makeCheckpoint(s,a,scene,{noncanon=false}={}){
 assertState(s,a);jsonValue(scene);validateSceneState(scene,s);check(typeof noncanon==="boolean","invalid canon flag");
 const body={format:1,engine:"1.3",campaignId:s.id,revision:s.revision,minute:s.clock.minute,adapter:copy(a),scene:copy(scene),noncanon,state:copy(s)};
 return {...body,checksum:checksum(body)};
}
function loadCheckpoint(packet,a,{campaignId}={}){
 jsonValue(packet);check(object(packet)&&packet.format===1&&packet.engine==="1.3","unsupported checkpoint format");
 const {checksum:stored,...body}=packet;
 check(stored===checksum(body),"checkpoint checksum mismatch");
 check(typeof body.noncanon==="boolean","invalid canon flag");
 validateAdapter(a);check(stable(body.adapter)===stable(a),"adapter content/version mismatch");
 check(body.campaignId===body.state?.id&&body.revision===body.state?.revision&&body.minute===body.state?.clock?.minute,"checkpoint metadata mismatch");
 if(campaignId!==undefined)check(campaignId===body.campaignId,"campaign mismatch");
 const state=migrate(body.state);assertState(state,a);validateSceneState(body.scene,state);
 return {state,scene:copy(body.scene),noncanon:body.noncanon};
}

// Read-only context. Explicit IDs first, due agenda next, recent relevant records last.
// Player projection never copies arbitrary fields, private records, full setting, seed, audit, rules or command log.
const publicFields={actors:["name","status","location","role","availability"],relations:["label","summary"],facts:["kind","summary","text"],resources:["amount","unit"],threads:["status","summary","nextReview"],events:["valence","severity","status","summary"],agenda:["status","due","summary","requiresApproval"],memories:["summary","at"],chronicle:["summary","at"]};
function publicRecord(name,key,r){
 const out={id:key};
 for(const k of publicFields[name])if(Object.hasOwn(r,k)&&(r[k]===null||["string","number","boolean"].includes(typeof r[k])))out[k]=r[k];
 return out;
}
function related(r,ids){return [r.actor,r.subject,r.observer,r.from,r.to,...(Array.isArray(r.actorIds)?r.actorIds:[])].some(x=>ids.has(x))}
function selectContext(s,a,{mode="gm",viewer=s.player,actorIds=[],factIds=[],maxRecords=24,maxChars=12000}={}){
 assertState(s,a);check(["gm","player"].includes(mode)&&id(viewer),"invalid context mode");
 check(Array.isArray(actorIds)&&actorIds.every(id)&&Array.isArray(factIds)&&factIds.every(id),"invalid focus");
 check(Number.isSafeInteger(maxRecords)&&maxRecords>=1&&maxRecords<=200&&Number.isSafeInteger(maxChars)&&maxChars>=256&&maxChars<=100000,"invalid context budget");
 // A player can only request their own view through this public interface.
 if(mode==="player")check(viewer===s.player,"viewer mismatch");
 const result={campaignId:s.id,revision:s.revision,minute:s.clock.minute,records:[],truncated:false};
 const candidates=[],seen=new Set(),focus=new Set(actorIds);
 function add(name,key,r,priority){if(!r||(mode==="player"&&!visible(r,viewer)))return;const token=JSON.stringify([name,key]);if(seen.has(token))return;seen.add(token);candidates.push({name,key,r,priority})}
 for(const key of actorIds)if(Object.hasOwn(s.actors,key))add("actors",key,s.actors[key],0);
 for(const key of factIds)if(Object.hasOwn(s.facts,key))add("facts",key,s.facts[key],0);
 for(const [key,r] of Object.entries(s.agenda).sort((a,b)=>a[1].due-b[1].due||a[0].localeCompare(b[0])))if(r.status==="pending")add("agenda",key,r,r.due<=s.clock.minute?0:1);
 for(const name of mapNames)for(const [key,r] of Object.entries(s[name]))if(name==="resources"||related(r,focus))add(name,key,r,2);
 for(const name of arrayNames)for(const r of [...s[name]].reverse())if(related(r,focus)||name==="chronicle")add(name,r.id,r,3);
 candidates.sort((a,b)=>a.priority-b.priority);
 for(const {name,key,r} of candidates){
  const data=mode==="gm"?copy(r):publicRecord(name,key,r);
  // An autonomous private location/status change is not a player discovery.
  // Hide affected fields rather than invent a last-known value.
  if(mode==="player"&&name==="actors"){
   for(const field of ["location","status"]){
    const last=[...(s.audit??[])].reverse().find(x=>x.type==="actorUpdate"&&x.id===key&&x.before?.[field]!==x.after?.[field]);
    if(last&&typeof last.reason==="string"&&last.reason.startsWith("lw:act:")){
     const source=Object.hasOwn(s.facts,last.reason)?s.facts[last.reason]:null;
     if(!source||source.kind!=="lw.action"||!visible(source,viewer))delete data[field];
    }
   }
  }
  const item={type:name,data};
  if(result.records.length>=maxRecords){result.truncated=true;break}
  const trial={...result,records:[...result.records,item],truncated:true};
  if(JSON.stringify(trial).length>maxChars){result.truncated=true;continue}
  result.records.push(item);
 }
 check(JSON.stringify(result).length<=maxChars,"context metadata exceeds budget");
 return result;
}

// Derived history digest; never prune canonical chronology, ledger, applied commands or roll history.
function historyDigest(s,a,{limit=12,mode="gm",viewer=s.player,maxChars=6000}={}){
 assertState(s,a);check(Number.isSafeInteger(limit)&&limit>=0&&limit<=200&&Number.isSafeInteger(maxChars)&&maxChars>=128&&maxChars<=100000,"invalid history limit");
 check(["gm","player"].includes(mode)&&id(viewer)&&(mode==="gm"||viewer===s.player),"invalid history viewer");
 const rows=s.chronicle.filter(r=>mode==="gm"||visible(r,viewer));
 const entries=[];
 for(const r of rows.slice(Math.max(0,rows.length-limit)).reverse()){
  const item={id:r.id,at:r.at??null,summary:typeof r.summary==="string"?r.summary:null};
  if(JSON.stringify({entries:[item,...entries],omitted:rows.length}).length<=maxChars)entries.unshift(item);
 }
 return {entries,omitted:rows.length-entries.length};
}

export {validateAdapter,assertState,startCampaign,applyCommand,makeCheckpoint,loadCheckpoint,selectContext,historyDigest};
