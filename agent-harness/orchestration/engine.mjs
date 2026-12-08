// v0.9 cooperative serial orchestrator; pure decisions only.
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
function orchestrator(p=persistentGoalEngine()){
 const need=(x,m)=>{if(!x)throw Error(m)},copy=x=>JSON.parse(JSON.stringify(x)),id=x=>typeof x==='string'&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(x),hex=(x,n)=>typeof x==='string'&&x.length===n&&/^[0-9a-f]+$/.test(x);
 const pathOK=x=>typeof x==='string'&&x.length<=250&&x.split('/').every(s=>/^[A-Za-z0-9_-][A-Za-z0-9_.-]*$/.test(s)&&!s.endsWith('.'));
 const within=(a,b)=>a.toLowerCase()===b.toLowerCase()||a.toLowerCase().startsWith(b.toLowerCase()+'/');
 const conflict=(a,b)=>(a.mode==='write'||b.mode==='write')&&(within(a.path,b.path)||within(b.path,a.path));
 function seal(b){return {...copy(b),digest:p.sha256(p.canonical(b))};}
 function validate(s){
  need(s&&s.schema===1&&s.version==='0.9.0'&&id(s.owner)&&Number.isInteger(s.revision)&&s.revision>=0&&s.revision<=10000,'invalid envelope');
  need(Number.isInteger(s.budget)&&s.budget>=1&&s.budget<=96,'invalid budget');p.validate(s.pge);need(s.pge.owner===s.owner&&s.pge.revision===s.revision,'nested identity');
  need(s.revision===0?s.parentBlob===null&&s.parentDigest===null&&s.operation===null:hex(s.parentBlob,40)&&hex(s.parentDigest,64)&&s.operation?.actor===s.owner,'invalid ancestry');
  need(Array.isArray(s.meta)&&s.meta.length===s.pge.goals.length,'metadata mismatch');
  const seen=new Set();s.meta.forEach((m,i)=>{need(m.id===s.pge.goals[i].id&&!seen.has(m.id)&&Number.isInteger(m.priority)&&m.priority>=0&&m.priority<=100,'invalid metadata');need(Array.isArray(m.depends)&&new Set(m.depends).size===m.depends.length&&m.depends.every(d=>seen.has(d)),'unknown or cyclic dependency');need(Array.isArray(m.resources)&&m.resources.length>=1&&m.resources.length<=16&&m.resources.every(x=>pathOK(x.path)&&['read','write'].includes(x.mode)),'invalid resource');seen.add(m.id);});
  need(s.pge.goals.reduce((a,g)=>a+g.state.attempts,0)<=s.budget,'global budget exceeded');
  need(s.pge.goals.filter(g=>g.state.tasks.some(t=>t.status==='RUNNING')).length<=1,'multiple running goals');
  const {digest,...b}=s;need(hex(digest,64)&&seal(b).digest===digest,'digest mismatch');return true;
 }
 function init(owner,budget=32){const s=seal({schema:1,version:'0.9.0',owner,budget,revision:0,parentBlob:null,parentDigest:null,operation:null,pge:p.init(owner),meta:[]});validate(s);return s;}
 function permits(s,actor,goalId,claim){validate(s);need(actor===s.owner,'owner mismatch');need(claim&&pathOK(claim.path)&&['read','write'].includes(claim.mode),'invalid claim');const m=s.meta.find(x=>x.id===goalId);const g=s.pge.goals.find(x=>x.id===goalId);return !!m&&g.state.status==='ACTIVE'&&g.state.tasks.some(t=>t.status==='RUNNING')&&m.resources.some(x=>(claim.path===x.path||claim.path.startsWith(x.path+'/'))&&(x.mode==='write'||claim.mode==='read'));}
 function select(s,actor){
  validate(s);need(actor===s.owner,'owner mismatch');const gs=s.pge.goals,active=gs.filter(g=>g.state.status==='ACTIVE');const lookup=id=>gs.find(g=>g.id===id);const meta=id=>s.meta.find(m=>m.id===id);
  const held=gs.find(g=>g.state.tasks.some(t=>t.status==='RUNNING'));
  const waits=active.map(g=>({id:g.id,depends:meta(g.id).depends.filter(d=>lookup(d).state.status!=='COMPLETED')})).filter(x=>x.depends.length);
  if(held){const contention=active.filter(g=>g.id!==held.id&&meta(g.id).resources.some(a=>meta(held.id).resources.some(b=>conflict(a,b)))).map(g=>g.id).sort();return {kind:held.state.status==='ACTIVE'?'RECOVER':'HOLD',goalId:held.id,taskId:held.state.tasks.find(t=>t.status==='RUNNING').id,contention,waits};}
  if(!active.length)return {kind:'NONE'};
  const candidates=active.filter(g=>!waits.some(w=>w.id===g.id)).map(g=>({g,next:p.select(s.pge,actor,g.id).next})).sort((a,b)=>meta(b.g.id).priority-meta(a.g.id).priority||a.g.id.localeCompare(b.g.id));
  const used=gs.reduce((a,g)=>a+g.state.attempts,0);
  const ready=candidates.filter(x=>x.next.kind!=='EXECUTE'||used<s.budget);
  if(ready.length){const x=ready[0];return {kind:x.next.kind,goalId:x.g.id,taskId:x.next.id??null,next:x.next,waits};}
  if(candidates.length&&used>=s.budget)return {kind:'BUDGET_EXHAUSTED',waits};
  return {kind:'WAITING',waits:waits.map(w=>({...w,failed:w.depends.filter(d=>lookup(d).state.status!=='ACTIVE')}))};
 }
 function apply(s,{actor,expectedDigest,parentBlob,command}){
  validate(s);need(actor===s.owner&&expectedDigest===s.digest&&hex(parentBlob,40),'stale or unauthorized');need(command&&id(command.id),'invalid command');
  const meta=copy(s.meta),{schedule,...cmd}=command;
  if(cmd.op==='register'){
   need(!s.pge.goals.some(g=>g.id===cmd.id)&&cmd.record?.state?.attempts===0&&cmd.migrationRef===undefined,'new goals only');
   need(schedule&&schedule.id===cmd.id,'schedule required');meta.push(copy(schedule));
  }else{
   need(schedule===undefined,'immutable scheduling');const n=select(s,actor);need(n.goalId===cmd.id,'goal not selected');
   if(cmd.op==='start')need(n.kind==='EXECUTE'&&n.taskId===cmd.args.id,'task not selected');
   else if(cmd.op==='finish'||cmd.op==='recover')need(n.kind==='RECOVER'&&n.taskId===cmd.args.id,'no matching held intent');
   else if(cmd.op==='complete')need(n.kind==='FINAL_QA','final QA not selected');
   else if(cmd.op==='stop')need(n.kind==='STOP'&&cmd.args.status===n.next.status,'stop not selected');
   else need(false,'unsupported operation');
  }
  const inner=p.apply(s.pge,{actor,expectedDigest:s.pge.digest,parentBlob,command:cmd});
  const n=seal({schema:1,version:'0.9.0',owner:s.owner,budget:s.budget,revision:s.revision+1,parentBlob,parentDigest:s.digest,operation:{actor,command:copy(command)},pge:inner,meta});validate(n);return n;
 }
 function verifyLink(prev,blob,next){validate(prev);validate(next);need(next.parentBlob===blob&&next.parentDigest===prev.digest&&next.revision===prev.revision+1,'broken link');const n=apply(prev,{actor:next.operation.actor,expectedDigest:prev.digest,parentBlob:blob,command:next.operation.command});need(p.canonical(n)===p.canonical(next),'replay mismatch');return true;}
 return {init,validate,select,apply,verifyLink,permits,conflict};
}
export {orchestrator};
