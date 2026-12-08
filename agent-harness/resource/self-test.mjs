import {resourceOptimizer} from './engine.mjs';
async function runRTOTests(o=resourceOptimizer()){
 const out=[],check=async(name,fn)=>{try{if(!await fn())throw Error('false');out.push({name,passed:true});}catch(e){out.push({name,passed:false,error:String(e)});}},reject=fn=>{try{fn();return false}catch{return true}};
 const ref='a'.repeat(40),blob='b'.repeat(40),q={id:'a',repo:'khoa412729/Fundamentals',path:'agent-harness/test.json',mode:'read',ref,blob},r={...q,id:'b'},s={...q,id:'c',ref:'c'.repeat(40)},src={path:q.path,ref,blob},data={goal:'g',criteria:['x'],state:{next:'verify'},history:'x'.repeat(5000)},required=['goal','criteria','state'];
 const reader=async x=>({sha:x.blob,content:'sample '+x.ref});
 await check('UTF-8 Vietnamese and emoji',()=>o.bytes('Việt😀')===10);
 await check('unpaired surrogate rejected',()=>reject(()=>o.bytes(String.fromCharCode(0xd800))));
 await check('null unavailable not zero',()=>o.metric(null,'tokens','unavailable','no telemetry').value===null&&reject(()=>o.metric(0,'tokens','unavailable','no telemetry')));
 await check('estimated tokens explicitly labeled',()=>o.tokenEstimate(9).value===3&&o.tokenEstimate(9).kind==='estimated');
 await check('mixed provenance cannot compare',()=>reject(()=>o.compareMetric(o.tokenEstimate(4),o.metric(1,'tokens','observed','provider'))));
 await check('zero baseline no percentage',()=>o.compareMetric(o.tokenEstimate(0),o.tokenEstimate(4)).basisPoints===null);
 await check('baseline preserves duplicate reads',()=>o.plan([q,r]).groups.length===2);
 await check('optimized merges exact pins',()=>o.plan([q,r],{optimize:true}).groups.length===1);
 await check('different ref never merges',()=>o.plan([q,s],{optimize:true}).groups.length===2);
 await check('conflicting pin rejected',()=>reject(()=>o.plan([q,{...r,blob:'d'.repeat(40)}],{optimize:true})));
 await check('duplicate logical id rejected',()=>reject(()=>o.plan([q,q])));
 await check('mutable ref rejected',()=>reject(()=>o.plan([{...q,ref:'main'}])));
 await check('write rejected',()=>reject(()=>o.plan([{...q,mode:'write'}])));
 await check('path traversal rejected',()=>reject(()=>o.plan([{...q,path:'agent-harness/../a'}])));
 await check('support included in budget',()=>reject(()=>o.plan([q,s],{supportCalls:7})));
 await check('budget cannot exceed eight',()=>reject(()=>o.plan([q],{maxCalls:9})));
 await check('matched logical outputs',async()=>{const a=await o.execute([q,r,s],reader),b=await o.execute([q,r,s],reader,{optimize:true});return o.matched(a,b).calls.delta===1&&b.results.length===3});
 await check('pin mismatch aborts without retry',async()=>{const a=await o.execute([q,s],async()=>({sha:'e'.repeat(40),content:'x'}));return !a.complete&&a.events.length===1&&a.events[0].status==='FAILED'});
 await check('failed call counted',async()=>{const a=await o.execute([q],async()=>{throw Error('failed')});return a.metrics.readCalls.value===1&&a.metrics.providerTokens.value===null});
 await check('incomplete comparison rejected',async()=>{const a=await o.execute([q],reader),b=await o.execute([q],async()=>{throw Error('failed')});return reject(()=>o.matched(a,b))});
 await check('unequal outputs rejected',async()=>{const a=await o.execute([q],reader),b=await o.execute([q],async x=>({sha:x.blob,content:'different'}));return reject(()=>o.matched(a,b))});
 await check('same bytes at different source not matched',async()=>{const read=async x=>({sha:x.blob,content:'same'});const a=await o.execute([q],read),b=await o.execute([{...s,id:q.id}],read);return reject(()=>o.matched(a,b))});
 await check('required fields exact and omissions disclosed',()=>{const x=o.context(data,{required,optional:['history'],maxBytes:500,source:src});return o.verifyContext(data,x,required,src)&&x.packet.omitted.join()==='history'});
 await check('missing required field fails closed',()=>reject(()=>o.context(data,{required:['missing'],maxBytes:500,source:src})));
 await check('mandatory overflow blocks rather than truncates',()=>o.context(data,{required,maxBytes:10,source:src}).status==='BUDGET_EXHAUSTED');
 await check('optional included if fits',()=>o.context(data,{required,optional:['history'],maxBytes:10000,source:src}).packet.omitted.length===0);
 await check('tampered projected value rejected',()=>{const x=o.context(data,{required,maxBytes:500,source:src});x.packet.fields.goal='other';return reject(()=>o.verifyContext(data,x,required,src))});
 await check('tampered source rejected',()=>{const x=o.context(data,{required,maxBytes:500,source:src});return reject(()=>o.verifyContext(data,x,required,{...src,ref:'f'.repeat(40)}))});
 await check('tampered omission manifest rejected',()=>{const x=o.context(data,{required,maxBytes:500,source:src});x.packet.omitted=[];return reject(()=>o.verifyContext(data,x,required,src))});
 return out;
}
export {runRTOTests};
if(typeof process!=='undefined'&&process.argv[1]?.endsWith('/resource/self-test.mjs')){const r=await runRTOTests();console.log(JSON.stringify(r,null,2));if(r.some(x=>!x.passed))process.exitCode=1;}
