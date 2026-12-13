/** Finite reusable PR transport pilot, separate from production. No merge, no code writes.
 * Arm after enrolling owner token and explicit fresh task IDs. At most two events; expires after 2h.
 */
const RP_REPO='khoa412729/Fundamentals', RP_PR=10, RP_HEAD='acc-github-publisher-pilot';
const RP_TITLE='[ACC-EVENT-TEST-02]', RP_WORKBOOK='1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const RP_HANDLER='reusablePublisherTick', RP_IDS=['CHATGPT-ACC-CHAIN-20261213-A','CHATGPT-ACC-CHAIN-20261213-B'];
const RP_COMMANDS=['SYSTEM_HEALTH','PING'];
function rpNeed(ok,reason){if(!ok)throw Error(reason);}
function rpLock(fn){const l=LockService.getScriptLock();rpNeed(l.tryLock(1000),'BUSY');try{return fn(PropertiesService.getScriptProperties(),PropertiesService.getUserProperties());}finally{l.releaseLock();}}
function rpSave(p,s){p.setProperty('RP_STATE',JSON.stringify(s));}
function rpState(p){return JSON.parse(p.getProperty('RP_STATE')||'null');}
function rpTriggers(){return ScriptApp.getProjectTriggers().filter(t=>t.getHandlerFunction()===RP_HANDLER);}
function rpFinish(p,u,s,status,reason){
 s.phase=status;s.reason=reason;s.finishedUtc=new Date().toISOString();rpSave(p,s);
 p.setProperty('RP_ENABLED','OFF');p.deleteProperty('RP_TOKEN');u.deleteProperty('RP_TOKEN');
 try{rpTriggers().forEach(t=>ScriptApp.deleteTrigger(t));}catch(_){console.log('Trigger cleanup needs review');}
 console.log(status+' '+reason);return status;
}
function rpRead(){
 const r=UrlFetchApp.fetch('https://sheets.googleapis.com/v4/spreadsheets/'+RP_WORKBOOK+'/values/Commands!A1%3AG1000?valueRenderOption=UNFORMATTED_VALUE',{headers:{Authorization:'Bearer '+ScriptApp.getOAuthToken()},muteHttpExceptions:true,followRedirects:false});
 rpNeed(r.getResponseCode()===200,'SHEETS_HTTP_'+r.getResponseCode());
 const rows=JSON.parse(r.getContentText()).values;
 rpNeed(Array.isArray(rows)&&rows.length<=1000&&JSON.stringify(rows[0])===JSON.stringify(['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON']),'QUEUE_SHAPE');
 return rows.slice(1);
}
function rpReceipt(rows,idx,created,now){
 const hits=rows.filter(r=>r[0]===RP_IDS[idx]);rpNeed(hits.length<=1,'DUPLICATE_ID');
 if(!hits.length)return null;
 const r=hits[0];rpNeed(r[1]===RP_COMMANDS[idx],'WRONG_COMMAND');
 if(r[2]==='PENDING')return null;
 rpNeed(r[2]==='DONE'&&typeof r[4]==='string','NOT_DONE');
 const t=Date.parse(r[4]);rpNeed(Number.isFinite(t)&&t>=created&&t<=now,'STALE_RECEIPT');
 if(idx===0){const o=JSON.parse(r[3]);rpNeed(o.runtimeVersion==='1.1.6'&&o.workerTriggers===1&&o.maxBatch===20&&o.checkedAtUtc===r[4],'HEALTH_MISMATCH');}
 else rpNeed(r[3]==='PONG','PING_MISMATCH');
 return {id:r[0],command:r[1],finishedUtc:r[4]};
}
function rpFetch(token,method,payload){
 const o={method,headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},muteHttpExceptions:true,followRedirects:false};
 if(payload){o.contentType='application/json';o.payload=JSON.stringify(payload);}
 const r=UrlFetchApp.fetch('https://api.github.com/repos/'+RP_REPO+'/pulls/'+RP_PR,o);
 rpNeed(r.getResponseCode()===200,'GITHUB_HTTP_'+r.getResponseCode());
 const x=JSON.parse(r.getContentText());
 rpNeed(x.number===RP_PR&&x.title===RP_TITLE&&x.draft===true&&x.merged===false&&x.head.ref===RP_HEAD&&x.base.ref==='main','PR_IDENTITY');
 return x;
}
function armReusablePublisher(){
 return rpLock((p,u)=>{
  rpNeed(p.getProperty('RP_ENABLED')==='ON'&&!rpState(p)&&rpTriggers().length===0,'NOT_FRESH');
  const token=p.getProperty('RP_TOKEN');rpNeed(typeof token==='string'&&/^github_pat_[A-Za-z0-9_]{20,300}$/.test(token),'TOKEN_MISSING');
  const rows=rpRead();rpNeed(!rows.some(r=>RP_IDS.includes(r[0])),'PILOT_IDS_ALREADY_PRESENT');
  const pr=rpFetch(token,'get');rpNeed(pr.state==='open','PR_NOT_OPEN');
  const s={phase:'READY',created:Date.now(),expires:Date.now()+2*3600000,index:0,events:[]};
  u.setProperty('RP_TOKEN',token);p.deleteProperty('RP_TOKEN');rpSave(p,s);
  try{ScriptApp.newTrigger(RP_HANDLER).timeBased().everyMinutes(5).create();rpNeed(rpTriggers().length===1,'TRIGGER_COUNT');}
  catch(_){return rpFinish(p,u,s,'HOLD','TRIGGER_INSTALL_FAILED');}
  console.log('ARMED reusable pilot; two exact tasks only');return 'ARMED';
 });
}
function reusablePublisherTick(){
 return rpLock((p,u)=>{
  const s=rpState(p);if(!s)return 'UNCONFIGURED';
  if(s.phase==='SENDING')return rpFinish(p,u,s,'HOLD','UNCERTAIN_PRIOR_EVENT');
  if(s.phase!=='READY')return s.phase;
  try{
   rpNeed(p.getProperty('RP_ENABLED')==='ON'&&Date.now()<s.expires,'DISABLED_OR_EXPIRED');
   rpNeed(Number.isInteger(s.index)&&s.index>=0&&s.index<RP_IDS.length&&s.events.length===s.index,'STATE_SHAPE');
   const rows=rpRead(),receipt=rpReceipt(rows,s.index,s.created,Date.now());
   if(!receipt)return 'WAITING';
   if(s.index===1)rpNeed(Date.parse(receipt.finishedUtc)>=Date.parse(s.events[0].finishedUtc),'ORDER');
   const token=u.getProperty('RP_TOKEN');rpNeed(typeof token==='string'&&/^github_pat_[A-Za-z0-9_]{20,300}$/.test(token),'TOKEN_MISSING');
   const pr=rpFetch(token,'get');rpNeed(pr.state==='open','PR_NOT_OPEN');
   s.phase='SENDING';rpSave(p,s);
   // Marker is fixed and contains no user content. Body is installed before either state event.
   const body='ACC reusable transport pilot. No merge or deployment requested.\n\nEVENT_ID='+receipt.id+'\nSTAGE='+String(s.index+1);
   const edit=rpFetch(token,'patch',{body});rpNeed(edit.state==='open'&&edit.body===body,'MARKER_READBACK');
   const closed=rpFetch(token,'patch',{state:'closed'});rpNeed(closed.state==='closed','CLOSE_FAILED');
   const opened=rpFetch(token,'patch',{state:'open'});rpNeed(opened.state==='open','REOPEN_FAILED');
   s.events.push(receipt);s.index++;
   if(s.index===RP_IDS.length)return rpFinish(p,u,s,'SUBMITTED','TWO_EVENTS_SENT');
   s.phase='READY';rpSave(p,s);console.log('EVENT_SENT stage '+s.index);return 'EVENT_SENT';
  }catch(_){return rpFinish(p,u,s,'HOLD','VALIDATION_OR_TRANSPORT_FAILURE');}
 });
}
function stopReusablePublisher(){return rpLock((p,u)=>rpFinish(p,u,rpState(p)||{},'STOPPED','OWNER_STOP'));}
function reusablePublisherStatus(){const s=rpState(PropertiesService.getScriptProperties());console.log(JSON.stringify(s?{phase:s.phase,index:s.index,events:s.events,reason:s.reason||'',triggerCount:rpTriggers().length}:{phase:'UNCONFIGURED',triggerCount:rpTriggers().length}));}
