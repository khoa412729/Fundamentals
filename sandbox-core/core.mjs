function requireThat(ok,msg){if(!ok)throw Error(msg)}

function clone(x){return JSON.parse(JSON.stringify(x))}

function newCampaign(id,setting,player,minute=0,seed="campaign-v1"){
 requireThat(typeof id==="string"&&id&&Number.isSafeInteger(minute)&&minute>=0,"invalid campaign");
 return {schema:1,id,setting,player,seed,clock:{minute},revision:0,applied:{},resources:{},actors:{},relations:{},facts:{},memories:[],threads:{},agenda:{},events:{},ledger:[],chronicle:[],rules:[],rolls:{}}
}

function uniform(seed,key){let h=2166136261;for(const c of JSON.stringify([seed,key])){h=Math.imul(h^c.charCodeAt(0),16777619)}h^=h>>>16;h=Math.imul(h,0x7feb352d);h^=h>>>15;h=Math.imul(h,0x846ca68b);h^=h>>>16;return (h>>>0)/4294967296}

function known(record,viewer){return record.visibility==="public"||Array.isArray(record.knownBy)&&record.knownBy.includes(viewer)}

function playerView(s,viewer=s.player){return {id:s.id,setting:s.setting,clock:clone(s.clock),revision:s.revision,resources:Object.fromEntries(Object.entries(s.resources).filter(([,r])=>known(r,viewer)).map(([k,r])=>[k,clone(r)])),facts:Object.values(s.facts).filter(r=>known(r,viewer)).map(clone),threads:Object.values(s.threads).filter(r=>known(r,viewer)).map(clone),events:Object.values(s.events).filter(r=>known(r,viewer)).map(clone),agenda:Object.values(s.agenda).filter(r=>known(r,viewer)).map(clone),memories:s.memories.filter(r=>known(r,viewer)).map(clone),chronicle:s.chronicle.filter(r=>known(r,viewer)).map(clone)}}

function validate(s){
 requireThat(s.schema===1&&Number.isSafeInteger(s.clock.minute)&&s.clock.minute>=0&&Number.isSafeInteger(s.revision),"invalid state");
 for(const [k,r] of Object.entries(s.resources))requireThat(Number.isSafeInteger(r.amount)&&(r.min===undefined||Number.isSafeInteger(r.min)&&r.amount>=r.min),`invalid resource ${k}`);
 for(const a of Object.values(s.agenda))requireThat(Number.isSafeInteger(a.due)&&["pending","done","cancelled"].includes(a.status),"invalid agenda");
 for(const e of Object.values(s.events))requireThat(["positive","negative","neutral","mixed"].includes(e.valence)&&Number.isInteger(e.severity)&&e.severity>=1&&e.severity<=5,"invalid event");
 requireThat(new Set(s.ledger.map(x=>x.id)).size===s.ledger.length,"duplicate ledger id");
 return true
}

function transact(original,cmd){
 validate(original);requireThat(typeof cmd.id==="string"&&cmd.id&&cmd.id!=="__proto__"&&cmd.id!=="constructor"&&cmd.id!=="prototype","invalid id");
 if(Object.hasOwn(original.applied,cmd.id)){requireThat(original.applied[cmd.id]===JSON.stringify(cmd),"command id collision");return clone(original)}
 requireThat(cmd.expectedRevision===original.revision,"stale revision");
 const s=clone(original), at=()=>s.clock.minute;
 const pending=()=>Object.values(s.agenda).filter(a=>a.status==="pending").sort((a,b)=>a.due-b.due||a.id.localeCompare(b.id));
 function unique(map,id){requireThat(typeof id==="string"&&id&&!["__proto__","constructor","prototype"].includes(id)&&!Object.hasOwn(map,id),"duplicate or unsafe id")}
 function record(op){requireThat(op.record&&typeof op.record==="object"&&!Array.isArray(op.record),"record required");return clone(op.record)}
 for(const op of cmd.ops||[]){
  switch(op.type){
   case "advance":{
    requireThat(Number.isSafeInteger(op.to)&&op.to>=at(),"clock reversal");
    const next=pending()[0];s.clock.minute=next?Math.min(op.to,Math.max(at(),next.due)):op.to;break}
   case "schedule":{const r=record(op);unique(s.agenda,r.id);requireThat(Number.isSafeInteger(r.due)&&r.due>=at(),"past scheduling");s.agenda[r.id]={...r,status:"pending"};break}
   case "resolve":{const a=s.agenda[op.id];requireThat(a&&a.status==="pending"&&a.due<=at(),"agenda not due");if(a.requiresApproval)requireThat(cmd.approvalRef&&cmd.authority==="player","explicit approval required");a.status="done";break}
   case "resource":{unique(s.resources,op.id);s.resources[op.id]=record(op);break}
   case "ledger":{const r=s.resources[op.resource];requireThat(r&&Number.isSafeInteger(op.delta),"invalid ledger");requireThat(typeof op.id==="string"&&op.id&&!s.ledger.some(x=>x.id===op.id),"duplicate posting");if(op.binding)requireThat(cmd.authority==="player"&&cmd.approvalRef,"approval required");r.amount+=op.delta;s.ledger.push({id:op.id,resource:op.resource,delta:op.delta,at:at(),reason:op.reason||"",approvalRef:cmd.approvalRef||null});break}
   case "fact":case "actor":case "relation":case "thread":case "event":{
    const map=s[{fact:"facts",actor:"actors",relation:"relations",thread:"threads",event:"events"}[op.type]],r=record(op);unique(map,r.id);map[r.id]=r;break}
   case "threadUpdate":{const r=s.threads[op.id];requireThat(r,"unknown thread");for(const k of ["status","nextReview","evidence","summary","knownBy","visibility"])if(Object.hasOwn(op,k))r[k]=clone(op[k]);break}
   case "memory":case "history":{const r=record(op),arr=op.type==="memory"?s.memories:s.chronicle;requireThat(r.id&&!arr.some(x=>x.id===r.id),"duplicate record");arr.push({...r,at:at()});break}
   case "commitment":{requireThat(cmd.authority==="player"&&typeof cmd.approvalRef==="string"&&cmd.approvalRef,"approval required");const r=record(op);unique(s.facts,r.id);s.facts[r.id]={...r,kind:"commitment",approvalRef:cmd.approvalRef};break}
   case "roll":{unique(s.rolls,op.key);requireThat(Number.isFinite(op.p)&&op.p>=0&&op.p<=1,"invalid probability");const u=uniform(s.seed,op.key);s.rolls[op.key]={p:op.p,u,hit:u<op.p,at:at()};break}
   case "evaluate":{
    requireThat(typeof op.tick==="string"&&op.tick&&op.tickId,"tick id required");requireThat(!pending().some(a=>a.due<=at()),"resolve due agenda first");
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
    }break}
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

export {newCampaign,uniform,playerView,validate,transact,selfTest};
