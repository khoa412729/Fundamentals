export function unifiedReview(){
 const need=(x,m)=>{if(!x)throw Error(m)},copy=x=>JSON.parse(JSON.stringify(x));
 const actions=["ACC_HEALTH","GITHUB_RELEASE","ACC_MONITOR","Zenny","POCO","PERSONAL_OS_SOURCE"];
 const validTime=x=>Number.isSafeInteger(x)&&x>=0;
 const scopes={ACC_HEALTH:"ACC",GITHUB_RELEASE:"GitHub",ACC_MONITOR:"ACC",Zenny:"RDC",POCO:"RDC",PERSONAL_OS_SOURCE:"GitHub"};
 const pins={release:"935105b2281f70a78f95c92e52a5a77f54e4fac8",compat:"b3a47d1b2f731fa02730c12d84e3a31288f03dfb"};
 const targets={fund:{repo:"khoa412729/Fundamentals",workflow:445008838},rift:{repo:"khoa412729/Rift-suite",workflow:444998482}};
 function init(spec,now){
  need(spec&&Object.keys(spec).sort().join(",")==="expires,id,objective"&&spec.objective==="UNIFIED_READONLY_REVIEW"&&/^ACC-V4-[A-Z0-9-]{1,40}$/.test(spec.id),"SCOPE");
  need(validTime(now)&&validTime(spec.expires)&&spec.expires>now&&spec.expires-now<=7200000,"DEADLINE");
  return {id:spec.id,objective:spec.objective,created:now,expires:spec.expires,revision:0,phase:"ACTIVE",active:null,receipts:[],reason:""};
 }
 function ready(s){
  if(s.phase!=="ACTIVE"||s.active)return [];
  const done=new Set(s.receipts.map(r=>r.action));
  if(!done.has("ACC_HEALTH"))return ["ACC_HEALTH"];
  if(!done.has("GITHUB_RELEASE"))return ["GITHUB_RELEASE"];
  return actions.filter(a=>!done.has(a));
 }
 function reserve(state,action,now){
  need(validTime(now)&&now>=state.created&&now<state.expires,"DEADLINE");need(ready(state).includes(action),"NOT_READY");
  const s=copy(state);s.active={id:s.id+"-"+action,action,scope:scopes[action],started:now};s.revision++;return s;
 }
 function validate(s,r,now){
  const a=s.active;need(a&&r&&r.id===a.id&&r.action===a.action&&r.scope===a.scope,"RECEIPT_SCOPE");
  need(r.status==="OK"&&validTime(r.observed)&&r.observed>=a.started&&r.observed<=now&&now<s.expires,"RECEIPT_TIME_OR_STATUS");
  const v=r.value;need(v&&typeof v==="object","RECEIPT_VALUE");
  switch(a.action){
   case "ACC_HEALTH":need(v.version==="1.1.6"&&v.exception==="NONE"&&Number.isFinite(Date.parse(v.heartbeat))&&now-Date.parse(v.heartbeat)<=900000&&Date.parse(v.heartbeat)<=now,"HEALTH");break;
   case "GITHUB_RELEASE":need(v.repo==="khoa412729/Fundamentals"&&v.version==="1.1.6"&&v.revision===20&&v.sourceBlob===pins.release&&v.actualBlob===pins.release&&/^[0-9a-f]{40}$/.test(v.mainHead),"RELEASE_PIN");break;
   case "ACC_MONITOR":
    need(Array.isArray(v.targets)&&v.targets.length===2,"MONITOR_SHAPE");
    for(const [key,t] of Object.entries(targets)){const matches=v.targets.filter(x=>x.target===key);need(matches.length===1,"MONITOR_TARGET");const x=matches[0];need(x.repository===t.repo&&x.workflowId===t.workflow&&x.branch==="main"&&x.status==="completed"&&x.conclusion==="success"&&Number.isSafeInteger(x.runId)&&x.runId>0&&/^[0-9a-f]{40}$/.test(x.headSha)&&x.ledgerState==="VERIFIED"&&Number.isFinite(Date.parse(x.observedUtc))&&now-Date.parse(x.observedUtc)<=2700000&&Date.parse(x.observedUtc)<=now,"MONITOR_RECEIPT");}
    break;
   case "Zenny":case "POCO":need(v.device===a.action&&v.marker===("ACC-V4-"+a.action.toUpperCase()+"-READONLY")&&v.platform===(a.action==="Zenny"?"Win32NT":"Linux")&&v.finished===true,"HOST_PROBE");break;
   case "PERSONAL_OS_SOURCE":need(v.sourceBlob===pins.compat&&v.compatReleaseBlob===pins.release&&v.compatVersion==="1.1.6"&&v.mode==="SOURCE_ONLY","OS_COMPAT");break;
   default:throw Error("ACTION");
  }
 }
 function accept(state,receipt,now){
  validate(state,receipt,now);const s=copy(state);s.receipts.push(copy(receipt));s.active=null;s.revision++;if(s.receipts.length===actions.length)s.phase="DONE";return s;
 }
 function hold(state,reason){const s=copy(state);if(s.phase==="ACTIVE"){s.phase="HOLD";s.reason=reason;s.revision++}return s}
 return {init,ready,reserve,accept,hold};
}
