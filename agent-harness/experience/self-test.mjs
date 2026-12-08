import {experienceEngine} from './engine.mjs';
function runExperienceTests(e,inputs,receipt){
 const out=[],check=(name,fn)=>{try{if(!fn())throw Error('false');out.push({name,passed:true})}catch(x){out.push({name,passed:false,error:String(x)})}},reject=fn=>{try{fn();return false}catch{return true}},cp=x=>JSON.parse(JSON.stringify(x)),r=e.extract(inputs),q={task:'immutable-read',engineVersion:'1.2.0',authorized:true,conditions:['authorized','exact-pins','independent','read-only','fresh-checks']},hit=e.retrieve(r,inputs,q);
 check('three evidence-derived records',()=>r.records.length===3&&e.validate(r,inputs));
 check('exact match',()=>hit.status==='HIT'&&hit.requiresFreshVerification);
 check('unknown task misses',()=>e.retrieve(r,inputs,{...q,task:'unknown'}).status==='MISS');
 check('version mismatch misses',()=>e.retrieve(r,inputs,{...q,engineVersion:'1.3.0'}).status==='MISS');
 check('authority required',()=>e.retrieve(r,inputs,{...q,authorized:false}).status==='BLOCKED');
 check('missing condition misses',()=>e.retrieve(r,inputs,{...q,conditions:q.conditions.slice(0,-1)}).status==='MISS');
 check('wrong source pin rejected',()=>{const x=cp(inputs);x.benchmark.blob='0'.repeat(40);return reject(()=>e.extract(x))});
 check('unmatched evidence rejected',()=>{const x=cp(inputs);x.benchmark.data.candidate.results=[];return reject(()=>e.extract(x))});
 check('failed regression rejected',()=>{const x=cp(inputs);x.regression.data.redGreen.after.failed=1;return reject(()=>e.extract(x))});
 check('registry tampering rejected',()=>{const x=cp(r);x.records[0].action='write';return reject(()=>e.validate(x,inputs))});
 check('no historical pass substitution',()=>reject(()=>e.verifyReuse(r,inputs,q,{fresh:false,passed:true})));
 check('wrong record rejected',()=>reject(()=>e.verifyReuse(r,inputs,q,{fresh:true,authorized:true,passed:true,recordId:'other',evidenceDigest:'a'.repeat(64)})));
 check('fresh receipt accepted',()=>e.verifyReuse(r,inputs,q,receipt,receipt.digest).status==='VERIFIED');
 check('missing receipt digest rejected',()=>reject(()=>e.verifyReuse(r,inputs,q,{fresh:true,authorized:true,passed:true,recordId:hit.record.id})));
 check('revoked authority cannot verify reuse',()=>reject(()=>e.verifyReuse(r,inputs,{...q,authorized:false},{fresh:true,authorized:true,passed:true,recordId:hit.record.id,evidenceDigest:'a'.repeat(64)})));
 check('forged digest rejected',()=>reject(()=>e.verifyReuse(r,inputs,q,{fresh:true,authorized:true,passed:true,recordId:hit.record.id,evidenceDigest:'a'.repeat(64)})));
 check('tampered receipt rejected',()=>{const x=cp(receipt);x.matched.calls.after=0;return reject(()=>e.verifyReuse(r,inputs,q,x,receipt.digest))});
 check('wrong trusted digest rejected',()=>reject(()=>e.verifyReuse(r,inputs,q,receipt,'a'.repeat(64))));
 return out;
}
export {runExperienceTests};
