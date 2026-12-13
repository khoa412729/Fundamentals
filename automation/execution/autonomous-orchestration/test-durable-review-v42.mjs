import {durableReview} from './durable-review-v42.mjs';
function runTests(make){
 const check=x=>{if(!x)throw Error("assert")};
 function setup(){
  let raw=null,on=true;const rows=[],acks=[],pub=[];
  const io={load:()=>raw,save:x=>raw=x,enabled:()=>on,rows:()=>rows,acks:()=>acks,append:(id,c)=>rows.push([id,c,"PENDING"]),publish:(m,p)=>pub.push([m,p]),settle:()=>{}};
  const engine=()=>make(io);engine().init(0,7200000,"prior");
  const tick=t=>engine().tick(t),state=()=>JSON.parse(raw);
  const done=t=>{rows[0][2]="DONE";rows[0][3]=JSON.stringify({runtimeVersion:"1.1.6",workerTriggers:1,maxBatch:20,checkedAtUtc:new Date(t).toISOString(),queue:{pending:1}});rows[0][4]=new Date(t).toISOString()};
  const ack=(value,i=state().index)=>{const e=engine(),a=[e.wf,e.event(i),String(i+1),e.task(i),"ACCEPT",value,"","ORCH-V42"];acks.push(a);return a};
  return {io,rows,acks,pub,tick,state,done,ack,stop:()=>on=false};
 }
 const first=()=>{const s=setup();check(s.tick(1)==="DISPATCHED");s.done(2);check(s.tick(3)==="PUBLISHED");return s};
 const z="V42-ZENNY|MEM_KIB=3235284|DISK_KIB=76647308",p="V42-POCO|MEM_KIB=4166316|DISK_KIB=334589760",zlow="V42-ZENNY|MEM_KIB=100|DISK_KIB=100",plow="V42-POCO|MEM_KIB=100|DISK_KIB=100";
 const advance=(s,v,t)=>{s.ack(v);check(s.tick(t)==="ACK_ACCEPTED");check(s.tick(t+1)==="PUBLISHED")};
 const finish=(s,zv,pv)=>{advance(s,"ACC_OK",4);advance(s,zv,6);s.ack(pv);check(s.tick(8)==="DONE")};
 const tests={
 "three separate event handoffs, one ACC task":()=>{const s=first();finish(s,z,p);check(s.state().accepted.length===3&&s.rows.length===1&&s.pub.length===3&&s.state().recommendation==="ZENNY")},
 "fallback recommendation only, no device action":()=>{const s=first();finish(s,zlow,p);check(s.state().recommendation==="POCO")},
 "neither ready produces NONE":()=>{const s=first();finish(s,zlow,plow);check(s.state().recommendation==="NONE")},
 "persisted checkpoint reconstructs every tick":()=>{const s=first();advance(s,"ACC_OK",4);check(s.state().index===1&&s.state().active.attempts===1)},
 "duplicate identical ACK safe":()=>{const s=first();const a=s.ack("ACC_OK");s.acks.push([...a]);check(s.tick(4)==="ACK_ACCEPTED"&&s.state().accepted.length===1)},
 "conflicting valid host receipts stop":()=>{const s=first();advance(s,"ACC_OK",4);s.ack(z);s.ack(zlow);check(s.tick(6)==="HOLD"&&s.state().reason==="ACK_CONFLICT")},
 "wrong host marker quarantined":()=>{const s=first();advance(s,"ACC_OK",4);s.ack(p);check(s.tick(6)==="WAIT_ACK"&&s.state().invalidAckCount===1);s.ack(z);check(s.tick(7)==="ACK_ACCEPTED")},
 "timestamp hallucination quarantined":()=>{const s=first();s.ack("ACC_OK")[6]="now";check(s.tick(4)==="WAIT_ACK"&&s.state().invalidAckCount===1);s.ack("ACC_OK");check(s.tick(5)==="ACK_ACCEPTED")},
 "future event denied":()=>{const s=first();s.ack(z,1);check(s.tick(4)==="HOLD"&&s.rows.length===1)},
 "stale exact ACK accepted as history only":()=>{const s=first();const a=s.ack("ACC_OK");s.tick(4);s.tick(5);s.acks.push([...a]);check(s.tick(6)==="WAIT_ACK")},
 "invalid historical envelope remains quarantined":()=>{const s=first();s.ack("ACC_OK")[5]="OTHER";check(s.tick(4)==="WAIT_ACK");s.ack("ACC_OK");check(s.tick(5)==="ACK_ACCEPTED"&&s.tick(6)==="PUBLISHED");s.ack(z);check(s.tick(7)==="ACK_ACCEPTED"&&s.tick(8)==="PUBLISHED");s.ack(p);check(s.tick(9)==="DONE"&&s.state().invalidAckCount===1)},
 "late altered valid host history stops":()=>{const s=first();advance(s,"ACC_OK",4);const a=s.ack(z);s.tick(6);s.tick(7);s.acks.push(a.map((v,i)=>i===5?zlow:v));check(s.tick(8)==="HOLD")},
 "ACC receipt mutation after first ACK prevents finish":()=>{const s=first();advance(s,"ACC_OK",4);advance(s,z,6);s.rows[0][4]=new Date(3).toISOString();s.ack(p);check(s.tick(8)==="HOLD"&&s.state().reason==="ACC_RECEIPT")},
 "ACC receipt mutation denied":()=>{const s=first();s.rows[0][4]=new Date(3).toISOString();s.ack("ACC_OK");check(s.tick(4)==="HOLD")},
 "wrong ACC result denies event":()=>{const s=setup();s.tick(1);s.done(2);s.rows[0][3]="{}";check(s.tick(3)==="HOLD"&&s.pub.length===0)},
 "no repeat dispatch while pending":()=>{const s=setup();s.tick(1);check(s.tick(2)==="WAIT_ACC"&&s.rows.length===1)},
 "lost append response reconciles existing row":()=>{const s=setup(),a=s.io.append;s.io.append=(...x)=>{a(...x);throw Error("network")};check(s.tick(1)==="DISPATCHED"&&s.rows.length===1)},
 "ambiguous absent append fails closed":()=>{const s=setup();s.io.append=()=>{throw Error("network")};check(s.tick(1)==="HOLD"&&s.rows.length===0)},
 "duplicate ACC row denies event":()=>{const s=setup();s.tick(1);s.rows.push([...s.rows[0]]);check(s.tick(2)==="HOLD")},
 "retry identical event, then recover":()=>{const s=first();s.tick(600003);check(s.pub[0][0]===s.pub[1][0]);s.ack("ACC_OK");check(s.tick(600004)==="ACK_ACCEPTED")},
 "three publish attempts only":()=>{const s=first();s.tick(600003);s.tick(1800003);check(s.tick(3600003)==="HOLD"&&s.pub.length===3)},
 "settle failure prevents next event":()=>{const s=first();s.ack("ACC_OK");s.io.settle=()=>{throw Error("network")};check(s.tick(4)==="WAIT_SETTLE"&&s.tick(5)==="WAIT_SETTLE"&&s.tick(6)==="WAIT_SETTLE"&&s.tick(7)==="HOLD"&&s.pub.length===1)},
 "expired workflow stops":()=>{const s=first();s.ack("ACC_OK");check(s.tick(7200000)==="HOLD"&&s.state().index===0)},
 "owner stop":()=>{const s=first();s.stop();check(s.tick(4)==="HOLD")},
 "wrong PR identity stops":()=>{const s=first();s.ack("ACC_OK");s.io.settle=()=>{throw Error("PR_IDENTITY")};check(s.tick(4)==="HOLD")},
 "old workflow ACK ignored":()=>{const s=first();s.ack("ACC_OK")[0]="OLD";check(s.tick(4)==="WAIT_ACK")},
 "malformed metrics cannot complete":()=>{const s=first();advance(s,"ACC_OK",4);s.ack("V42-ZENNY|MEM_KIB=0|DISK_KIB=0");check(s.tick(6)==="WAIT_ACK"&&s.state().index===1)}
 };
 return Object.entries(tests).map(([name,f])=>{try{f();return {name,status:"PASS"}}catch(e){return {name,status:"FAIL",error:String(e)}}})
}
const results=runTests(durableReview);console.log(JSON.stringify(results,null,2));if(results.some(t=>t.status!=='PASS'))process.exitCode=1;
