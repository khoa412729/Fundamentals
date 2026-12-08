import {controller} from '../controller.mjs';
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
import {orchestrator} from '../orchestration/engine.mjs';
import {unified} from '../unified/engine.mjs';
import {adaptive} from './engine.mjs';
function governed(h=controller(),p=persistentGoalEngine(h),m=orchestrator(p),u=unified(m,p),a=adaptive(p)){
 const need=(x,s)=>{if(!x)throw Error(s)},hash=x=>p.sha256(p.canonical(x)),seal=x=>({...x,digest:hash(x)}),same=(x,y)=>p.canonical(x)===p.canonical(y);
 const repo='khoa412729/Fundamentals',owner='khoa412729',binding={taskId:'observe',adapter:'acc',target:'ops',mode:'read'};
 const goal=(id,scope)=>({id,owner,authority:'user-authorized read-only POC',scope,provenance:'v2.0 governed adapter',decisions:[],state:h.create({goalId:id,objective:'Verify bounded read-only evidence',criteria:['verified'],allowedKinds:['read'],budget:{tasks:1,attempts:2,perTask:2},tasks:[{id:'observe',kind:'read',priority:1,depends:[],purpose:'Read scoped evidence',gate:'Verified source and result'}]})});
 function registerOps(s,blob,id){return u.apply(s,{actor:owner,expectedDigest:s.digest,parentBlob:blob,command:{id,op:'register',record:{...goal(id,'ACC Ops A1:B7'),unified:{version:'1.0.0',domain:'operations',bindings:[binding]}},schedule:{id,priority:1,depends:[],resources:[{path:'acc-readonly/ops',mode:'read'}]}}});}
 function registerRead(s,blob,id,task,grant){return p.apply(s,{actor:owner,expectedDigest:s.digest,parentBlob:blob,command:{id,op:'register',record:goal(id,hash({task,grant}))}});}
 function step(s,blob,id,op,args,kind){const x=kind==='ops'?u:p;return x.apply(s,{actor:owner,expectedDigest:s.digest,parentBlob:blob,command:{id,op,args}});}
 function requireRead(s,id,task,grant){const sel=p.select(s,owner,id);need(sel.kind==='GOAL'&&sel.goal.state.tasks.some(t=>t.id==='observe'&&t.status==='RUNNING')&&sel.goal.scope===hash({task,grant})&&grant.authorized===true,'held scoped read required');}
 function routeRead(s,id,task,grant,reg,inputs){requireRead(s,id,task,grant);return a.route(task,grant,reg,inputs);}
 async function runRead(s,id,task,grant,reg,inputs,decision,read){requireRead(s,id,task,grant);const receipt=await a.execute(task,grant,reg,inputs,decision,read);return seal({goal:id,state:s.digest,decision:decision.digest,receipt,status:receipt.status});}
 function opsRoute(s,id,grant){return u.route(s,owner,id,'observe',binding,grant);}
 async function runOps(s,id,grant,read){const route=opsRoute(s,id,grant);const rows=await read(route);const telemetry=u.verifyOps(rows);return seal({goal:id,state:s.digest,route,telemetry,rawDigest:hash(rows),status:telemetry.status==='OK'&&telemetry.deferred===0?'PASS':'BLOCKED'});}
 function educationRoute(s,id,task,grant){requireRead(s,id,task,grant);need(task.domain==='education'&&task.mode==='read'&&task.source.path==='agent-harness/unified/workspaces/education/causal-reasoning.md'&&/^[a-f0-9]{40}$/.test(task.source.ref)&&/^[a-f0-9]{40}$/.test(task.source.blob)&&grant.taskId===task.id&&grant.domain==='education'&&grant.mode==='read'&&grant.pins.some(x=>same(x,[repo,task.source.path,task.source.ref,task.source.blob])),'education scope');return seal({goal:id,state:s.digest,task:hash(task),strategy:'markdown-structural-review'});}
 async function runEducation(s,id,task,grant,decision,read){need(same(educationRoute(s,id,task,grant),decision),'decision changed');const x=await read({repo,...task.source,mode:'read'});need(x.sha===task.source.blob&&typeof x.content==='string','source mismatch');const prompts=[...x.content.matchAll(/^(\d+)\.\s.+$/gm)].map(z=>+z[1]),answers=[...x.content.matchAll(/^A(\d+)\.\s.+$/gm)].map(z=>+z[1]),pass=same(prompts,[1,2,3,4,5,6])&&same(answers,prompts)&&x.content.includes('## Teacher instructions');return seal({goal:id,state:s.digest,decision:decision.digest,contentDigest:p.sha256(x.content),prompts,answers,status:pass?'PASS':'BLOCKED',scope:'structural gate only; semantic review separate'});}
 function feedback(s,id,receipt,trustedDigest){const {digest,...body}=receipt;need(digest===trustedDigest&&hash(body)===digest&&receipt.state===s.digest&&receipt.goal===id&&['PASS','BLOCKED'].includes(receipt.status),'feedback evidence mismatch');return seal({goal:id,state:s.digest,receipt:digest,action:receipt.status==='PASS'?'KEEP':'REVIEW',policyChanged:false,retryAuthorized:false});}
 return {p,m,u,owner,registerOps,registerRead,step,routeRead,runRead,opsRoute,runOps,educationRoute,runEducation,feedback};
}
export {governed};
