import {persistentGoalEngine} from '../persistent-goals/engine.mjs';

function resourceOptimizer(p=persistentGoalEngine()){
 const need=(x,m)=>{if(!x)throw Error(m)}, hex=(x,n)=>typeof x==='string'&&x.length===n&&/^[0-9a-f]+$/.test(x), uint=x=>Number.isSafeInteger(x)&&x>=0, copy=x=>JSON.parse(JSON.stringify(x)), digest=x=>p.sha256(p.canonical(x));
 const bytes=s=>{need(typeof s==='string','string required');let n=0;for(const c of s){const k=c.codePointAt(0);need(k<0xd800||k>0xdfff,'invalid unicode');n+=k<128?1:k<2048?2:k<65536?3:4;}return n;};
 const size=x=>bytes(p.canonical(x));
 function metric(value,unit,kind,source){
  need(['bytes','calls','tokens','ms','microUSD'].includes(unit)&&['observed','estimated','unavailable'].includes(kind)&&typeof source==='string'&&source.length>0,'invalid metric');
  need(kind==='unavailable'?value===null:uint(value),'invalid value');
  return {value,unit,kind,source};
 }
 function tokenEstimate(n,bytesPerToken=4){need(uint(n)&&Number.isInteger(bytesPerToken)&&bytesPerToken>0,'invalid estimate');return metric(Math.ceil(n/bytesPerToken),'tokens','estimated','heuristic: ceil(UTF-8 bytes/'+bytesPerToken+'); not provider usage');}
 function compareMetric(a,b){
  for(const m of [a,b])metric(m.value,m.unit,m.kind,m.source);
  need(a.unit===b.unit&&a.kind===b.kind&&a.source===b.source&&a.kind!=='unavailable','incomparable metrics');
  return {before:a.value,after:b.value,delta:a.value-b.value,basisPoints:a.value?Math.round((a.value-b.value)/a.value*10000):null,unit:a.unit,kind:a.kind,source:a.source};
 }
 function request(q){
  need(q&&Object.keys(q).sort().join()==='blob,id,mode,path,ref,repo'&&q.mode==='read'&&q.repo==='khoa412729/Fundamentals'&&typeof q.id==='string'&&/^[a-zA-Z0-9_-]{1,64}$/.test(q.id)&&typeof q.path==='string'&&q.path.startsWith('agent-harness/')&&q.path.length<=250&&q.path.split('/').every(s=>/^[A-Za-z0-9_-][A-Za-z0-9_.-]*$/.test(s)&&!s.endsWith('.'))&&hex(q.ref,40)&&hex(q.blob,40),'immutable scoped read required');return q;
 }
 function key(q){request(q);return p.canonical([q.repo,q.path,q.ref,q.blob]);}
 function plan(requests,{optimize=false,supportCalls=0,maxCalls=8}={}){
  need(Array.isArray(requests)&&requests.length>0&&requests.length<=128&&typeof optimize==='boolean'&&uint(supportCalls)&&Number.isInteger(maxCalls)&&maxCalls>=1&&maxCalls<=8&&supportCalls<maxCalls,'invalid plan budget');
  requests.forEach(request);need(new Set(requests.map(q=>q.id)).size===requests.length,'duplicate logical id');
  const map=new Map(),pins=new Map(),groups=[];
  for(const q of requests){const k=key(q),loc=p.canonical([q.repo,q.path,q.ref]);need(!pins.has(loc)||pins.get(loc)===q.blob,'conflicting blob pins');pins.set(loc,q.blob);
   if(optimize&&map.has(k)){map.get(k).ids.push(q.id);continue;}
   const g={request:copy(q),ids:[q.id]};groups.push(g);map.set(k,g);
  }
  need(groups.length+supportCalls<=maxCalls,'batch budget exceeded');return {optimize,supportCalls,maxCalls,plannedCalls:groups.length+supportCalls,groups};
 }
 async function execute(requests,read,options={}){
  need(typeof read==='function','read adapter required');const b=plan(requests,options),events=[],results=[];
  for(const g of b.groups){
   const e={key:key(g.request),ids:g.ids,attempted:true,status:'FAILED'};events.push(e);
   try{const x=await read(copy(g.request));need(x&&x.sha===g.request.blob&&typeof x.content==='string','blob or response mismatch');e.status='OK';e.contentDigest=p.sha256(x.content);e.bytes=bytes(x.content);
    for(const id of g.ids)results.push({id,sourceKey:e.key,contentDigest:e.contentDigest});
   }catch(err){e.status='FAILED';e.errorClass='READ_OR_PIN_FAILURE';break;}
  }
  const byId=new Map(results.map(x=>[x.id,x]));
  return {complete:results.length===requests.length,events,results:requests.filter(q=>byId.has(q.id)).map(q=>byId.get(q.id)),metrics:{readCalls:metric(events.length,'calls','observed','adapter invocations; support excluded'),returnedBytes:metric(events.reduce((n,e)=>n+(e.bytes??0),0),'bytes','observed','verified response content UTF-8; support excluded'),providerTokens:metric(null,'tokens','unavailable','provider telemetry not supplied'),supportCallsPlanned:b.supportCalls}};
 }
 function matched(a,b){
  need(a.complete&&b.complete&&p.canonical(a.results)===p.canonical(b.results),'unmatched or incomplete outputs');
  return {logicalOutputs:a.results.length,outputDigest:digest(a.results),calls:compareMetric(a.metrics.readCalls,b.metrics.readCalls),bytes:compareMetric(a.metrics.returnedBytes,b.metrics.returnedBytes)};
 }
 function context(data,{required,optional=[],maxBytes,source}){
  need(data&&typeof data==='object'&&!Array.isArray(data)&&Array.isArray(required)&&required.length>0&&Array.isArray(optional)&&uint(maxBytes)&&maxBytes>0,'invalid context contract');
  need(source&&hex(source.ref,40)&&hex(source.blob,40)&&typeof source.path==='string','source pin required');
  const keys=[...required,...optional];need(keys.every(k=>typeof k==='string'&&k.length>0&&!['__proto__','constructor','prototype'].includes(k))&&new Set(keys).size===keys.length,'invalid keys');
  need(required.every(k=>Object.hasOwn(data,k)),'required context missing');
  const out={source:copy(source),fields:Object.fromEntries(required.map(k=>[k,copy(data[k])])),omitted:[]};
  const omitted=Object.keys(data).filter(k=>!required.includes(k)).sort();out.omitted=omitted;
  if(size(out)>maxBytes)return {status:'BUDGET_EXHAUSTED',packet:null,requiredBytes:size(out)};
  for(const k of optional){if(!Object.hasOwn(data,k))continue;const candidate={...out,fields:{...out.fields,[k]:copy(data[k])},omitted:out.omitted.filter(x=>x!==k)};if(size(candidate)<=maxBytes){out.fields=candidate.fields;out.omitted=candidate.omitted;}}
  return {status:'READY',packet:out,bytes:size(out)};
 }
 function verifyContext(data,result,required,source){
  need(result.status==='READY'&&p.canonical(result.packet.source)===p.canonical(source),'context unavailable or source mismatch');
  need(required.every(k=>Object.hasOwn(result.packet.fields,k))&&Object.keys(result.packet.fields).every(k=>Object.hasOwn(data,k)&&p.canonical(data[k])===p.canonical(result.packet.fields[k])),'context field mismatch');
  need(p.canonical(result.packet.omitted)===p.canonical(Object.keys(data).filter(k=>!Object.hasOwn(result.packet.fields,k)).sort()),'omission manifest mismatch');
  need(size(result.packet)===result.bytes,'context size mismatch');return true;
 }
 return {bytes,size,metric,tokenEstimate,compareMetric,plan,execute,matched,context,verifyContext};
}
export {resourceOptimizer};
