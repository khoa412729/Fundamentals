import {orchestrator} from '../orchestration/engine.mjs';
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
const REPO='khoa412729/Fundamentals';
const WORKSPACE='agent-harness/unified/workspaces/';
const ACC_TARGETS={ops:{sheet:'Ops',range:'A1:B7'},system:{sheet:'Commands',range:'A69:G69'}};
function unified(m=orchestrator(),p=persistentGoalEngine()){
 const need=(x,msg)=>{if(!x)throw Error(msg)},same=(a,b)=>p.canonical(a)===p.canonical(b),exactKeys=(x,keys)=>x&&Object.keys(x).sort().join(',')===keys.slice().sort().join(',');
 function binding(b){
  need(exactKeys(b,['taskId','adapter','target','mode']),'invalid task binding');
  if(b.adapter==='github')need(b.mode==='write'&&typeof b.target==='string'&&b.target.startsWith(WORKSPACE)&&b.target.length<=250&&b.target.slice(WORKSPACE.length).split('/').every(s=>/^[A-Za-z0-9_-][A-Za-z0-9_.-]*$/.test(s)&&!s.endsWith('.')),'workspace only');
  else need(b.adapter==='acc'&&b.mode==='read'&&Object.hasOwn(ACC_TARGETS,b.target),'ACC read-only allowlist');
  return b;
 }
 function claim(b){return {path:b.adapter==='github'?b.target:'acc-readonly/'+b.target,mode:b.mode};}
 function validateRecord(rec,schedule){
  const u=rec.unified;need(exactKeys(u,['version','domain','bindings'])&&u.version==='1.0.0'&&typeof u.domain==='string'&&/^[a-z][a-z0-9-]{0,63}$/.test(u.domain),'invalid unified metadata');
  need(Array.isArray(u.bindings)&&u.bindings.length===rec.state.tasks.length&&new Set(u.bindings.map(b=>b.taskId)).size===u.bindings.length,'binding cardinality');
  u.bindings.forEach(b=>{binding(b);need(rec.state.tasks.some(t=>t.id===b.taskId),'unknown task binding');});
  const expected=[...new Map(u.bindings.map(b=>{const x=claim(b);return [p.canonical(x),x]})).values()].map(p.canonical).sort();
  need(same(expected,schedule.resources.map(p.canonical).sort()),'resource bindings mismatch');
 }
 function validate(s){m.validate(s);s.pge.goals.forEach((g,i)=>validateRecord(g,s.meta[i]));return true;}
 function select(s,actor){validate(s);return m.select(s,actor);}
 function apply(s,ctx){
  if(ctx.command?.op==='register'){
   need(ctx.command.record?.unified?.bindings?.every(b=>b.adapter==='github'),'retired adapter');
  }
  return transition(s,ctx);
 }
 function transition(s,ctx){validate(s);const c=ctx.command;if(c.op==='register')validateRecord(c.record,c.schedule);const n=m.apply(s,ctx);validate(n);return n;}
 function verifyLink(a,blob,b){validate(a);validate(b);m.verifyLink(a,blob,b);need(same(transition(a,{actor:b.operation.actor,expectedDigest:a.digest,parentBlob:blob,command:b.operation.command}),b),'unified replay');return true;}
 function route(s,actor,goalId,taskId,request,grant){
  validate(s);need(actor===s.owner&&grant?.repo===REPO&&grant?.goalId===goalId&&grant?.taskId===taskId&&grant?.authorized===true,'fresh user scope required');
  const next=m.select(s,actor);need(next.kind==='RECOVER'&&next.goalId===goalId&&next.taskId===taskId,'no held task');
  const g=s.pge.goals.find(x=>x.id===goalId),b=g.unified.bindings.find(x=>x.taskId===taskId);
  need(same(request,b)&&m.permits(s,actor,goalId,claim(b)),'effect not bound');
  if(b.adapter==='github')return {adapter:'github',repository:REPO,path:b.target,mode:'write'};
  throw Error('retired adapter');
 }
 function verifyAccSystem(row){
  need(Array.isArray(row)&&row.length===7&&row[0]==='V060-SMOKE-SYSTEM-001'&&row[1]==='JOB_SYSTEM_CHECK'&&row[2]==='DONE'&&typeof row[4]==='string'&&Number.isFinite(Date.parse(row[4])),'unexpected ACC row');
  const env=JSON.parse(row[6]),res=JSON.parse(row[3]),st=env.state;need(env.algorithm==='SHA-256'&&typeof env.digest==='string'&&p.sha256(JSON.stringify(st))===env.digest,'ACC digest mismatch');
  need(st.schema===2&&st.version==='0.6.0'&&st.id===row[0]&&st.command===row[1]&&st.cursor===3&&st.inFlight===false&&st.attempt===0&&Array.isArray(st.steps)&&st.steps.length===3,'ACC checkpoint identity');
  need(st.steps.every((x,i)=>x.id===['version','ping','health'][i]&&x.status==='DONE'&&x.attempts>=1)&&st.steps[0].result==='0.6.0'&&st.steps[1].result==='PONG','ACC step gate');
  need(res.outcome==='COMPLETED'&&res.runtimeVersion==='0.6.0'&&res.jobId===row[0]&&res.command===row[1]&&res.finishedAt===row[4]&&same(res.steps,st.steps)&&same(res.events,st.events)&&same(res.counts,{done:3,blocked:0,error:0,skipped:0}),'ACC terminal gate');
  need(st.steps[2].result?.runtimeVersion==='0.6.0'&&st.steps[2].result?.workerTriggers===1&&st.steps[2].result?.maxBatch===20,'ACC health gate');
  return {id:row[0],outcome:res.outcome,processedUtc:row[4],digest:env.digest,steps:st.steps.map(x=>({id:x.id,status:x.status,attempts:x.attempts}))};
 }
 function verifyOps(rows){need(Array.isArray(rows)&&rows.length===7&&rows[0][0]==='Setting'&&rows[0][1]==='Value'&&rows[1][0]==='Worker mode'&&['RUN','PAUSE'].includes(rows[1][1])&&rows[3][0]==='Last worker UTC'&&Number.isFinite(Date.parse(rows[3][1]))&&rows[4][0]==='Last worker status'&&rows[5][0]==='Processed transitions'&&rows[6][0]==='Deferred row errors','unexpected Ops schema');need([rows[5][1],rows[6][1]].every(v=>typeof v==='number'||typeof v==='string'&&/^\d+$/.test(v)),'missing telemetry');const processed=Number(rows[5][1]),deferred=Number(rows[6][1]);need(Number.isInteger(processed)&&processed>=0&&processed<=20&&Number.isInteger(deferred)&&deferred>=0,'invalid telemetry');return {mode:rows[1][1],lastWorkerUtc:rows[3][1],status:rows[4][1],processed,deferred};}
 function recovery({mode,observed,gatePassed}){need(['read','write'].includes(mode)&&['MATCH','ABSENT','AMBIGUOUS'].includes(observed)&&typeof gatePassed==='boolean','invalid recovery evidence');if(observed==='MATCH'&&gatePassed)return 'VERIFIED_DONE';if(mode==='read'||observed==='ABSENT')return 'SAFE_TO_RETRY';return 'AMBIGUOUS';}
 return {validate,select,apply,verifyLink,route,verifyAccSystem,verifyOps,recovery};
}
export {unified};
