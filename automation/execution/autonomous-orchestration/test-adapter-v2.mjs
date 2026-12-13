import {orchestrationCore} from './core.mjs';
import {makeAdapter} from './adapter-v2.mjs';
function runAdapterTests(core,makeAdapter){
 const spec={id:"ACC-ORCH-TEST",expires:7200000,nodes:[{id:"A",command:"SYSTEM_HEALTH",deps:[]},{id:"B",command:"PING",deps:["A"]},{id:"C",command:"PING",deps:["A"]},{id:"D",command:"SYSTEM_HEALTH",deps:["B","C"]}]};
 const assert=x=>{if(!x)throw Error("assertion")};
 function setup(){let raw=null;const q=[],a=[],pub=[];let enabled=true;const io={load:()=>raw,save:v=>{raw=v},rows:()=>q,acks:()=>a,enabled:()=>enabled,append:(id,c)=>q.push([id,c,"PENDING"]),publish:(m,prior)=>pub.push([m,prior]),settle:()=>{}};const engine=makeAdapter(core,io);engine.init(spec,0,"prior","A");const state=()=>JSON.parse(raw);const tick=t=>makeAdapter(core,io).tick(t);const finish=t=>{const row=q.at(-1);row[2]="DONE";row[3]=row[1]==="PING"?"PONG":JSON.stringify({runtimeVersion:"1.1.6",workerTriggers:1,maxBatch:20,checkedAtUtc:new Date(t).toISOString()});row[4]=new Date(t).toISOString()};const ack=(next,decision="ACCEPT")=>{const e=state().state.active;const v=[spec.id,e.eventId,e.sequence,e.taskId,decision,next,"","ORCH-V2"];a.push(v);return v};return {io,q,a,pub,state,tick,finish,ack,disable:()=>enabled=false,raw:()=>raw,setRaw:v=>raw=v}}
 const first=()=>{const s=setup();assert(s.tick(1)==="DISPATCHED");s.finish(2);assert(s.tick(3)==="PUBLISHED");return s};
 const tests={
 "four nodes across reconstructed instances":()=>{const s=first();s.ack("C");assert(s.tick(4)==="DISPATCHED");s.finish(5);s.tick(6);s.ack("B");s.tick(7);s.finish(8);s.tick(9);s.ack("D");s.tick(10);s.finish(11);s.tick(12);s.ack("");assert(s.tick(13)==="DONE"&&s.q.length===4&&s.pub.length===4)},
 "no repeat dispatch while pending":()=>{const s=setup();s.tick(1);assert(s.tick(2)==="WAIT_RESULT"&&s.q.length===1)},
 "append response lost but row exists":()=>{const s=setup();const append=s.io.append;s.io.append=(...x)=>{append(...x);throw Error("network")};assert(s.tick(1)==="DISPATCHED"&&s.q.length===1)},
 "append missing after uncertain response stops":()=>{const s=setup();s.io.append=()=>{throw Error("network")};assert(s.tick(1)==="HOLD"&&s.tick(2)==="HOLD"&&s.q.length===0)},
 "crash before append does not retry":()=>{const s=setup();const real=s.io.save;s.io.save=v=>{real(v);if(JSON.parse(v).dispatch?.phase==="INTENT")throw Error("PERSIST_READBACK")};try{s.tick(1)}catch(_){}s.io.save=real;assert(s.tick(2)==="HOLD"&&s.q.length===0)},
 "duplicate command row stops":()=>{const s=setup();s.tick(1);s.q.push([...s.q[0]]);assert(s.tick(2)==="HOLD")},
 "identical duplicate ACK safe":()=>{const s=first();const a=s.ack("B");s.a.push([...a]);assert(s.tick(4)==="DISPATCHED"&&s.q.length===2)},
 "conflicting duplicate ACK stops":()=>{const s=first();const a=s.ack("B");s.a.push(a.map((v,i)=>i===5?"C":v));assert(s.tick(4)==="HOLD"&&s.q.length===1)},
 "ACK invalid dependency stops":()=>{const s=first();s.ack("D");assert(s.tick(4)==="HOLD"&&s.q.length===1)},
 "model timestamp is quarantined; corrected decision recovers":()=>{const s=first();s.ack("B")[6]="2026-12-13T04:01:02Z";assert(s.tick(4)==="WAIT_ACK"&&s.state().invalidAckCount===1&&s.q.length===1);s.ack("B");assert(s.tick(5)==="DISPATCHED"&&s.q.length===2)},
 "legacy V1 ACK rejected without blocking bounded retry":()=>{const s=first();const a=s.ack("B");a[7]="ORCH-V1";a[6]="2026-12-13T04:01:02Z";assert(s.tick(4)==="WAIT_ACK");assert(s.tick(600003)==="PUBLISHED"&&s.pub[0][0]===s.pub[1][0]);s.ack("B");assert(s.tick(600004)==="DISPATCHED")},
 "authoritative receipt mutation stops":()=>{const s=first();s.ack("B");s.q[0][4]=new Date(3).toISOString();assert(s.tick(4)==="HOLD"&&s.state().reason==="RECEIPT_CHANGED"&&s.q.length===1)},
 "authoritative result mutation stops":()=>{const s=first();s.ack("B");s.q[0][3]="{}";assert(s.tick(4)==="HOLD"&&s.q.length===1)},
 "timestamp sourced from actual receipt":()=>{const s=first();s.ack("C");assert(s.tick(4)==="DISPATCHED"&&s.state().receipts[0].processedUtc===new Date(2).toISOString()&&s.state().state.events[0].processed===2)},
 "future ACK cannot advance; correct current ACK recovers":()=>{const s=first();s.ack("B")[2]=2;assert(s.tick(4)==="WAIT_ACK"&&s.q.length===1);s.ack("B");assert(s.tick(5)==="DISPATCHED")},
 "late exact ACK no-op":()=>{const s=first();const a=s.ack("B");s.tick(4);s.finish(5);s.tick(6);s.a.push([...a]);assert(s.tick(7)==="WAIT_ACK"&&s.q.length===2)},
 "no marker overwrite before ACK":()=>{const s=first();assert(s.tick(4)==="WAIT_ACK"&&s.pub.length===1&&s.q.length===1)},
 "publication uncertainty retries same marker":()=>{const s=setup();s.tick(1);s.finish(2);const pub=s.io.publish;s.io.publish=(...x)=>{pub(...x);throw Error("network")};assert(s.tick(3)==="PUBLISH_UNCERTAIN");s.io.publish=pub;assert(s.tick(600003)==="PUBLISHED"&&s.pub[0][0]===s.pub[1][0])},
 "three attempts then DLQ":()=>{const s=first();s.tick(600003);s.tick(1800003);assert(s.tick(3600003)==="HOLD"&&s.pub.length===3)},
 "ACK settles PR before next append":()=>{const s=first();s.ack("B");let called=0;s.io.settle=()=>{called++;assert(s.q.length===1)};assert(s.tick(4)==="DISPATCHED"&&called===1&&s.q.length===2)},
 "PR settle failure cannot dispatch next task":()=>{const s=first();s.ack("B");s.io.settle=()=>{throw Error("network")};assert(s.tick(4)==="WAIT_PR_SETTLE"&&s.tick(5)==="WAIT_PR_SETTLE"&&s.tick(6)==="WAIT_PR_SETTLE"&&s.tick(7)==="HOLD"&&s.q.length===1)},
 "owner stop":()=>{const s=first();s.disable();assert(s.tick(4)==="HOLD"&&s.q.length===1)},
 "deadline":()=>{const s=first();assert(s.tick(7200000)==="HOLD")},
 "semantic hold":()=>{const s=first();s.ack("","HOLD");assert(s.tick(4)==="HOLD"&&s.q.length===1)},
 "wrong PR identity fail closed":()=>{const s=setup();s.tick(1);s.finish(2);s.io.publish=()=>{throw Error("PR_IDENTITY")};assert(s.tick(3)==="HOLD")},
 "failed task stops":()=>{const s=setup();s.tick(1);s.q[0][2]="ERROR";assert(s.tick(2)==="HOLD")},
 "invalid ACK cannot evade bounded timeout":()=>{const s=first();s.ack("B")[6]="wrong";s.tick(600003);s.tick(1800003);assert(s.tick(3600003)==="HOLD"&&s.state().reason==="DLQ_ACK_TIMEOUT"&&s.q.length===1)},
 "storage limit prevents side effect":()=>{const s=setup();const w=s.state();w.extra="x".repeat(8500);s.setRaw(JSON.stringify(w));let threw=false;try{s.tick(1)}catch(_){threw=true}assert(threw&&s.q.length===0)}
 };
 return Object.entries(tests).map(([name,fn])=>{try{fn();return {name,status:"PASS"}}catch(e){return {name,status:"FAIL",error:String(e)}}})
}
const report=runAdapterTests(orchestrationCore(),makeAdapter); console.log(JSON.stringify(report,null,2)); if(report.some(x=>x.status!=='PASS'))process.exitCode=1;
