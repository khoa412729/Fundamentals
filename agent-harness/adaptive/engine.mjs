import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
import {resourceOptimizer} from '../resource/engine.mjs';
import {experienceEngine} from '../experience/engine.mjs';
function adaptive(p=persistentGoalEngine(),o=resourceOptimizer(p),e=experienceEngine(p)){
 const need=(x,m)=>{if(!x)throw Error(m)},copy=x=>JSON.parse(JSON.stringify(x)),same=(a,b)=>p.canonical(a)===p.canonical(b),seal=x=>({...x,digest:p.sha256(p.canonical(x))});
 const capabilities=[{domain:'engineering',kind:'immutable-read',strategy:'read',prefix:'agent-harness/'},{domain:'education',kind:'context-projection',strategy:'project',prefix:'agent-harness/'},{domain:'operations',kind:'immutable-read',strategy:'read',prefix:'agent-harness/'}];
 function registry(){return seal({version:'2.0.0',capabilities:copy(capabilities)});}
 function route(task,grant,reg,inputs){
  need(task&&typeof task.id==='string'&&/^[a-z0-9-]{1,64}$/.test(task.id)&&grant?.authorized===true&&grant.taskId===task.id&&grant.domain===task.domain&&grant.mode==='read'&&task.mode==='read','scope denied');
  need(reg?.digest==='b26e934175b0a8c815b3633654df71bcb5ada87f200cb00725bb7e4483a3ce8a','unapproved experience registry');
  const cap=capabilities.find(c=>c.domain===task.domain&&c.kind===task.kind);need(cap,'unsupported capability');
  need(Number.isInteger(task.maxCalls)&&task.maxCalls>=1&&task.maxCalls<=8,'budget');
  let conditions=['authorized','exact-pins','fresh-checks'],strategy=cap.strategy;
  if(strategy==='read'){o.plan(task.requests,{maxCalls:8,optimize:true});need(task.requests.every(q=>grant.pins.some(x=>same(x,[q.repo,q.path,q.ref,q.blob]))),'pin outside grant');conditions.push('independent','read-only');}
  else{const s=task.contract?.source;need(s&&Object.keys(s).sort().join(',')==='blob,path,ref','exact source fields required');o.plan([{id:task.id,repo:'khoa412729/Fundamentals',path:s.path,ref:s.ref,blob:s.blob,mode:'read'}],{maxCalls:task.maxCalls});need(grant.pins.some(x=>same(x,['khoa412729/Fundamentals',task.contract.source.path,task.contract.source.ref,task.contract.source.blob])),'pin outside grant');conditions.push('required-fields','omission-manifest');}
  const query={task:task.kind,engineVersion:'1.2.0',authorized:true,conditions};const hit=e.retrieve(reg,inputs,query);
  if(strategy==='read'){const optimize=hit.status==='HIT'&&task.independent===true;const plan=o.plan(task.requests,{optimize,maxCalls:task.maxCalls});return seal({taskId:task.id,domain:task.domain,taskDigest:p.sha256(p.canonical(task)),strategy:optimize?'dedup':'read',query,experience:optimize?hit.record.id:null,plannedCalls:plan.plannedCalls});}
  return seal({taskId:task.id,domain:task.domain,taskDigest:p.sha256(p.canonical(task)),strategy:'project',query,experience:hit.status==='HIT'?hit.record.id:null,plannedCalls:1});
 }
 async function execute(task,grant,reg,inputs,decision,read){
  need(same(route(task,grant,reg,inputs),decision),'decision or authority changed');
  if(decision.strategy==='project'){const s=task.contract.source,x=await read({repo:'khoa412729/Fundamentals',path:s.path,ref:s.ref,blob:s.blob,mode:'read',id:task.id});need(x.sha===s.blob,'pin mismatch');const data=JSON.parse(x.content),result=o.context(data,task.contract);return seal({decision:decision.digest,status:result.status==='READY'&&o.verifyContext(data,result,task.contract.required,s)?'PASS':'BLOCKED',result,actualCalls:1});}
  const result=await o.execute(task.requests,read,{optimize:decision.strategy==='dedup',maxCalls:task.maxCalls});return seal({decision:decision.digest,status:result.complete?'PASS':'BLOCKED',result,actualCalls:result.events.length});
 }
 function feedback(decision,receipt,trustedDigest){const {digest,...body}=receipt;need(digest===trustedDigest&&seal(body).digest===digest&&receipt.decision===decision.digest&&['PASS','BLOCKED'].includes(receipt.status)&&Number.isInteger(receipt.actualCalls)&&receipt.actualCalls>=1&&receipt.actualCalls<=decision.plannedCalls,'receipt integrity');return seal({decision:decision.digest,receipt:digest,status:receipt.status==='PASS'?'KEEP':'REVIEW',policyChanged:false,automaticRetry:false});}
 return {registry,route,execute,feedback};
}
export {adaptive};
