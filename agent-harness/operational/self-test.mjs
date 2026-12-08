import {operational} from './engine.mjs';
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
async function runOperationalTests(o,genesis){
 const p=persistentGoalEngine(),out=[],b='a'.repeat(40),r='khoa412729/Fundamentals',hash=x=>p.sha256(p.canonical(x)),seal=x=>({...x,digest:hash(x)}),test=async(name,fn)=>{try{out.push({name,passed:!!await fn()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=async fn=>{try{await fn();return false}catch{return true}};
 const spec={id:'fixture-acc',priority:20,request:{intent:'observe-acc',goalId:'fixture-acc',mode:'read'},grant:{repo:r,goalId:'fixture-acc',taskId:'observe',authorized:true,accRead:true}},edu={id:'fixture-edu',priority:10,request:{id:'fixture-edu',intent:'review-lesson',domain:'education',mode:'read',source:{path:'agent-harness/unified/workspaces/education/causal-reasoning.md',ref:b,blob:b}},grant:{authorized:true,taskId:'fixture-edu',domain:'education',mode:'read',pins:[[r,'agent-harness/unified/workspaces/education/causal-reasoning.md',b,b]]}};
 const go=(s,c)=>o.apply(s,b,c),s1=go(genesis,{op:'register',...spec}),s2=go(s1,{op:'register',...edu}),held=go(s2,{op:'start',id:spec.id});
 await test('genesis has nine imported terminal references',()=>o.validate(genesis)&&genesis.history.length===9);
 await test('deterministic priority dispatch',()=>o.select(s2).id===spec.id);
 await test('held intent takes precedence',()=>o.select(held).id===spec.id);
 await test('exact transition replay',()=>o.verifyLink(s2,b,held));
 await test('wrong predecessor blob rejected',()=>reject(()=>o.verifyLink(s2,'b'.repeat(40),held)));
 await test('wrong selected job denied',()=>reject(()=>go(held,{op:'start',id:edu.id})));
 await test('duplicate registration denied',()=>reject(()=>go(s2,{op:'register',...spec})));
 await test('historical id reuse denied',()=>reject(()=>go(genesis,{op:'register',...spec,id:genesis.history[0].id})));
 await test('write rejected',()=>reject(()=>o.classify({intent:'observe-acc',mode:'write'})));
 await test('unknown workflow rejected',()=>reject(()=>o.classify({intent:'arbitrary',mode:'read'})));
 await test('no fresh grant prevents effects',async()=>{let n=0;const denied=await reject(()=>o.execute(held,spec.id,{...spec.grant,authorized:false},null,null,{acc:()=>{n++}}));return denied&&n===0});
 await test('unstarted execution rejected',()=>reject(()=>o.execute(s2,spec.id,spec.grant,null,null,{acc:()=>[]})));
 const rows=[['Setting','Value'],['Worker mode','RUN'],['Instruction','fixture'],['Last worker UTC','2026-12-08T16:53:07Z'],['Last worker status','OK'],['Processed transitions',0],['Deferred row errors',0]],ok=await o.execute(held,spec.id,spec.grant,null,null,{acc:async()=>rows});
 await test('successful receipt',()=>ok.status==='PASS');
 const forged=seal({goal:spec.id,state:held.jobs.find(j=>j.id===spec.id).state.digest,status:'PASS'});
 await test('self-sealed shapeless receipt denied',()=>reject(()=>go(held,{op:'finish',id:spec.id,receipt:forged,evidenceBlob:b,trustedDigest:forged.digest})));
 const finished=go(held,{op:'finish',id:spec.id,receipt:ok,evidenceBlob:b,trustedDigest:ok.digest});
 await test('finish persists advisory feedback',()=>finished.jobs.find(j=>j.id===spec.id).feedback.action==='KEEP');
 await test('wrong final evidence rejected',()=>reject(()=>go(finished,{op:'complete',id:spec.id,evidenceBlob:'b'.repeat(40)})));
 const done=go(finished,{op:'complete',id:spec.id,evidenceBlob:b});
 await test('complete selects next workflow',()=>o.select(done).id===edu.id);
 const badRows=JSON.parse(JSON.stringify(rows));badRows[1][1]='PAUSE';let fail=held;
 for(let attempt=0;attempt<2;attempt++){if(attempt)fail=go(fail,{op:'start',id:spec.id});const x=await o.execute(fail,spec.id,spec.grant,null,null,{acc:async()=>badRows});fail=go(fail,{op:'finish',id:spec.id,receipt:x,evidenceBlob:b,trustedDigest:x.digest});}
 await test('exhausted failure can reach terminal blocked',()=>{const stop=go(fail,{op:'stop',id:spec.id});return stop.jobs.find(j=>j.id===spec.id).status==='BLOCKED'&&o.select(stop).id===edu.id});
 await test('tampered ledger rejected',()=>reject(()=>o.validate({...done,revision:999})));
 await test('forged kind rejected despite reseal',()=>{const {digest,...body}=done;const n=JSON.parse(JSON.stringify(body));n.jobs.find(j=>j.id===edu.id).kind='unknown';return reject(()=>o.validate(seal(n)))});
 await test('bounded planner counts support',()=>o.batch(['a','b','c','d','e','f'],3).every(x=>x.plannedCalls<=8));
 await test('metrics distinguish provider token unknown',()=>o.metrics(done,{additionalUserTurns:0,connectorCalls:1}).providerTokens===null);
 return out;
}
export {runOperationalTests};
