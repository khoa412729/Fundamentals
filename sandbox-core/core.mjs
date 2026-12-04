function requireThat(ok,msg){if(!ok)throw Error(msg)}

function clone(x){return JSON.parse(JSON.stringify(x))}
const isObject=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const safeId=x=>typeof x==="string"&&x.trim().length>0&&!["__proto__","constructor","prototype"].includes(x);
const own=(map,id)=>safeId(id)&&Object.hasOwn(map,id)?map[id]:undefined;
const approved=cmd=>cmd.authority==="player"&&typeof cmd.approvalRef==="string"&&cmd.approvalRef.trim().length>0;
const tickKey=(tick,id)=>JSON.stringify([tick,id]);

// Old schema-1 checkpoints recorded commands, not completed ticks. Recover only
// evidenced evaluations, including those without a roll; never invent timestamps.
function migrate(s){
 validate(s);
 const copy=clone(s);
 if(!Object.hasOwn(copy,"completedTicks")){
  copy.completedTicks={};
  for(const raw of Object.values(copy.applied)){
   let cmd;try{cmd=JSON.parse(raw)}catch{throw Error("invalid historical command")}
   if(!Array.isArray(cmd?.ops))continue;
   for(const op of cmd.ops)if(op?.type==="evaluate"){
    requireThat(safeId(op.tick)&&safeId(op.tickId),"legacy tick requires explicit review");
    const key=tickKey(op.tick,op.tickId);
    if(!Object.hasOwn(copy.completedTicks,key))copy.completedTicks[key]={at:null,source:"legacy-command"};
   }
  }
 }
 if(!Object.hasOwn(copy,"audit"))copy.audit=[];
 validate(copy);return copy
}

function newCampaign(id,setting,player,minute=0,seed="campaign-v1"){
 requireThat(typeof id==="string"&&id&&Number.isSafeInteger(minute)&&minute>=0,"invalid campaign");
 return {schema:1,id,setting,player,seed,clock:{minute},revision:0,applied:{},resources:{},actors:{},relations:{},facts:{},memories:[],threads:{},agenda:{},events:{},ledger:[],chronicle:[],rules:[],rolls:{},completedTicks:{},audit:[]}
}

function uniform(seed,key){let h=2166136261;for(const c of JSON.stringify([seed,key])){h=Math.imul(h^c.charCodeAt(0),16777619)}h^=h>>>16;h=Math.imul(h,0x7feb352d);h^=h>>>15;h=Math.imul(h,0x846ca68b);h^=h>>>16;return (h>>>0)/4294967296}

function known(record,viewer){return record.visibility==="public"||Array.isArray(record.knownBy)&&record.knownBy.includes(viewer)}

function playerView(s,viewer=s.player){return {id:s.id,setting:s.setting,clock:clone(s.clock),revision:s.revision,resources:Object.fromEntries(Object.entries(s.resources).filter(([,r])=>known(r,viewer)).map(([k,r])=>[k,clone(r)])),facts:Object.values(s.facts).filter(r=>known(r,viewer)).map(clone),threads:Object.values(s.threads).filter(r=>known(r,viewer)).map(clone),events:Object.values(s.events).filter(r=>known(r,viewer)).map(clone),agenda:Object.values(s.agenda).filter(r=>known(r,viewer)).map(clone),memories:s.memories.filter(r=>known(r,viewer)).map(clone),chronicle:s.chronicle.filter(r=>known(r,viewer)).map(clone)}}

function validate(s){
 requireThat(isObject(s)&&s.schema===1&&isObject(s.clock)&&Number.isSafeInteger(s.clock.minute)&&s.clock.minute>=0&&Number.isSafeInteger(s.revision)&&s.revision>=0,"invalid state");
 for(const name of ["applied","resources","actors","relations","facts","threads","agenda","events","rolls"])requireThat(isObject(s[name]),"invalid map "+name);
 for(const name of ["memories","ledger","chronicle","rules"])requireThat(Array.isArray(s[name]),"invalid array "+name);
 for(const [key,value] of Object.entries(s.applied))requireThat(safeId(key)&&typeof value==="string","invalid historical command");
 for(const name of ["resources","actors","relations","facts","threads","agenda","events","rolls"])for(const [key,r] of Object.entries(s[name]))requireThat(safeId(key)&&isObject(r),"invalid record "+name);
 if(Object.hasOwn(s,"completedTicks")){
  requireThat(isObject(s.completedTicks),"invalid completed ticks");
  for(const [key,v] of Object.entries(s.completedTicks)){
   let pair;try{pair=JSON.parse(key)}catch{throw Error("invalid tick key")}
   requireThat(Array.isArray(pair)&&pair.length===2&&pair.every(safeId)&&key===tickKey(...pair)&&isObject(v)&&((v.at===null&&v.source==="legacy-command")||(Number.isSafeInteger(v.at)&&v.at>=0&&v.at<=s.clock.minute&&v.source==="transaction")),"invalid completed tick");
  }
 }
 if(Object.hasOwn(s,"audit"))requireThat(Array.isArray(s.audit)&&s.audit.every(isObject),"invalid audit");
 for(const [k,r] of Object.entries(s.resources))requireThat(Number.isSafeInteger(r.amount)&&(r.min===undefined||Number.isSafeInteger(r.min)&&r.amount>=r.min),`invalid resource ${k}`);
 for(const a of Object.values(s.agenda))requireThat(safeId(a.id)&&Number.isSafeInteger(a.due)&&a.due>=0&&["pending","done","cancelled"].includes(a.status),"invalid agenda");
 for(const e of Object.values(s.events))requireThat(["positive","negative","neutral","mixed"].includes(e.valence)&&Number.isInteger(e.severity)&&e.severity>=1&&e.severity<=5,"invalid event");
 requireThat(new Set(s.ledger.map(x=>x.id)).size===s.ledger.length,"duplicate ledger id");
 return true
}

function transact(original,cmd){
 validate(original);requireThat(isObject(cmd)&&safeId(cmd.id),"invalid command id");
 if(Object.hasOwn(original.applied,cmd.id)){requireThat(original.applied[cmd.id]===JSON.stringify(cmd),"command id collision");return clone(original)}
 requireThat(cmd.expectedRevision===original.revision,"stale revision");
 requireThat(Array.isArray(cmd.ops),"ops array required");
 requireThat(original.revision<Number.MAX_SAFE_INTEGER,"revision overflow");
 if(cmd.approvalRef!==undefined&&cmd.approvalRef!==null)requireThat(typeof cmd.approvalRef==="string"&&cmd.approvalRef.trim(),"invalid approval reference");
 const s=migrate(original), at=()=>s.clock.minute;
 function audit(type,id,before,after,op){
  const reason=op.reason===undefined?(type==="cancel"?"agenda cancelled":"actor state updated"):op.reason;
  requireThat(typeof reason==="string"&&reason.trim(),"reason required");
  const authority=cmd.authority===undefined?"gm":cmd.authority;
  requireThat(typeof authority==="string"&&authority.trim(),"invalid authority");
  s.audit.push({type,id,commandId:cmd.id,at:at(),before:clone(before),after:clone(after),reason,authority,approvalRef:cmd.approvalRef??null});
 }
 const pending=()=>Object.values(s.agenda).filter(a=>a.status==="pending").sort((a,b)=>a.due-b.due||a.id.localeCompare(b.id));
 function unique(map,id){requireThat(safeId(id)&&!Object.hasOwn(map,id),"duplicate or unsafe id")}
 function record(op){requireThat(op.record&&typeof op.record==="object"&&!Array.isArray(op.record),"record required");return clone(op.record)}
 for(const op of cmd.ops){
  requireThat(isObject(op)&&typeof op.type==="string","invalid operation");
  if(Object.hasOwn(op,"binding"))requireThat(typeof op.binding==="boolean","invalid binding flag");
  switch(op.type){
   case "advance":{
    requireThat(Number.isSafeInteger(op.to)&&op.to>=at(),"clock reversal");
    const next=pending()[0];s.clock.minute=next?Math.min(op.to,Math.max(at(),next.due)):op.to;break}
   case "schedule":{const r=record(op);unique(s.agenda,r.id);requireThat(Number.isSafeInteger(r.due)&&r.due>=at(),"past scheduling");s.agenda[r.id]={...r,status:"pending"};break}
   case "resolve":{const a=own(s.agenda,op.id);requireThat(a&&a.status==="pending"&&a.due<=at(),"agenda not due");if(a.requiresApproval||op.binding)requireThat(approved(cmd),"explicit approval required");a.status="done";break}
   case "cancel":{const a=own(s.agenda,op.id);requireThat(a&&a.status==="pending","agenda not pending");if(a.requiresApproval||op.binding)requireThat(approved(cmd),"explicit approval required");const before=clone(a);a.status="cancelled";audit("cancel",op.id,before,a,op);break}
   case "resource":{unique(s.resources,op.id);s.resources[op.id]=record(op);break}
   case "ledger":{const r=own(s.resources,op.resource);requireThat(r&&Number.isSafeInteger(op.delta),"invalid ledger");requireThat(typeof op.id==="string"&&op.id&&!s.ledger.some(x=>x.id===op.id),"duplicate posting");if(op.binding)requireThat(approved(cmd),"approval required");r.amount+=op.delta;s.ledger.push({id:op.id,resource:op.resource,delta:op.delta,at:at(),reason:op.reason||"",approvalRef:cmd.approvalRef||null});break}
   case "fact":case "actor":case "relation":case "thread":case "event":{
    const map=s[{fact:"facts",actor:"actors",relation:"relations",thread:"threads",event:"events"}[op.type]],r=record(op);unique(map,r.id);map[r.id]=r;break}
   case "actorUpdate":{
    const r=own(s.actors,op.id);requireThat(r,"unknown actor");
    const fields=["status","location","role","availability"],allowed=["type","id","reason","binding",...fields];
    requireThat(Object.keys(op).every(k=>allowed.includes(k)),"unsupported actor field");
    requireThat(fields.some(k=>Object.hasOwn(op,k)),"actor update empty");
    if(op.binding)requireThat(approved(cmd),"approval required");
    const before=clone(r);
    for(const k of fields)if(Object.hasOwn(op,k)){requireThat(op[k]===null||(typeof op[k]==="string"&&op[k].trim()),"invalid actor field "+k);r[k]=op[k]}
    audit("actorUpdate",op.id,before,r,op);break}
   case "threadUpdate":{const r=own(s.threads,op.id);requireThat(r,"unknown thread");for(const k of ["status","nextReview","evidence","summary","knownBy","visibility"])if(Object.hasOwn(op,k))r[k]=clone(op[k]);break}
   case "memory":case "history":{const r=record(op),arr=op.type==="memory"?s.memories:s.chronicle;requireThat(r.id&&!arr.some(x=>x.id===r.id),"duplicate record");arr.push({...r,at:at()});break}
   case "commitment":{requireThat(approved(cmd),"approval required");const r=record(op);unique(s.facts,r.id);s.facts[r.id]={...r,kind:"commitment",approvalRef:cmd.approvalRef};break}
   case "roll":{unique(s.rolls,op.key);requireThat(Number.isFinite(op.p)&&op.p>=0&&op.p<=1,"invalid probability");const u=uniform(s.seed,op.key);s.rolls[op.key]={p:op.p,u,hit:u<op.p,at:at()};break}
   case "evaluate":{
    requireThat(safeId(op.tick)&&safeId(op.tickId),"tick id required");
    const completedKey=tickKey(op.tick,op.tickId);
    if(Object.hasOwn(s.completedTicks,completedKey))break;
    requireThat(!pending().some(a=>a.due<=at()),"resolve due agenda first");
    const ruleIds=new Set();
    for(const rule of s.rules){
     requireThat(isObject(rule)&&safeId(rule.id)&&safeId(rule.tick)&&!ruleIds.has(rule.id),"invalid or duplicate rule id");ruleIds.add(rule.id);
     for(const k of ["requires","excludes"])if(Object.hasOwn(rule,k))requireThat(Array.isArray(rule[k])&&rule[k].every(safeId),"invalid rule predicates");
     if(Object.hasOwn(rule,"cooldown"))requireThat(Number.isSafeInteger(rule.cooldown)&&rule.cooldown>=0,"invalid cooldown");
     if(Object.hasOwn(rule,"once"))requireThat(typeof rule.once==="boolean","invalid once flag");
    }
    for(const rule of s.rules.filter(r=>r.tick===op.tick)){
     requireThat(Number.isFinite(rule.p)&&rule.p>=0&&rule.p<=1,"invalid rule probability");
     const key=JSON.stringify([rule.id,op.tickId]);if(Object.hasOwn(s.rolls,key))continue;
     if(rule.once&&Object.values(s.events).some(e=>e.ruleId===rule.id))continue;
     const last=Object.values(s.events).filter(e=>e.ruleId===rule.id).reduce((m,e)=>Math.max(m,e.at),-Infinity);
     if(at()-last<(rule.cooldown||0))continue;
     if(!(rule.requires||[]).every(id=>Object.hasOwn(s.facts,id)))continue;
     if((rule.excludes||[]).some(id=>Object.hasOwn(s.facts,id)))continue;
     const u=uniform(s.seed,key),hit=u<rule.p;s.rolls[key]={p:rule.p,u,hit,at:at()};
     if(hit){unique(s.events,key);s.events[key]={...clone(rule.event),id:key,ruleId:rule.id,at:at(),status:"open"}}
    }
    s.completedTicks[completedKey]={at:at(),source:"transaction"};break}
   default:throw Error("unknown operation "+op.type)
  }
 }
 s.revision++;s.applied[cmd.id]=JSON.stringify(cmd);validate(s);return s
}

function selfTest(){
 let n=0;function check(v){requireThat(v,"self test "+n);n++}function rejects(fn){let ok=false;try{fn()}catch{ok=true}check(ok)}
 let s=newCampaign("test","unspecified","p");
 const tx=(id,ops,extra={})=>({id,expectedRevision:s.revision,ops,...extra});
 const start=tx("start",[{type:"resource",id:"cash",record:{amount:100,min:0,knownBy:["p"]}},{type:"fact",record:{id:"secret",visibility:"private",knownBy:["npc"]}},{type:"schedule",record:{id:"meeting",due:10,requiresApproval:true,knownBy:["p"]}}]);s=transact(s,start);check(s.resources.cash.amount===100);check(transact(s,start).revision===1);check(playerView(s).facts.length===0);
 rejects(()=>transact(s,{...start,id:"stale"}));rejects(()=>transact(s,tx("bad",[{type:"ledger",id:"bad",resource:"cash",delta:-101}])));check(s.resources.cash.amount===100);
 rejects(()=>transact(s,tx("contract",[{type:"commitment",record:{id:"deal"}}])));
 s=transact(s,tx("advance",[{type:"advance",to:100}]));check(s.clock.minute===10);rejects(()=>transact(s,tx("resolve",[{type:"resolve",id:"meeting"}])));
 s=transact(s,tx("resolve",[{type:"resolve",id:"meeting"},{type:"ledger",id:"expense",resource:"cash",delta:-10,binding:true}],{authority:"player",approvalRef:"explicit user instruction"}));check(s.resources.cash.amount===90);
 rejects(()=>transact(s,tx("double",[{type:"ledger",id:"expense",resource:"cash",delta:-10}])));
 s.rules=[{id:"test-rule",tick:"daily",p:1,requires:["secret"],once:true,event:{valence:"mixed",severity:2,knownBy:["npc"]}}];
 s=transact(s,tx("tick",[{type:"evaluate",tick:"daily",tickId:"d1"}]));check(Object.keys(s.events).length===1);check(playerView(s).events.length===0);
 s=transact(s,tx("repeat",[{type:"evaluate",tick:"daily",tickId:"d1"},{type:"evaluate",tick:"daily",tickId:"d2"}]));check(Object.keys(s.rolls).length===1);
 check(uniform("s","k")===uniform("s","k"));check(validate(s));return n
}

export {newCampaign,uniform,playerView,validate,transact,selfTest,migrate};
