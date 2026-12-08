import {adaptive} from './engine.mjs';
async function runAdaptiveTests(a,reg,inputs,requests){
 const out=[],check=async(name,fn)=>{try{if(!await fn())throw Error('false');out.push({name,passed:true})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=async fn=>{try{await fn();return false}catch{return true}};
 const task={id:'test',domain:'engineering',kind:'immutable-read',mode:'read',independent:true,maxCalls:3,requests},grant={authorized:true,taskId:'test',domain:'engineering',mode:'read',pins:requests.map(q=>[q.repo,q.path,q.ref,q.blob])},route=(t=task,g=grant)=>a.route(t,g,reg,inputs),d=route(),read=async q=>({sha:q.blob,content:q.path});
 await check('dedup selected',()=>d.strategy==='dedup'&&d.plannedCalls===2);
 await check('dependent fallback',()=>route({...task,independent:false}).strategy==='read');
 await check('authority denied',()=>reject(()=>route(task,{...grant,authorized:false})));
 await check('domain denied',()=>reject(()=>route({...task,domain:'operations'})));
 await check('write denied',()=>reject(()=>route({...task,mode:'write'})));
 await check('pin denied',()=>reject(()=>route(task,{...grant,pins:[]})));
 await check('budget denied',()=>reject(()=>route({...task,maxCalls:1})));
 await check('decision tamper denied',()=>reject(()=>a.execute(task,grant,reg,inputs,{...d,strategy:'read'},read)));
 const receipt=await a.execute(task,grant,reg,inputs,d,read);
 await check('fixture execution',()=>receipt.status==='PASS'&&receipt.actualCalls===2);
 await check('feedback keeps policy',()=>a.feedback(d,receipt,receipt.digest).policyChanged===false);
 await check('fake receipt denied',()=>reject(()=>a.feedback(d,{...receipt,status:'BLOCKED'},receipt.digest)));
 const bad=await a.execute(task,grant,reg,inputs,d,async()=>({sha:'bad'}));
 await check('failure stops',()=>bad.status==='BLOCKED'&&bad.actualCalls===1);
 await check('failure review no retry',()=>a.feedback(d,bad,bad.digest).status==='REVIEW'&&!a.feedback(d,bad,bad.digest).automaticRetry);
 await check('unapproved registry rejected',()=>reject(()=>a.route(task,grant,{...reg,digest:'a'.repeat(64)},inputs)));
 return out;
}
export {runAdaptiveTests};
