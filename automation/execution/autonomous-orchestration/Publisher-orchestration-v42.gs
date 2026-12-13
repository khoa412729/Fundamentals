/** STAGING ONLY — V4.2 finite read-only cross-event review. */
function durableReview(io){
 const need=(x,m)=>{if(!x)throw Error(m)};
 const wf="ACC-V4-20261213-03",protocol="ORCH-V42",actions=["ACC_HEALTH","ZENNY_RESOURCES","POCO_RESOURCES"];
 const task=i=>wf+"-N"+(i+1),event=i=>wf+"-E"+(i+1);
 const marker=i=>`ACC-ORCHESTRATION-V42\nWORKFLOW=${wf}\nEVENT_ID=${event(i)}\nSEQUENCE=${i+1}\nTASK_ID=${task(i)}\nACTION=${actions[i]}`;
 const copy=x=>JSON.parse(JSON.stringify(x));
 function save(s){const raw=JSON.stringify(s);need(raw.length<=8500&&/^[\x00-\x7F]*$/.test(raw),"STATE_SIZE");io.save(raw);need(io.load()===raw,"PERSIST_READBACK");return s}
 const time=x=>Number.isSafeInteger(x)&&x>=0;
 const fresh=(s,now)=>time(now)&&now>=s.created&&now<s.expires;
 function getTask(){
  const rows=io.rows().filter(r=>r[0]===task(0));need(rows.length<=1,"DUPLICATE_ACC_TASK");if(!rows.length)return null;need(rows[0][1]==="SYSTEM_HEALTH","ACC_COMMAND_MISMATCH");return rows[0]
 }
 function receipt(row,s,now){
  need(row&&row[2]==="DONE"&&typeof row[3]==="string"&&typeof row[4]==="string","ACC_RECEIPT");
  const v=JSON.parse(row[3]),t=Date.parse(row[4]);
  need(time(t)&&t>=s.dispatchAt&&t<=now&&v.runtimeVersion==="1.1.6"&&v.workerTriggers===1&&v.maxBatch===20&&Date.parse(v.checkedAtUtc)===t&&v.queue&&Number.isSafeInteger(v.queue.pending)&&v.queue.pending>=0,"ACC_RECEIPT");
  return {result:row[3],processedUtc:row[4]};
 }
 function metrics(i,value){
  if(i===0){need(value==="ACC_OK","ACK_VALUE");return null}
  const name=i===1?"ZENNY":"POCO";
  const m=new RegExp("^V42-"+name+"\\|MEM_KIB=([0-9]{1,12})\\|DISK_KIB=([0-9]{1,12})$").exec(value);
  need(m,"ACK_VALUE");const mem=Number(m[1]),disk=Number(m[2]);
  need(Number.isSafeInteger(mem)&&Number.isSafeInteger(disk)&&mem>0&&disk>=0,"ACK_VALUE");
  return {device:name,memKiB:mem,diskKiB:disk,metric:i===1?"Windows FreePhysicalMemory":"Linux MemAvailable",evidence:"CALLBACK_ASSERTION",ready:mem>=1048576&&disk>=2097152}
 }
 function init(now,expires,priorMarker){
  need(time(now)&&time(expires)&&expires>now&&expires-now<=7200000,"DEADLINE");
  need(!io.load()&&!getTask()&&!io.acks().some(a=>a[0]===wf),"NOT_FRESH");
  return save({workflow:wf,created:now,expires,phase:"ACTIVE",reason:"",revision:0,index:0,priorMarker,dispatch:"NONE",active:null,acc:null,accepted:[],invalidAckCount:0,observations:[],recommendation:null})
 }
 function tick(now){
  const raw=io.load();if(!raw)return "UNCONFIGURED";const s=JSON.parse(raw);if(s.phase!=="ACTIVE")return s.phase;
  const commit=()=>{s.revision++;save(s)};
  const hold=reason=>{s.phase="HOLD";s.reason=reason;commit();return "HOLD"};
  try{
   if(!io.enabled())return hold("OWNER_STOP");
   if(!fresh(s,now))return hold("EXPIRED");
   const rows=io.acks().filter(a=>a[0]===wf);
   let current=null,invalid=0;
   for(const a of rows){
    if(!(a.length===8&&typeof a[1]==="string"&&/^[1-3]$/.test(String(a[2]))&&typeof a[3]==="string"&&a[4]==="ACCEPT"&&typeof a[5]==="string"&&a[6]===""&&a[7]===protocol)){invalid++;continue}
    const n=Number(a[2])-1,v=[wf,a[1],String(a[2]),a[3],a[4],a[5],"",protocol];
    if(a[1]!==event(n)||a[3]!==task(n))return hold("ACK_ID_MISMATCH");
    try{metrics(n,a[5])}catch(_){invalid++;continue}
    if(n<s.index){const accepted=s.accepted[n];if(!accepted||JSON.stringify(accepted)!==JSON.stringify(v))return hold("ACK_HISTORY_CONFLICT");continue}
    if(n!==s.index||!s.active||s.active.attempts===0)return hold("ACK_WRONG_EVENT");
    if(current&&JSON.stringify(current)!==JSON.stringify(v))return hold("ACK_CONFLICT");
    current=v;
   }
   if(invalid!==s.invalidAckCount){s.invalidAckCount=invalid;commit()}
   if(s.index===0&&!s.active){
    if(s.dispatch==="NONE"){
     need(!getTask(),"TASK_EXISTS");s.dispatch="INTENT";s.dispatchAt=now;commit();
     try{io.append(task(0),"SYSTEM_HEALTH")}catch(_){}
     if(!getTask())return hold("DISPATCH_UNCERTAIN_NO_ROW");
     s.dispatch="CONFIRMED";commit();return "DISPATCHED";
    }
    const row=getTask();if(!row)return hold("DISPATCH_UNCERTAIN_NO_ROW");
    if(s.dispatch==="INTENT"){s.dispatch="CONFIRMED";commit()}
    if(["PENDING","RUNNING"].includes(row[2]))return "WAIT_ACC";
    s.acc=receipt(row,s,now);
   }
   if(!s.active){s.active={attempts:0,nextAt:now,settleAttempts:0};commit()}
   if(current){
    if(s.index===0){const actual=receipt(getTask(),s,now);need(JSON.stringify(actual)===JSON.stringify(s.acc),"ACC_RECEIPT_CHANGED")}
    const m=metrics(s.index,current[5]);
    if(s.active.settleAttempts>=3)return hold("SETTLE_LIMIT");
    s.active.settleAttempts++;commit();
    try{io.settle(marker(s.index))}catch(e){if(["PR_IDENTITY","MARKER_MISMATCH","EXPIRED"].includes(e.message))return hold(e.message);return "WAIT_SETTLE"}
    s.accepted.push(current);if(m)s.observations.push(m);
    s.priorMarker=marker(s.index);s.index++;s.active=null;
    if(s.index===actions.length){
     need(JSON.stringify(receipt(getTask(),s,now))===JSON.stringify(s.acc),"ACC_RECEIPT_CHANGED");
     const z=s.observations.find(x=>x.device==="ZENNY"),p=s.observations.find(x=>x.device==="POCO");
     need(z&&p,"MISSING_OBSERVATION");s.recommendation=z.ready?"ZENNY":p.ready?"POCO":"NONE";s.phase="DONE";commit();return "DONE";
    }
    commit();return "ACK_ACCEPTED";
   }
   if(now<s.active.nextAt)return "WAIT_ACK";
   if(s.active.attempts>=3)return hold("DLQ_ACK_TIMEOUT");
   s.active.attempts++;s.active.nextAt=now+s.active.attempts*600000;commit();
   try{io.publish(marker(s.index),s.priorMarker)}catch(e){if(["PR_IDENTITY","MARKER_MISMATCH","EXPIRED"].includes(e.message))return hold(e.message);return "PUBLISH_UNCERTAIN"}
   return "PUBLISHED";
  }catch(e){const code=String(e.message);if(["STATE_SIZE","PERSIST_READBACK"].includes(code))throw e;return hold(/^[A-Z_]{1,64}$/.test(code)?code:"PROVIDER_OR_VALIDATION_FAILURE")}
 }
 return {init,tick,marker,wf,task,event};
}
const AO_WB='1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const AO_PR='https://api.github.com/repos/khoa412729/Fundamentals/pulls/10';
const AO_HEADER=['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'];
const AO_WORKFLOW='ACC-V4-20261213-03';
const AO_ACK_HEADER=['Workflow ID','Event ID','Sequence','Task ID','Decision','Next node','Processed UTC','Protocol'];
const AO_PRIOR='ACC-ORCHESTRATION-V4-REVIEW\nWORKFLOW=ACC-V4-20261213-02\nEVENT_ID=ACC-V4-20261213-02-E1';
function aoNeed(x,m){if(!x)throw Error(m)}
function aoLock(fn){const l=LockService.getScriptLock();aoNeed(l.tryLock(1000),'BUSY');try{return fn()}finally{l.releaseLock()}}
function aoTriggers(){return ScriptApp.getProjectTriggers().filter(t=>t.getHandlerFunction()==='autonomousOrchestrationTick')}
function aoRead(range,header){const rows=Sheets.Spreadsheets.Values.get(AO_WB,range,{valueRenderOption:'UNFORMATTED_VALUE'}).values||[];aoNeed(JSON.stringify(rows[0])===JSON.stringify(header),'SHEET_SCHEMA');return rows.slice(1)}
function aoPR(method,payload){if(method==='patch')aoDeadline();const token=PropertiesService.getUserProperties().getProperty('AO_TOKEN');aoNeed(!!token,'TOKEN_MISSING');const o={method,headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},muteHttpExceptions:true,followRedirects:false};if(payload){o.contentType='application/json';o.payload=JSON.stringify(payload)}const resp=UrlFetchApp.fetch(AO_PR,o);aoNeed(resp.getResponseCode()===200,'GITHUB_HTTP');const p=JSON.parse(resp.getContentText());aoNeed(p.number===10&&p.title==='[ACC-EVENT-TEST-02]'&&p.draft===true&&p.merged===false&&p.head.ref==='acc-github-publisher-pilot'&&p.head.repo.full_name==='khoa412729/Fundamentals'&&p.base.ref==='main'&&p.base.repo.full_name==='khoa412729/Fundamentals','PR_IDENTITY');return p}
function aoPublish(marker,prior){let p=aoPR('get');aoNeed(p.body===marker||p.body===prior,'MARKER_MISMATCH');if(p.body===prior){aoNeed(p.state==='open','MARKER_MISMATCH');p=aoPR('patch',{body:marker});aoNeed(p.body===marker&&p.state==='open','MARKER_MISMATCH')}if(p.state==='closed'){p=aoPR('patch',{state:'open'});aoNeed(p.state==='open'&&p.body===marker,'MARKER_MISMATCH')}p=aoPR('patch',{state:'closed'});aoNeed(p.state==='closed'&&p.body===marker,'MARKER_MISMATCH');p=aoPR('patch',{state:'open'});aoNeed(p.state==='open'&&p.body===marker,'MARKER_MISMATCH')}
function aoSettle(marker){let p=aoPR('get');aoNeed(p.body===marker,'MARKER_MISMATCH');if(p.state==='closed')p=aoPR('patch',{state:'open'});aoNeed(p.state==='open'&&p.body===marker,'MARKER_MISMATCH')}

function aoDeadline(){const p=PropertiesService.getScriptProperties();const d=Date.parse(p.getProperty('AO_DEADLINE_UTC')||'');aoNeed(p.getProperty('AO_ENABLED')==='ON'&&Number.isFinite(d)&&Date.now()<d,'EXPIRED')}
function aoIO(){const p=PropertiesService.getScriptProperties();return {load:()=>p.getProperty('AO_STATE_V42'),save:raw=>p.setProperty('AO_STATE_V42',raw),enabled:()=>p.getProperty('AO_ENABLED')==='ON',rows:()=>aoRead('Commands!A1:G1000',AO_HEADER),acks:()=>aoRead('OrchestrationAck!A1:H500',AO_ACK_HEADER).map(r=>Array.from({length:8},(_,i)=>r[i]===undefined?'':r[i])),append:(id,c)=>{aoDeadline();aoNeed(id===AO_WORKFLOW+'-N1'&&c==='SYSTEM_HEALTH','COMMAND_SCOPE');aoNeed(aoRead('Commands!A1:G1000',AO_HEADER).length<995,'QUEUE_FULL');Sheets.Spreadsheets.Values.append({values:[[id,c,'PENDING']]},AO_WB,'Commands!A1:G1000',{valueInputOption:'RAW',insertDataOption:'OVERWRITE'})},publish:aoPublish,settle:aoSettle}}
function aoCleanup(){const p=PropertiesService.getScriptProperties();p.setProperty('AO_ENABLED','OFF');PropertiesService.getUserProperties().deleteProperty('AO_TOKEN');p.deleteProperty('AO_TOKEN');p.deleteProperty('AO_DEADLINE_UTC');aoTriggers().forEach(t=>ScriptApp.deleteTrigger(t))}
function autonomousOrchestrationTick(){return aoLock(()=>{const result=durableReview(aoIO()).tick(Date.now());if(['DONE','HOLD'].includes(result))aoCleanup();console.log(result);return result})}
function stopAutonomousOrchestration(){return aoLock(()=>{PropertiesService.getScriptProperties().setProperty('AO_ENABLED','OFF');try{durableReview(aoIO()).tick(Date.now())}finally{aoCleanup()}return 'STOPPED'})}
function autonomousOrchestrationStatus(){const p=PropertiesService.getScriptProperties(),u=PropertiesService.getUserProperties(),s=JSON.parse(p.getProperty('AO_STATE_V42')||'null');console.log(JSON.stringify({phase:s?s.phase:'UNCONFIGURED',reason:s?s.reason:'',revision:s?s.revision:null,triggerCount:aoTriggers().length,accepted:s?s.accepted.length:0,invalidAckCount:s?s.invalidAckCount:0,observations:s?s.observations:[],recommendation:s?s.recommendation:null,tokenKeyPresent:p.getKeys().includes('AO_TOKEN')||u.getKeys().includes('AO_TOKEN'),enabled:p.getProperty('AO_ENABLED')==='ON'}))}
function preflightAutonomousOrchestration(){return aoLock(()=>{const p=PropertiesService.getScriptProperties(),u=PropertiesService.getUserProperties(),pk=p.getKeys(),uk=u.getKeys(),prior=JSON.parse(p.getProperty('AO_STATE_V3')||'null'),io=aoIO();const status={triggerCount:ScriptApp.getProjectTriggers().length,legacyPhase:prior?prior.phase:'MISSING',legacyAccepted:prior?prior.decisions.length:0,tokenKeyPresent:pk.includes('AO_TOKEN')||uk.includes('AO_TOKEN')||pk.includes('RP_TOKEN')||uk.includes('RP_TOKEN'),stateExists:!!io.load(),queueRead:false,ackRead:false,ackWrite:false};
try{aoNeed(status.triggerCount===0&&status.legacyPhase==='DONE'&&status.legacyAccepted===3&&!status.tokenKeyPresent&&!status.stateExists&&!io.enabled(),'NOT_FRESH');const rows=io.rows();aoNeed(rows.length<995&&!rows.some(r=>String(r[0]).startsWith(AO_WORKFLOW+'-')),'QUEUE_PREFLIGHT');status.queueRead=true;const ack=io.acks();aoNeed(ack.length<490&&!ack.some(r=>r[0]===AO_WORKFLOW),'ACK_PREFLIGHT');aoNeed(ack.filter(r=>JSON.stringify(r)===JSON.stringify(['ACC-V4-20261213-02','ACC-V4-20261213-02-E1','1','ACC-V4-20261213-02-REVIEW','ACCEPT','FINISH','','ORCH-V4-REVIEW'])).length===1,'V41_ACK_MISSING');status.ackRead=true;Sheets.Spreadsheets.Values.update({values:[['Protocol']]},AO_WB,'OrchestrationAck!H1',{valueInputOption:'RAW'});aoNeed(JSON.stringify(io.acks())===JSON.stringify(ack),'ACK_READBACK');status.ackWrite=true;status.result='PASS'}catch(e){status.result='HOLD';status.reason=/^[A-Z_]{1,64}$/.test(e.message)?e.message:'PROVIDER_OR_VALIDATION_FAILURE'}console.log(JSON.stringify(status));return status})}
function armAutonomousOrchestration(){return aoLock(()=>{const p=PropertiesService.getScriptProperties(),u=PropertiesService.getUserProperties(),io=aoIO(),prior=JSON.parse(p.getProperty('AO_STATE_V3')||'null');aoNeed(io.enabled()&&!io.load()&&ScriptApp.getProjectTriggers().length===0&&prior&&prior.phase==='DONE'&&prior.decisions.length===3,'NOT_FRESH');const deadline=Date.parse(p.getProperty('AO_DEADLINE_UTC')||''),now=Date.now();aoNeed(Number.isFinite(deadline)&&deadline>now&&deadline-now<=7200000,'DEADLINE');const enrolled=p.getProperty('AO_TOKEN');aoNeed(!!enrolled&&!u.getProperty('AO_TOKEN'),'TOKEN_ENROLLMENT');u.setProperty('AO_TOKEN',enrolled);p.deleteProperty('AO_TOKEN');try{const pr=aoPR('get');aoNeed(pr.state==='open'&&pr.body===AO_PRIOR,'MARKER_MISMATCH');durableReview(io).init(now,deadline,AO_PRIOR);ScriptApp.newTrigger('autonomousOrchestrationTick').timeBased().everyMinutes(5).create();aoNeed(aoTriggers().length===1,'TRIGGER_COUNT');console.log('ARMED '+AO_WORKFLOW);return 'ARMED'}catch(e){aoCleanup();throw Error('ARM_FAILED')}})}
