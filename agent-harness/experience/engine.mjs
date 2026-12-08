import {resourceOptimizer} from '../resource/engine.mjs';
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
function experienceEngine(p=persistentGoalEngine()){
 const need=(v,m)=>{if(!v)throw Error(m)}, copy=x=>JSON.parse(JSON.stringify(x)), hash=x=>p.sha256(p.canonical(x)), seal=x=>({...x,digest:hash(x)}), valid=x=>{const {digest,...body}=x;return digest===hash(body)};
 const pins={benchmark:'c96de9470dc16314e9516030600c5af4238372b6',regression:'8187770bbeb0e46a8ac09b373901108b7852a7a1'}, ref='3bd1eb06332ef0a4df3c1ffd285523cc9d280f90';
 function extract(inputs){
  for(const k of Object.keys(pins))need(inputs[k]?.blob===pins[k]&&inputs[k].ref===ref,'source pin mismatch');
  const b=inputs.benchmark.data,g=inputs.regression.data;
  need(b.status==='PASS_LIMITED_SCOPE'&&b.baseline.complete&&b.candidate.complete&&p.canonical(b.baseline.results)===p.canonical(b.candidate.results)&&b.matched.calls.before===3&&b.matched.calls.after===2&&b.baseline.events.length===3&&b.candidate.events.length===2&&b.context.verification===true,'benchmark evidence mismatch');
  need(g.redGreen.before.passed===28&&g.redGreen.after.passed===29&&g.redGreen.after.failed===0&&g.redGreen.before.failed==='same bytes at different source not matched','regression evidence mismatch');
  const records=[
   {id:'immutable-read-dedup',version:1,kind:'pattern',task:'immutable-read',conditions:['authorized','exact-pins','independent','read-only','fresh-checks'],action:'group-identical-pins',source:'benchmark'},
   {id:'exact-context-projection',version:1,kind:'pattern',task:'context-projection',conditions:['authorized','exact-pins','required-fields','omission-manifest','fresh-checks'],action:'project-exact-fields',source:'benchmark'},
   {id:'source-identity-guard',version:1,kind:'lesson',task:'matched-comparison',conditions:['authorized','exact-pins','fresh-checks'],action:'compare-id-source-digest',source:'regression'}
  ].map(x=>({...x,status:'ACTIVE',engineVersion:'1.2.0',sourcePin:{ref,blob:pins[x.source],path:'agent-harness/resource/'+(x.source==='benchmark'?'benchmark.json':'regression-evidence.json')},evidenceDigest:hash(inputs[x.source].data)}));
  return seal({schema:1,version:'1.3.0',revision:1,records});
 }
 function validate(reg,inputs){need(valid(reg)&&p.canonical(reg)===p.canonical(extract(inputs)),'registry mismatch');return true}
 function retrieve(reg,inputs,q){validate(reg,inputs);need(q&&typeof q.task==='string'&&Array.isArray(q.conditions)&&typeof q.engineVersion==='string'&&typeof q.authorized==='boolean','invalid query');if(!q.authorized)return {status:'BLOCKED',reason:'AUTHORITY_REQUIRED'};if(q.engineVersion!=='1.2.0')return {status:'MISS',reason:'VERSION_MISMATCH'};const candidates=reg.records.filter(x=>x.task===q.task&&x.status==='ACTIVE'&&x.conditions.every(c=>q.conditions.includes(c)));return candidates.length===1?{status:'HIT',record:copy(candidates[0]),requiresFreshVerification:true}: {status:'MISS',reason:'NO_EXACT_MATCH'};}
 function verifyReuse(reg,inputs,q,receipt, trustedDigest){const hit=retrieve(reg,inputs,q);need(hit.status==='HIT'&&receipt&&valid(receipt)&&receipt.digest===trustedDigest&&receipt.registryDigest===reg.digest&&receipt.recordId===hit.record.id&&p.canonical(receipt.query)===p.canonical(q),'verified receipt required');const o=resourceOptimizer(p);if(hit.record.id==='immutable-read-dedup'){const m=o.matched(receipt.baseline,receipt.candidateRun);need(p.canonical(m)===p.canonical(receipt.matched),'matched evidence mismatch');}else if(hit.record.id==='exact-context-projection'){need(receipt.contract&&receipt.contract.required.length>0&&o.verifyContext(receipt.data,receipt.result,receipt.contract.required,receipt.contract.source),'context mismatch');}else if(hit.record.id==='source-identity-guard'){need(receipt.baseline.complete&&receipt.candidateRun.complete&&receipt.baseline.results.length===1&&receipt.candidateRun.results.length===1,'invalid comparison');const a=receipt.baseline.results[0],b=receipt.candidateRun.results[0];need(a.id===b.id&&a.contentDigest===b.contentDigest&&a.sourceKey!==b.sourceKey,'not a source identity challenge');let rejected=false;try{o.matched(receipt.baseline,receipt.candidateRun)}catch{rejected=true}need(rejected,'source mismatch accepted');}else throw Error('unsupported experience');return {status:'VERIFIED',recordId:hit.record.id,evidenceDigest:receipt.digest};}
 return {extract,validate,retrieve,verifyReuse};
}
export {experienceEngine};
