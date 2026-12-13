import {orchestrationCore} from './core.mjs';
import {adaptiveCore} from './adaptive-core-v3.mjs';
import {makeAdapter} from './adapter-v3.mjs';
function testAdaptive(core,makeAdapter){
 const manifest={id:"ACC-ORCH-TEST-V3",objective:"VERIFY_ACC",expires:7200000,policy:{minPings:1,maxPings:2,taskBudget:4,pendingThreshold:5}};
 const need=x=>{if(!x)throw Error("assert")};const rejects=f=>{let threw=false;try{f()}catch(_){threw=true}need(threw)};
 function setup(spec=manifest){
  let raw=null,enabled=true;const rows=[],acks=[],pub=[];const io={load:()=>raw,save:x=>raw=x,enabled:()=>enabled,rows:()=>rows,acks:()=>acks,append:(id,command)=>rows.push([id,command,"PENDING"]),publish:(m,p)=>pub.push([m,p]),settle:()=>{}};
  makeAdapter(core,io).init(spec,0,"prior","N1");
  const state=()=>JSON.parse(raw),tick=t=>makeAdapter(core,io).tick(t);
  const finish=(t,pending=1)=>{const row=rows.at(-1);row[2]="DONE";row[3]=row[1]==="PING"?"PONG":JSON.stringify({runtimeVersion:"1.1.6",workerTriggers:1,maxBatch:20,checkedAtUtc:new Date(t).toISOString(),queue:{pending}});row[4]=new Date(t).toISOString()};
  const ack=(next,decision="ACCEPT")=>{const e=state().state.active;const a=[spec.id,e.eventId,String(e.sequence),e.taskId,decision,next,"","ORCH-V3"];acks.push(a);return a};
  return {state,tick,finish,ack,rows,acks,pub,io,stop:()=>enabled=false}
 }
 const first=(pending=1)=>{const s=setup();need(s.tick(1)==="DISPATCHED");s.finish(2,pending);need(s.tick(3)==="PUBLISHED");return s};
 const advance=(s,next,t)=>{s.ack(next);need(s.tick(t)==="DISPATCHED");s.finish(t+1);need(s.tick(t+2)==="PUBLISHED")};
 const end=(s,t)=>{s.ack("FINISH");need(s.tick(t)==="DONE")};
 const tests={
 "low queue: model proposes shorter three-task plan":()=>{const s=first(1);advance(s,"PING",4);advance(s,"SYSTEM_HEALTH",7);end(s,10);need(s.rows.length===3&&s.state().state.nodes.length===3)},
 "high queue: extra PING enforced dynamically":()=>{const s=first(6);advance(s,"PING",4);advance(s,"PING",7);advance(s,"SYSTEM_HEALTH",10);end(s,13);need(s.rows.length===4&&s.state().state.requiredPings===2)},
 "low queue: model can elect extra PING within budget":()=>{const s=first(0);advance(s,"PING",4);advance(s,"PING",7);advance(s,"SYSTEM_HEALTH",10);end(s,13);need(s.rows.length===4)},
 "high queue cannot skip extra probe":()=>{const s=first(10);advance(s,"PING",4);s.ack("SYSTEM_HEALTH");need(s.tick(7)==="HOLD"&&s.rows.length===2&&s.state().reason==="POLICY_DECISION")},
 "cannot finish after initial health":()=>{const s=first();s.ack("FINISH");need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "cannot finish before final health":()=>{const s=first();advance(s,"PING",4);s.ack("FINISH");need(s.tick(7)==="HOLD"&&s.rows.length===2)},
 "cannot exceed task budget":()=>{const s=first();advance(s,"PING",4);advance(s,"PING",7);s.ack("PING");need(s.tick(10)==="HOLD"&&s.rows.length===3)},
 "arbitrary execution command denied":()=>{const s=first();s.ack("SHELL");need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "invalid objective denied":()=>rejects(()=>setup({...manifest,objective:"SEND_MESSAGE"})),
 "manifest unknown fields denied":()=>rejects(()=>setup({...manifest,nodes:[]})),
 "manifest excessive task budget denied":()=>rejects(()=>setup({...manifest,policy:{...manifest.policy,taskBudget:9}})),
 "manifest overlong deadline denied":()=>rejects(()=>setup({...manifest,expires:7200001})),
 "invalid queue metric stops":()=>{const s=first(-1);s.ack("PING");need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "malformed timestamp quarantined and corrected ACK proceeds":()=>{const s=first();s.ack("PING")[6]="invented timestamp";need(s.tick(4)==="WAIT_ACK");s.ack("PING");need(s.tick(5)==="DISPATCHED"&&s.rows.length===2)},
 "duplicate identical ACK no duplicate command":()=>{const s=first();const a=s.ack("PING");s.acks.push([...a]);need(s.tick(4)==="DISPATCHED"&&s.rows.length===2)},
 "conflicting ACK stops":()=>{const s=first();s.ack("PING");s.ack("FINISH");need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "future event rejected before dispatch":()=>{const s=first();s.ack("PING")[2]="2";need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "old workflow ACK ignored":()=>{const s=first();s.ack("PING")[0]="OLD";need(s.tick(4)==="WAIT_ACK");s.ack("PING");need(s.tick(5)==="DISPATCHED")},
 "authoritative result mutation rejected":()=>{const s=first();s.ack("PING");s.rows[0][3]="{}";need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "authoritative receipt timestamp mutation rejected":()=>{const s=first();s.ack("PING");s.rows[0][4]=new Date(3).toISOString();need(s.tick(4)==="HOLD")},
 "no ACK retries beyond budget":()=>{const s=first();s.tick(600003);s.tick(1800003);need(s.tick(3600003)==="HOLD"&&s.pub.length===3)},
 "no duplicate dispatch on lost append response":()=>{const s=setup(),append=s.io.append;s.io.append=(...a)=>{append(...a);throw Error("lost")};need(s.tick(1)==="DISPATCHED"&&s.rows.length===1)},
 "ambiguous append missing row stops":()=>{const s=setup();s.io.append=()=>{throw Error("lost")};need(s.tick(1)==="HOLD"&&s.rows.length===0)},
 "owner stop":()=>{const s=first();s.stop();need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "expired workflow cannot progress":()=>{const s=first();s.ack("PING");need(s.tick(7200000)==="HOLD"&&s.rows.length===1)},
 "semantic hold stops":()=>{const s=first();s.ack("","HOLD");need(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "retry uses same marker":()=>{const s=first();s.tick(600003);need(s.pub[0][0]===s.pub[1][0])},
 "changed PR identity prevents progress":()=>{const s=first();s.ack("PING");s.io.settle=()=>{throw Error("PR_IDENTITY")};need(s.tick(4)==="HOLD"&&s.rows.length===1)}
 };
 return Object.entries(tests).map(([name,fn])=>{try{fn();return {name,status:"PASS"}}catch(e){return {name,status:"FAIL",error:String(e)}}});
}
const report=testAdaptive(adaptiveCore(orchestrationCore()),makeAdapter);console.log(JSON.stringify(report,null,2));if(report.some(x=>x.status!=='PASS'))process.exitCode=1;
