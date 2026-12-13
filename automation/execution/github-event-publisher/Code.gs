/** Isolated one-shot ACC publisher. No production writes, no merge. */
const GP_HEAD='acc-github-publisher-pilot';
const GP_REPO='khoa412729/Fundamentals';
const GP_TITLE='[ACC-EVENT-TEST-02]';
const GP_ID='CHATGPT-ACC-20261213-01';
const GP_HANDLER='publishAccEventOnce';
function gpNeed(ok,msg){if(!ok)throw Error(msg);}
function gpCheck(rows){
 const matches=rows.filter(r=>r[0]===GP_ID);
 gpNeed(matches.length===1,'exact unique task required');
 const r=matches[0];
 gpNeed(r[1]==='SYSTEM_HEALTH'&&r[2]==='DONE','task not DONE');
 const o=JSON.parse(r[3]);
 gpNeed(o.runtimeVersion==='1.1.6'&&o.workerTriggers===1&&o.maxBatch===20&&o.checkedAtUtc===r[4]&&Number.isFinite(Date.parse(r[4]))&&Date.parse(r[4])<=Date.now(),'receipt mismatch');
 return true;
}
function gpRead(id){
 gpNeed(/^[A-Za-z0-9_-]{20,150}$/.test(id||''),'workbook ID');
 const r=UrlFetchApp.fetch('https://sheets.googleapis.com/v4/spreadsheets/'+id+'/values/Commands!A1%3AE1000?valueRenderOption=UNFORMATTED_VALUE',{headers:{Authorization:'Bearer '+ScriptApp.getOAuthToken()},muteHttpExceptions:true,followRedirects:false});
 gpNeed(r.getResponseCode()===200,'Sheets read failed: HTTP '+r.getResponseCode());
 const rows=JSON.parse(r.getContentText()).values;
 gpNeed(Array.isArray(rows)&&rows.length<=1000&&rows[0].slice(0,3).join('|')==='ID|Command|Status','queue shape');
 gpCheck(rows.slice(1));
}
function gpLock(fn){
 const l=LockService.getScriptLock();gpNeed(l.tryLock(1000),'busy');
 try{return fn(PropertiesService.getScriptProperties(),PropertiesService.getUserProperties());}finally{l.releaseLock();}
}
function gpSave(p,s){p.setProperty('GP_STATE',JSON.stringify(s));}
function gpState(p){return JSON.parse(p.getProperty('GP_STATE')||'null');}
function gpTriggers(){return ScriptApp.getProjectTriggers().filter(t=>t.getHandlerFunction()===GP_HANDLER);}
function gpClean(p,u){
 p.setProperty('GP_ENABLED','OFF');u.deleteProperty('GP_TOKEN');p.deleteProperty('GP_TOKEN');
 gpTriggers().forEach(t=>ScriptApp.deleteTrigger(t));
}
function gpFinish(p,u,s,phase,detail){
 s.phase=phase;s.detail=detail;s.finishedUtc=new Date().toISOString();gpSave(p,s);
 try{gpClean(p,u);}catch(_){console.log('Cleanup needs review; terminal state prevents sends.');}
 console.log(phase+' '+detail);return phase;
}
// Owner enrolls a separate fine-grained token in Script Properties, runs once.
function armAccEventPilot(){
 return gpLock((p,u)=>{
  gpNeed(!gpState(p)&&gpTriggers().length===0,'pilot already enrolled');
  gpNeed(p.getProperty('GP_ENABLED')==='ON','owner must arm ON');
  const id=p.getProperty('GP_WORKBOOK_ID'),token=p.getProperty('GP_TOKEN');
  gpNeed(typeof token==='string'&&/^github_pat_[A-Za-z0-9_]{20,300}$/.test(token),'fine-grained PAT required');
  gpRead(id);
  u.setProperty('GP_TOKEN',token);p.deleteProperty('GP_TOKEN');
  const s={phase:'ARMED',workbook:id,expires:Date.now()+30*60000};gpSave(p,s);
  try{ScriptApp.newTrigger(GP_HANDLER).timeBased().after(60000).create();gpNeed(gpTriggers().length===1,'trigger count');}
  catch(_){return gpFinish(p,u,s,'HOLD','install failed');}
  console.log('ARMED one-shot publisher; no manual execution needed');return 'ARMED';
 });
}
function gpFetch(token,path,method,payload){
 const opts={method,headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},muteHttpExceptions:true,followRedirects:false};
 if(payload){opts.contentType='application/json';opts.payload=JSON.stringify(payload);}
 return UrlFetchApp.fetch('https://api.github.com/repos/'+GP_REPO+path,opts);
}
function publishAccEventOnce(){
 return gpLock((p,u)=>{
  const s=gpState(p);if(!s)return 'UNCONFIGURED';
  if(s.phase==='SENDING')return gpFinish(p,u,s,'HOLD','uncertain prior submission; no retry');
  if(s.phase!=='ARMED')return s.phase;
  try{
   gpNeed(p.getProperty('GP_ENABLED')==='ON'&&Date.now()<s.expires&&p.getProperty('GP_WORKBOOK_ID')===s.workbook,'disabled, expired or changed');
   gpRead(s.workbook);
   const token=u.getProperty('GP_TOKEN');gpNeed(typeof token==='string'&&/^github_pat_[A-Za-z0-9_]{20,300}$/.test(token),'token missing');
   const check=gpFetch(token,'/pulls?state=all&head=khoa412729%3A'+GP_HEAD+'&base=main&per_page=1','get');
   gpNeed(check.getResponseCode()===200&&Array.isArray(JSON.parse(check.getContentText()))&&JSON.parse(check.getContentText()).length===0,'preflight: PR exists or inaccessible');
   s.phase='SENDING';gpSave(p,s);
   const r=gpFetch(token,'/pulls','post',{title:GP_TITLE,head:GP_HEAD,base:'main',draft:true,body:'One-time ACC event publisher acceptance marker. No merge or deployment requested.'});
   gpNeed(r.getResponseCode()===201,'GitHub submission rejected or uncertain');
   const x=JSON.parse(r.getContentText());
   gpNeed(Number.isSafeInteger(x.number)&&x.number>0&&x.title===GP_TITLE&&x.draft===true&&x.head.ref===GP_HEAD&&x.base.ref==='main','unexpected PR receipt');
   s.pr=x.number;return gpFinish(p,u,s,'SUBMITTED','PR #'+x.number+'; confirm callback independently');
  }catch(_){return gpFinish(p,u,s,'HOLD','validation or submission failed; reconcile before retry');}
 });
}
function stopAccEventPilot(){return gpLock((p,u)=>{const s=gpState(p)||{phase:'UNCONFIGURED'};if(s.phase==='SUBMITTED'||s.phase==='HOLD'){gpClean(p,u);return s.phase;}return gpFinish(p,u,s,'STOPPED','owner stopped');});}
