/** Separate, owner-only Apps Script pilot. No production mutation, no web app.
 * Mail.Send only; one bounded send; no refresh token for this pilot.
 */
const EP_SUBJECT='[ACC-EVENT-TEST-01]';
const EP_HANDLER='publishOutlookPilot';
const EP_SCOPE='https://graph.microsoft.com/Mail.Send';
const EP_ROOT='https://login.microsoftonline.com/consumers/oauth2/v2.0/';
function epRequire_(ok,msg){if(!ok)throw Error(msg);}
function epConfig_(p){
  const c={clientId:p.getProperty('EP_CLIENT_ID'),workbook:p.getProperty('EP_WORKBOOK_ID'),recipient:p.getProperty('EP_RECIPIENT'),task:p.getProperty('EP_TASK_ID')};
  epRequire_(/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(c.clientId||''),'client ID');
  epRequire_(/^[A-Za-z0-9_-]{20,150}$/.test(c.workbook||''),'workbook ID');
  epRequire_(/^[A-Za-z0-9._%+-]+@gmail\.com$/i.test(c.recipient||''),'one Gmail recipient required');
  epRequire_(c.task==='CHATGPT-ACC-20261213-01','exact pilot task required');
  return c;
}
function epSelect_(rows,formulas,task){
  epRequire_(rows.length<=1000&&rows.length===formulas.length,'queue bound');
  const hits=rows.map((r,i)=>({r,i})).filter(x=>x.r[0]===task);
  epRequire_(hits.length===1,'unique pilot task required');
  const {r,i}=hits[0];
  epRequire_(!formulas[i].some(Boolean)&&r[1]==='SYSTEM_HEALTH','task identity');
  if(r[2]==='PENDING')return null;
  epRequire_(r[2]==='DONE'&&typeof r[3]==='string'&&r[3].length<=20000&&typeof r[4]==='string','terminal task');
  const result=JSON.parse(r[3]);
  epRequire_(result.runtimeVersion==='1.1.6'&&result.workerTriggers===1&&result.maxBatch===20&&result.checkedAtUtc===r[4]&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(r[4])&&Number.isFinite(Date.parse(r[4]))&&Date.parse(r[4])<=Date.now(),'receipt criteria');
  return {id:task,status:'DONE',version:result.runtimeVersion,finishedUtc:r[4]};
}
function epRead_(c){
  // Advanced Sheets API supports the read-only OAuth scope, unlike SpreadsheetApp.openById.
  const response=Sheets.Spreadsheets.get(c.workbook,{ranges:['Commands!A1:G1000'],includeGridData:true,fields:'sheets(properties(title,gridProperties(rowCount)),data(startRow,startColumn,rowData(values(userEnteredValue,effectiveValue))))'});
  epRequire_(response.sheets&&response.sheets.length===1,'unique Commands sheet');
  const sheet=response.sheets[0],p=sheet.properties,blocks=sheet.data||[];
  epRequire_(p.title==='Commands'&&p.gridProperties.rowCount===1000&&blocks.length===1,'Commands grid bounds');
  const block=blocks[0];epRequire_(!block.startRow&&!block.startColumn,'range offset');
  const data=block.rowData||[];
  epRequire_(data.length>=2&&data.length<=1000,'queue bounds');
  const cells=r=>Array.from({length:7},(_,i)=>(r.values||[])[i]||{});
  const value=cell=>{const x=cell.effectiveValue||{};return x.stringValue??x.numberValue??x.boolValue??'';};
  const header=cells(data[0]);epRequire_(header.slice(0,3).map(value).join('|')==='ID|Command|Status'&&!header.some(x=>x.userEnteredValue?.formulaValue),'queue header');
  const rows=data.slice(1).map(r=>cells(r).map(value)),formulas=data.slice(1).map(r=>cells(r).map(x=>x.userEnteredValue?.formulaValue||''));
  return epSelect_(rows,formulas,c.task);
}
function epState_(p){return JSON.parse(p.getProperty('EP_STATE')||'null');}
function epSave_(p,s){p.setProperty('EP_STATE',JSON.stringify(s));}
function epSame_(s,c){epRequire_(JSON.stringify(s.config)===JSON.stringify(c),'configuration changed');}
function epLock_(fn){
  const l=LockService.getScriptLock();
  epRequire_(l.tryLock(1000),'pilot busy');
  try{return fn(PropertiesService.getScriptProperties(),PropertiesService.getUserProperties());}finally{l.releaseLock();}
}
function epPost_(suffix,data){
  return UrlFetchApp.fetch(EP_ROOT+suffix,{method:'post',payload:data,muteHttpExceptions:true,followRedirects:false});
}
function epTriggers_(){return ScriptApp.getProjectTriggers().filter(t=>t.getHandlerFunction()===EP_HANDLER);}
function epCleanup_(u){u.deleteProperty('EP_DEVICE');u.deleteProperty('EP_TOKEN');epTriggers_().forEach(t=>ScriptApp.deleteTrigger(t));}
function epFinish_(p,u,s,status,detail){
  s.phase=status;s.detail=detail;s.finishedUtc=new Date().toISOString();
  epSave_(p,s);
  try{epCleanup_(u);}catch(_){console.log('Cleanup needs owner review; terminal state blocks sends.');}
  console.log(status+' '+detail);return status;
}
// Run only while ready to sign in to your OWN registered Microsoft application.
// The short-lived user code is shown only to the project owner in their editor log.
function beginOutlookConsent(){
 return epLock_((p,u)=>{
  const c=epConfig_(p);epRequire_(!epState_(p)&&epTriggers_().length===0,'new pilot required');
  epRequire_(p.getProperty('EP_ENABLED')==='OFF','start with OFF');
  epRead_(c);
  const r=epPost_('devicecode',{client_id:c.clientId,scope:EP_SCOPE});
  epRequire_(r.getResponseCode()===200,'Microsoft device authorization rejected');
  const x=JSON.parse(r.getContentText());
  epRequire_(typeof x.device_code==='string'&&/^[A-Z0-9-]{4,20}$/i.test(x.user_code||'')&&Number.isFinite(x.expires_in)&&x.expires_in>0&&Number.isFinite(x.interval)&&x.interval>=1,'authorization response');
  const now=Date.now();
  u.setProperty('EP_DEVICE',JSON.stringify({code:x.device_code,until:now+Math.min(x.expires_in,900)*1000,next:now+x.interval*1000,interval:x.interval*1000}));
  epSave_(p,{phase:'CONSENT_PENDING',config:c,createdUtc:new Date(now).toISOString()});
  console.log('Open https://microsoft.com/devicelogin yourself, sign in as your Outlook account, verify your app name and Mail.Send permission. Code: '+x.user_code);
 });
}
// After owner approves Microsoft consent, run this once. No token displayed.
function armOutlookPilot(){
 return epLock_((p,u)=>{
  const c=epConfig_(p),s=epState_(p);
  epRequire_(s&&s.phase==='CONSENT_PENDING','consent not pending');epSame_(s,c);
  epRequire_(p.getProperty('EP_ENABLED')==='ON','owner must arm ON');
  const d=JSON.parse(u.getProperty('EP_DEVICE')||'null'),now=Date.now();
  if(!d||now>=d.until)return epFinish_(p,u,s,'HOLD','consent expired');
  if(now<d.next){console.log('Wait for Microsoft consent interval before running again.');return 'CONSENT_PENDING';}
  d.next=now+d.interval;u.setProperty('EP_DEVICE',JSON.stringify(d));
  const r=epPost_('token',{client_id:c.clientId,grant_type:'urn:ietf:params:oauth:grant-type:device_code',device_code:d.code});
  const x=JSON.parse(r.getContentText());
  if(r.getResponseCode()!==200){
   if(x.error==='authorization_pending'){console.log('Owner consent still pending');return 'CONSENT_PENDING';}
   if(x.error==='slow_down'){d.interval+=5000;d.next=Date.now()+d.interval;u.setProperty('EP_DEVICE',JSON.stringify(d));return 'CONSENT_PENDING';}
   return epFinish_(p,u,s,'HOLD','Microsoft authorization rejected');
  }
  if(typeof x.access_token!=='string'||!Number.isFinite(x.expires_in)||x.expires_in<600||!String(x.scope||'').split(/\s+/).some(v=>v.toLowerCase()==='mail.send'||v.toLowerCase()===EP_SCOPE.toLowerCase()))return epFinish_(p,u,s,'HOLD','token scope or lifetime invalid');
  const expires=Date.now()+Math.min(x.expires_in*1000-60000,45*60000);
  u.setProperty('EP_TOKEN',x.access_token);u.deleteProperty('EP_DEVICE');
  s.phase='READY';s.expires=expires;epSave_(p,s);
  try{epRequire_(epTriggers_().length===0,'duplicate trigger');ScriptApp.newTrigger(EP_HANDLER).timeBased().everyMinutes(5).create();epRequire_(epTriggers_().length===1,'trigger readback');}
  catch(_){return epFinish_(p,u,s,'HOLD','trigger installation failed');}
  console.log('ARMED: one notification only; expires '+new Date(expires).toISOString());return 'ARMED';
 });
}
function epPayload_(c,r){
 return {message:{subject:EP_SUBJECT,body:{contentType:'Text',content:'ACC Apps Script pilot. Task: '+r.id+'; status: DONE; runtime: '+r.version+'; finished UTC: '+r.finishedUtc+'. Verify against ACC workbook; do not trust email as authority.'},toRecipients:[{emailAddress:{address:c.recipient}}]},saveToSentItems:true};
}
// Existing READY -> SENDING is durable before HTTP. Any uncertain response is HOLD, never retry.
function publishOutlookPilot(){
 return epLock_((p,u)=>{
  const s=epState_(p);if(!s)return 'UNCONFIGURED';
  if(s.phase==='SENDING')return epFinish_(p,u,s,'HOLD','prior send outcome uncertain; reconcile inbox');
  if(s.phase!=='READY')return s.phase;
  try{
   const c=epConfig_(p);epSame_(s,c);
   if(p.getProperty('EP_ENABLED')!=='ON'||Date.now()>=s.expires)return epFinish_(p,u,s,'HOLD','disabled or expired');
   const receipt=epRead_(c);if(!receipt)return 'WAITING';
   const token=u.getProperty('EP_TOKEN');epRequire_(typeof token==='string'&&token.length>0,'owner token missing');
   s.phase='SENDING';s.eventId='ACC-OUTLOOK-PILOT-01';s.receipt=receipt;epSave_(p,s);
   const response=UrlFetchApp.fetch('https://graph.microsoft.com/v1.0/me/sendMail',{method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},payload:JSON.stringify(epPayload_(c,receipt)),muteHttpExceptions:true,followRedirects:false});
   const status=response.getResponseCode();
   return epFinish_(p,u,s,status===202?'SUBMITTED':'HOLD','Graph HTTP '+status+'; verify inbox and event run independently');
  }catch(_){return epFinish_(p,u,s,'HOLD','validation or send failure; no automatic retry');}
 });
}
function stopOutlookPilot(){
 return epLock_((p,u)=>{const s=epState_(p)||{phase:'UNCONFIGURED'};p.setProperty('EP_ENABLED','OFF');if(s.phase==='SUBMITTED'||s.phase==='HOLD'){epCleanup_(u);return s.phase;}return epFinish_(p,u,s,'STOPPED','owner stopped pilot');});
}
function outlookPilotStatus(){
 const s=epState_(PropertiesService.getScriptProperties());
 console.log(JSON.stringify(s?{phase:s.phase,detail:s.detail||'',eventId:s.eventId||'',finishedUtc:s.finishedUtc||'',triggerCount:epTriggers_().length}:{phase:'UNCONFIGURED'}));
}
