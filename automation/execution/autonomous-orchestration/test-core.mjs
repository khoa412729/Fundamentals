import {orchestrationCore} from './core.mjs';
const runTests = function runTests(core){
 const {init,reduce}=core;const spec={id:"ACC-ORCH-TEST",expires:7200000,nodes:[{id:"A",command:"SYSTEM_HEALTH",deps:[]},{id:"B",command:"PING",deps:["A"]},{id:"C",command:"PING",deps:["A"]},{id:"D",command:"SYSTEM_HEALTH",deps:["B","C"]}]};
 const start=()=>init(spec,0);const apply=(s,type,args={},t=1)=>reduce(s,{type,expectedRevision:s.revision,...args},t);
 const dispatch=(s,id,t=1)=>apply(s,"DISPATCH",{nodeId:id},t);const result=(s,id,t=2)=>{let n=s.nodes.find(x=>x.id===id);return apply(s,"RESULT",{nodeId:id,taskId:n.taskId,receipt:{status:"DONE",command:n.command,processed:t,value:n.command==="PING"?"PONG":{runtimeVersion:"1.1.6",workerTriggers:1,maxBatch:20,checkedAtUtc:new Date(t).toISOString()}}},t)};
 const reserve=(s,t=3)=>apply(s,"RESERVE",{eventId:s.active.eventId},t);
 const ackArgs=s=>({eventId:s.active.eventId,sequence:s.active.sequence,correlationId:s.id,taskId:s.active.taskId,decision:"ACCEPT"});
 const ack=(s,t=4)=>apply(s,"ACK",ackArgs(s),t);
 const pending=()=>result(dispatch(start(),"A"),"A");const sent=()=>reserve(pending());const assert=(b)=>{if(!b)throw Error("assert")};const rejects=f=>{let rejected=false;try{f()}catch(e){rejected=true}assert(rejected)};
 const tests={
  "four-step DAG with selectable ready node order":()=>{let s=start();let t=1;for(const id of ["A","C","B","D"]){s=dispatch(s,id,t++);s=result(s,id,t++);s=reserve(s,t++);s=ack(s,t++)}assert(s.status==="DONE"&&s.events.length===4)},
  "dependency guard":()=>rejects(()=>dispatch(start(),"D")),
  "one dispatch at a time":()=>rejects(()=>dispatch(dispatch(start(),"A"),"A")),
  "marker cannot be replaced while awaiting ACK":()=>rejects(()=>dispatch(sent(),"B")),
  "wrong ACK sequence":()=>rejects(()=>apply(sent(),"ACK",{...ackArgs(sent()),sequence:2},4)),
  "ACK before publication":()=>rejects(()=>ack(pending())),
  "duplicate ACK no-op":()=>{const s=sent(),a=ackArgs(s),x=ack(s);assert(JSON.stringify(apply(x,"ACK",a,5))===JSON.stringify(x))},
  "retry preserves event identity":()=>{const s=sent(),x=reserve(s,s.active.nextAt);assert(x.active.eventId===s.active.eventId&&x.active.attempt===2)},
  "backoff guard":()=>rejects(()=>reserve(sent(),4)),
  "bounded timeout to HOLD":()=>{let s=sent();s=reserve(s,s.active.nextAt);s=reserve(s,s.active.nextAt);s=reserve(s,s.active.nextAt);assert(s.status==="HOLD"&&s.reason==="DLQ_ACK_TIMEOUT")},
  "checkpoint JSON resume":()=>{const s=JSON.parse(JSON.stringify(sent()));assert(ack(s).nodes[0].status==="DONE")},
  "stale revision guard":()=>rejects(()=>reduce(sent(),{type:"STOP",expectedRevision:0},4)),
  "owner emergency stop":()=>assert(apply(sent(),"STOP",{},4).reason==="OWNER_STOP"),
  "expiry":()=>assert(apply(sent(),"STOPPED_EVENT",{},7200000).reason==="EXPIRED"),
  "command allowlist":()=>rejects(()=>init({...spec,nodes:[{id:"X",command:"SHELL",deps:[]}]},0)),
  "cycle rejection":()=>rejects(()=>init({...spec,nodes:[{id:"X",command:"PING",deps:["X"]}]},0)),
  "semantic HOLD":()=>assert(apply(sent(),"ACK",{...ackArgs(sent()),decision:"HOLD"},4).reason==="SEMANTIC_HOLD"),
  "invalid result rejected":()=>{const s=dispatch(start(),"A");rejects(()=>apply(s,"RESULT",{nodeId:"A",taskId:s.nodes[0].taskId,receipt:{command:"SYSTEM_HEALTH",status:"DONE",processed:2,value:"PONG"}},2))},
  "late prior ACK cannot advance new event":()=>{const s=sent(),old=ackArgs(s);let x=ack(s);x=dispatch(x,"B",5);x=result(x,"B",6);x=reserve(x,7);assert(JSON.stringify(apply(x,"ACK",old,8))===JSON.stringify(x))},
  "unknown ACK cannot advance new event":()=>{const s=sent();rejects(()=>apply(s,"ACK",{...ackArgs(s),taskId:"WRONG"},4))}
 };const report=[];for(const [name,test] of Object.entries(tests)){try{test();report.push({name,status:"PASS"})}catch(e){report.push({name,status:"FAIL",error:String(e)})}}return report;
};
const report=runTests(orchestrationCore());console.log(JSON.stringify(report,null,2));if(report.some(x=>x.status!=='PASS'))process.exitCode=1;
