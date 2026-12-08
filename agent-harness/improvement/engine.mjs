import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
const BASE='c70d3525b2fb9e8d8a25bb6a59c49c508e69b0b5';
const SOURCES={
 v07:{path:'agent-harness/acceptance-v0.7.0.json',blob:'ea0e589a9d7308fa4e202cf288caff393bbcf2cc'},
 v09:{path:'agent-harness/orchestration/poc/receipt.json',blob:'423097eccbc0ccfda53981adaee7ab70c182195b'},
 v10:{path:'agent-harness/unified/poc-receipt.json',blob:'0f8d7a61ecb84ac68fb498c3770ae7b1d4bb969d'},
 a10:{path:'agent-harness/unified/acceptance-v1.0.0.json',blob:'fc00b044b213ef1adfcf5353cc5765b4121d701d'}
};
function improvement(p=persistentGoalEngine()){
 const need=(x,m)=>{if(!x)throw Error(m)},hex=(x,n)=>typeof x==='string'&&x.length===n&&/^[a-f0-9]+$/.test(x),digest=x=>p.sha256(p.canonical(x)),copy=x=>JSON.parse(JSON.stringify(x)),same=(a,b)=>p.canonical(a)===p.canonical(b);
 const seal=x=>({...copy(x),digest:digest(x)});
 function verify(x){need(x&&hex(x.digest,64),'missing digest');const {digest:d,...body}=x;need(d===digest(body),'integrity mismatch');return true;}
 function extract(inputs){
  need(inputs&&Object.keys(inputs).sort().join()===Object.keys(SOURCES).sort().join(),'source set mismatch');
  for(const [key,pin] of Object.entries(SOURCES)){const x=inputs[key];need(x.path===pin.path&&x.blob===pin.blob&&x.data?.status==='PASS_LIMITED_SCOPE','source pin mismatch '+key);}
  const {v07,v09,v10,a10}=Object.fromEntries(Object.entries(inputs).map(([k,v])=>[k,v.data]));
  const find=(a,pattern)=>{need(Array.isArray(a),'missing evidence array');const s=a.filter(x=>typeof x==='string'&&pattern.test(x));need(s.length===1,'ambiguous evidence '+pattern);return s[0];};
  const incidents=[];
  const add=(id,version,category,origin,source,locator,observation,extra={})=>incidents.push({id,version,category,origin,source:{...SOURCES[source],ref:'https://github.com/khoa412729/Fundamentals/blob/'+BASE+'/'+SOURCES[source].path,locator},observation,...extra});
  add('v07-cap','0.7','tool-batch-cap','organic','v07','blockersResolved',find(v07.blockersResolved,/per-batch tool-call cap/));
  add('v07-lookup','0.7','lookup-error','organic','v07','blockersResolved',find(v07.blockersResolved,/trailing slash/));
  need(v07.metrics?.qaFailures===1&&v07.metrics?.qaRepairs===1,'v07 QA count');
  add('v07-seed','0.7','quality-gate','seeded','v07','limitations',find(v07.limitations,/Seeded metric-label error/));
  add('v09-cap','0.9','tool-batch-cap','organic','v09','recoveryNotes',find(v09.recoveryNotes,/hit the Code Mode tool-call cap/),{linkedSymptoms:[find(v09.recoveryNotes,/HTTP 422/)],recovery:find(v09.recoveryNotes,/Replay re-executed/)});
  need(v10.metrics?.seededQualityFailures===1&&v10.metrics?.repairs===1&&v10.domains?.find(x=>x.id==='upah-edu-poc')?.seededFailure===true,'v10 seed evidence');
  add('v10-seed','1.0','quality-gate','seeded','a10','corrections',find(a10.corrections,/Seeded education candidate/));
  const preflight=find(v10.limitations,/source-pin preflight failed/);
  const corroboration=find(a10.corrections,/Source-pin preflight failed/);
  add('v10-pin','1.0','source-pin','organic','v10','limitations',preflight,{corroboration:{...SOURCES.a10,locator:'corrections',observation:corroboration}});
  need(v09.actual?.validatedSnapshots===13&&v10.operationalRegistry?.validatedSnapshots===15,'workload evidence');
  return seal({version:'1.1.0',baseline:BASE,coverage:'selected pinned development/POC records; not exhaustive',sources:copy(SOURCES),incidents,workloads:[{id:'mwo-replay',items:13,source:'v09.actual.validatedSnapshots'},{id:'upah-replay',items:15,source:'v10.operationalRegistry.validatedSnapshots'}]});
 }
 function evaluate(corpus){
  verify(corpus);need(corpus.baseline===BASE&&Array.isArray(corpus.incidents)&&corpus.incidents.length<=64,'corpus scope');
  const unique=new Map();
  for(const x of corpus.incidents){need(typeof x.id==='string'&&/^[a-z0-9-]+$/.test(x.id)&&['organic','seeded'].includes(x.origin)&&['tool-batch-cap','lookup-error','quality-gate','source-pin'].includes(x.category)&&typeof x.observation==='string'&&x.observation.length>0,'invalid incident');need(Object.values(SOURCES).some(s=>s.path===x.source?.path&&s.blob===x.source?.blob)&&typeof x.source?.locator==='string'&&x.source?.ref==='https://github.com/khoa412729/Fundamentals/blob/'+BASE+'/'+x.source.path,'invalid provenance');if(unique.has(x.id))need(same(unique.get(x.id),x),'conflicting duplicate');else unique.set(x.id,x);}
  const incidents=[...unique.values()].sort((a,b)=>a.id.localeCompare(b.id)),organic=incidents.filter(x=>x.origin==='organic'),seeded=incidents.filter(x=>x.origin==='seeded');
  const counts={};for(const x of organic)counts[x.category]=(counts[x.category]??0)+1;
  const recurring=Object.keys(counts).sort().filter(k=>counts[k]>=2).map(category=>({category,count:counts[category],incidentIds:organic.filter(x=>x.category===category).map(x=>x.id)}));
  return seal({version:'1.1.0',baseline:BASE,corpusDigest:corpus.digest,uniqueIncidents:incidents.length,organic:organic.length,seeded:seeded.length,duplicatesIgnored:corpus.incidents.length-incidents.length,organicCounts:counts,recurring,coverage:'selected incident episodes only; no failure rate or causal inference'});
 }
 function propose(evaluation){
  verify(evaluation);need(evaluation.baseline===BASE,'baseline mismatch');const x=evaluation.recurring.find(r=>r.category==='tool-batch-cap');if(!x||x.count<2||new Set(x.incidentIds).size<2)return null;
  return seal({version:'1.1.0',id:'bounded-read-batch-v1',baseline:BASE,evaluationDigest:evaluation.digest,incidentIds:copy(x.incidentIds),scope:'independent read-only verification',policy:{maxPlannedCalls:8,includeSupportReads:true,requireAnchor:true,stopOnError:true,writes:false},status:'STAGED',approvalRequired:true});
 }
 function plan(items,{supportReads=0,maxCalls=8}={}){
  need(Array.isArray(items)&&items.length>=1&&items.length<=128&&items.every(x=>typeof x==='string'&&x.length>0)&&new Set(items).size===items.length,'invalid items');need(Number.isInteger(maxCalls)&&maxCalls>=2&&maxCalls<=8&&Number.isInteger(supportReads)&&supportReads>=0&&supportReads<maxCalls,'invalid batch budget');
  const out=[],size=maxCalls-supportReads;for(let i=0;i<items.length;i+=size){const ids=items.slice(i,i+size);out.push({index:out.length+1,items:ids,supportReads,plannedCalls:ids.length+supportReads,previousAnchor:i===0?null:items[i-1],nextAnchor:ids.at(-1)});}return out;
 }
 function compare(workloads,{modeledCap=12,supportReads=4}={}){
  need(Array.isArray(workloads)&&workloads.length>=1&&workloads.length<=8&&Number.isInteger(modeledCap)&&modeledCap>=8&&modeledCap<=64,'invalid modeled cap');
  return workloads.map(w=>{need(Number.isInteger(w.items)&&w.items>=1&&w.items<=128,'invalid workload');const ids=Array.from({length:w.items},(_,i)=>'item-'+i),b=plan(ids,{supportReads}),oldCalls=w.items+supportReads;return {id:w.id,items:w.items,modeledCap,supportReads,baseline:{batches:1,plannedCalls:oldCalls,modeledCapViolations:Number(oldCalls>modeledCap),modeledCoverage:oldCalls<=modeledCap?w.items:Math.max(0,modeledCap-supportReads)},candidate:{batches:b.length,plannedCalls:b.reduce((n,x)=>n+x.plannedCalls,0),modeledCapViolations:b.filter(x=>x.plannedCalls>modeledCap).length,modeledCoverage:b.flatMap(x=>x.items).length},interpretation:'executed deterministic model fixture; not measured tool calls, tokens or latency'};});
 }
 function approvalGate(proposal,evidence,approval,currentBaseline){
  verify(proposal);verify(evidence);need(proposal.status==='STAGED'&&proposal.approvalRequired===true&&proposal.id==='bounded-read-batch-v1'&&proposal.scope==='independent read-only verification'&&same(proposal.policy,{maxPlannedCalls:8,includeSupportReads:true,requireAnchor:true,stopOnError:true,writes:false}),'invalid proposal policy');
  if(currentBaseline!==proposal.baseline||evidence.baseline!==proposal.baseline||evidence.proposalDigest!==proposal.digest)return {eligible:false,reason:'STALE_OR_MISMATCH'};
  if(!same(evidence.checks,{newTests:true,legacyRegression:true,matchedModel:true,liveReplay:true,scopePreserved:true}))return {eligible:false,reason:'CHECKS_INCOMPLETE'};
  if(!approval||approval.explicit!==true||approval.proposalDigest!==proposal.digest||approval.evidenceDigest!==evidence.digest||approval.baseline!==proposal.baseline||approval.actor!=='khoa412729')return {eligible:false,reason:'EXPLICIT_APPROVAL_REQUIRED'};
  return {eligible:true,reason:'ADAPTER_MUST_VERIFY_HUMAN_APPROVAL_AND_SOURCE_PINS'};
 }
 return {seal,verify,extract,evaluate,propose,plan,compare,approvalGate};
}
export {improvement};
