import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
import {domainReviewCore} from './review-core.mjs';
import {catalogV3,documentPin} from './catalog.mjs';
function documentCapability(p, core, catalog) {
 const need=(x,m)=>{if(!x)throw Error(m)}, hash=x=>p.sha256(p.canonical(x)), seal=x=>({...x,digest:hash(x)}), same=(a,b)=>p.canonical(a)===p.canonical(b), hex=(x,n)=>typeof x==="string"&&x.length===n&&/^[a-f0-9]+$/.test(x);
 const os=core({p,catalog});
 const fields=(x,names)=>Object.keys(x).sort().join(",")===names;
 function validateRequest(req,grant){
  need(req&&Object.keys(req).sort().join(",")==="domain,id,intent,mode,planDigest,texts"&&req.intent==="review-domain-batch"&&req.domain==="cross-domain"&&req.mode==="read"&&typeof req.id==="string"&&/^[a-z0-9-]{1,64}$/.test(req.id),"document request schema");
  need(grant?.taskId===req.id&&grant.domain===req.domain&&grant.authorized===true&&grant.origin==="user-turn","document grant");
  need(fields(grant,"authorized,domain,mode,origin,pins,repo,taskId"),"unexpected document grant fields");
  const plan=os.storedPlan(req.texts,grant);need(plan.digest===req.planDigest,"document plan digest");
  const sort=x=>x.map(y=>p.canonical(y)).sort();need(same(sort(grant.pins),sort(plan.uniquePins)),"exact document grant scope");return plan;
 }
 function current(plan){return plan.items.every(item=>item.domain!=="operations");}
 function validateNewRequest(req,grant){
  const plan=validateRequest(req,grant);
  need(current(plan),"retired document route");
  return plan;
 }
 function registration(id,texts,grant,priority=10){const plan=os.plan(texts,grant),request={id,intent:"review-domain-batch",domain:"cross-domain",mode:"read",texts,planDigest:plan.digest};validateRequest(request,grant);return {op:"register",id,priority,request,grant};}
 function verifyReceipt(j,x){
  const plan=validateRequest(j.request,j.grant);
  need(x&&x.goal===j.id&&x.state===j.state.digest&&x.planDigest===plan.digest&&["PASS","BLOCKED"].includes(x.status),"document receipt scope");
  // Durable receipts can be supplied by a different session. A digest in the
  // same packet is insufficient to authenticate extra instructions or fields.
  need(fields(x,x.status==="BLOCKED"?"calls,digest,errorClass,goal,planDigest,result,state,status":"calls,digest,goal,planDigest,result,state,status"),"document receipt fields");
  const {digest,...body}=x;need(hex(digest,64)&&hash(body)===digest,"document receipt digest");
  if(x.status==="BLOCKED"){need(x.result===null&&x.errorClass==="READ_OR_REVIEW_FAILURE"&&Number.isInteger(x.calls)&&x.calls>=0&&x.calls<=plan.uniquePins.length,"blocked document evidence");return true;}
  const r=x.result;need(r&&r.planDigest===plan.digest&&Array.isArray(r.outputs)&&r.outputs.length===plan.items.length&&r.calls===plan.uniquePins.length&&x.calls===r.calls&&Number.isSafeInteger(r.sourceBytes)&&r.sourceBytes>0&&r.providerTokens===null&&r.policyChanged===false,"document result schema");
  need(fields(r,"calls,digest,outputs,planDigest,policyChanged,providerTokens,sourceBytes"),"document result fields");
  need(r.sourceBytes===plan.uniquePins.reduce((sum,pin)=>sum+documentPin(pin[3]).bytes,0),"document byte count");
  const {digest:rd,...rb}=r;need(hex(rd,64)&&hash(rb)===rd,"document result digest");
  for(let i=0;i<r.outputs.length;i++){const y=r.outputs[i],it=plan.items[i];need(y.id===it.id&&y.domain===it.domain&&same(y.pin,it.pin)&&hex(y.contentDigest,64)&&y.result&&Array.isArray(y.result.headings)&&Number.isInteger(y.result.lineCount)&&y.result.lineCount>0,"document output identity");
   need(hash(y)===documentPin(it.pin[3]).output,"document projection mismatch");
   const v=y.result;
   if(it.id==="review-lesson")need(same(v.lesson?.promptNumbers,[1,2,3,4,5,6])&&same(v.lesson?.answerNumbers,[1,2,3,4,5,6]),"lesson result gate");
   else if(it.id==="review-execution-qa")need(v.administration?.method==="M13"&&v.administration.steps?.length===5&&v.administration.requiresActualSource===true&&v.administration.draftOnly===true,"administration result gate");
   else if(it.id==="review-methodologies")need(v.knowledge?.methodCount===13&&v.knowledge.modules?.length===6,"knowledge result gate");
   else if(it.id==="audit-release")need(v.release?.version==="2.3.0"&&v.release.status==="PASS_LIMITED_SCOPE"&&v.release.tests?.total===354&&v.release.tests?.failed===0&&v.release.registry===22,"release result gate");
   else if(it.id==="review-acc-guide")need(v.operations?.liveHealthObserved===false&&v.operations.queueProtocolPresent===true,"operations result gate");
   else throw Error("unknown output gate");
  }return true;
 }
 async function run(j,freshGrant,adapter){
  need(same(j.grant,freshGrant)&&freshGrant.authorized===true&&typeof adapter==="function","current document scope required");
  const plan=validateNewRequest(j.request,freshGrant),q=j.state.goals.find(x=>x.id===j.id);need(q?.state.tasks.some(t=>t.id==="observe"&&t.status==="RUNNING")&&q.scope===hash({task:j.request,grant:freshGrant}),"held document intent required");
  let calls=0,result;
  try{result=await os.execute(j.request.texts,freshGrant,plan,async pin=>{calls++;const f=await adapter({repo:pin[0],path:pin[1],ref:pin[2],blob:pin[3],mode:"read"});return {pin:[pin[0],pin[1],pin[2],f.sha],blob:f.sha,content:f.content};});}
  catch{return seal({goal:j.id,state:j.state.digest,planDigest:plan.digest,status:"BLOCKED",result:null,errorClass:"READ_OR_REVIEW_FAILURE",calls});}
  const x=seal({goal:j.id,state:j.state.digest,planDigest:plan.digest,status:"PASS",result,calls});verifyReceipt(j,x);return x;
 }
 return {validateRequest,validateNewRequest,current,registration,verifyReceipt,run};
}
function createDocumentCapability(p=persistentGoalEngine()){return documentCapability(p,domainReviewCore,catalogV3());}
export {createDocumentCapability};
