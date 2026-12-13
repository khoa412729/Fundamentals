const orchestrationCore = function orchestrationCore(){
 const copy=x=>JSON.parse(JSON.stringify(x)), need=(x,m)=>{if(!x)throw Error(m)}, id=x=>typeof x==="string"&&/^[A-Z0-9][A-Z0-9_-]{0,63}$/.test(x);
 const validTime=x=>Number.isSafeInteger(x)&&x>=0;
 const commands=["SYSTEM_HEALTH","PING"];
 function init(spec,now){
  need(validTime(now)&&id(spec.id)&&Number.isSafeInteger(spec.expires)&&spec.expires>now&&spec.expires-now<=7200000,"BAD_SCOPE");
  need(Array.isArray(spec.nodes)&&spec.nodes.length>0&&spec.nodes.length<=8,"BUDGET");
  const nodes=spec.nodes.map(n=>{need(id(n.id)&&commands.includes(n.command)&&Array.isArray(n.deps)&&new Set(n.deps).size===n.deps.length,"NODE");return {id:n.id,command:n.command,deps:copy(n.deps),status:"WAITING"}});
  need(new Set(nodes.map(n=>n.id)).size===nodes.length,"DUPLICATE_NODE");
  const done=new Set();for(let i=0;i<nodes.length;i++)for(const n of nodes)if(n.deps.every(d=>done.has(d)))done.add(n.id);
  need(done.size===nodes.length,"CYCLE_OR_UNKNOWN_DEP");
  return {id:spec.id,created:now,expires:spec.expires,revision:0,status:"ACTIVE",nodes,seq:0,events:[],active:null,audit:[]};
 }
 function reduce(state,op,now){
  need(validTime(now)&&now>=state.created,"TIME");
  const s=copy(state); const finish=(code)=>{s.revision++;s.audit.push({at:now,code});return s};
  const hold=reason=>{s.status="HOLD";s.reason=reason;return finish(reason)};
  need(op.expectedRevision===s.revision,"STALE_REVISION");
  if(s.status!=="ACTIVE")return s;
  if(op.type==="STOP")return hold("OWNER_STOP");
  if(now>=s.expires)return hold("EXPIRED");
  const n=s.nodes.find(x=>x.id===op.nodeId);
  const ready=x=>x.status==="WAITING"&&x.deps.every(d=>s.nodes.some(y=>y.id===d&&y.status==="DONE"));
  if(op.type==="DISPATCH"){
   need(!s.active&&!s.nodes.some(x=>x.status==="DISPATCHED")&&n&&ready(n),"NOT_READY");
   n.status="DISPATCHED";n.taskId=s.id+"-"+n.id;n.dispatchedAt=now;return finish("DISPATCH_INTENT");
  }
  if(op.type==="RESULT"){
   need(n&&n.status==="DISPATCHED"&&!s.active&&op.taskId===n.taskId,"UNEXPECTED_RESULT");
   need(op.receipt&&op.receipt.command===n.command&&op.receipt.status==="DONE"&&validTime(op.receipt.processed)&&op.receipt.processed>=n.dispatchedAt&&op.receipt.processed<=now,"INVALID_RECEIPT");
   const value=op.receipt.value;need(n.command==="PING"?value==="PONG":value&&value.runtimeVersion==="1.1.6"&&value.workerTriggers===1&&value.maxBatch===20&&Date.parse(value.checkedAtUtc)===op.receipt.processed,"INVALID_VALUE");
   n.status="AWAITING_ACK";s.seq++;s.active={eventId:s.id+"-E"+s.seq,sequence:s.seq,correlationId:s.id,nodeId:n.id,taskId:n.taskId,attempt:0,nextAt:now,phase:"READY",processed:op.receipt.processed};return finish("OUTBOX_READY");
  }
  if(op.type==="RESERVE"){
   const e=s.active;need(e&&op.eventId===e.eventId&&now>=e.nextAt,"NOT_DUE");
   if(e.attempt>=3)return hold("DLQ_ACK_TIMEOUT");
   e.attempt++;e.phase="AWAITING_ACK";e.nextAt=now+600000*e.attempt;return finish("PUBLISH_INTENT");
  }
  if(op.type==="ACK"){
   if(s.events.some(e=>e.eventId===op.eventId&&e.sequence===op.sequence&&e.correlationId===op.correlationId&&e.taskId===op.taskId))return s;
   const e=s.active;need(e&&e.phase==="AWAITING_ACK"&&op.eventId===e.eventId&&op.sequence===e.sequence&&op.correlationId===e.correlationId&&op.taskId===e.taskId,"ACK_MISMATCH");
   need(op.decision==="ACCEPT"||op.decision==="HOLD","DECISION");
   if(op.decision==="HOLD")return hold("SEMANTIC_HOLD");
   s.nodes.find(x=>x.id===e.nodeId).status="DONE";s.events.push({...e,ackedAt:now});s.active=null;
   if(s.nodes.every(x=>x.status==="DONE"))s.status="DONE";
   return finish("ACK_ACCEPTED");
  }
  throw Error("UNKNOWN_OPERATION");
 }
 return {init,reduce};
};

function adaptiveCore(base){
 const need=(ok,m)=>{if(!ok)throw Error(m)},copy=x=>JSON.parse(JSON.stringify(x));
 function init(spec,now){
  need(spec&&Object.keys(spec).sort().join(",")==="expires,id,objective,policy","MANIFEST_FIELDS");
  need(/^ACC-ORCH-[A-Z0-9-]{1,32}$/.test(spec.id)&&spec.objective==="VERIFY_ACC","OBJECTIVE");
  const p=spec.policy;
  need(p&&Object.keys(p).sort().join(",")==="maxPings,minPings,pendingThreshold,taskBudget","POLICY_FIELDS");
  need(Number.isInteger(p.minPings)&&p.minPings===1&&p.maxPings===2&&p.taskBudget===4&&Number.isInteger(p.pendingThreshold)&&p.pendingThreshold>=0&&p.pendingThreshold<=20,"POLICY");
  const s=base.init({id:spec.id,expires:spec.expires,nodes:[{id:"N1",command:"SYSTEM_HEALTH",deps:[]}]},now);
  s.policy=copy(p);s.objective=spec.objective;s.requiredPings=null;return s;
 }
 function choices(state,receipt){
  const n=state.nodes.find(n=>state.active&&n.id===state.active.nodeId);
  need(n&&receipt&&receipt.command===n.command,"CURRENT_RECEIPT");
  if(n.id==="N1"){
   const v=receipt.value;need(v&&v.queue&&Number.isSafeInteger(v.queue.pending)&&v.queue.pending>=0,"QUEUE_METRIC");
   return ["PING"];
  }
  if(n.command==="SYSTEM_HEALTH")return ["FINISH"];
  need(n.command==="PING"&&Number.isInteger(state.requiredPings),"PLAN_STATE");
  const count=state.nodes.filter(x=>x.command==="PING"&&(x.status==="DONE"||x.id===n.id)).length;
  const list=[];
  if(count<state.policy.maxPings&&state.nodes.length+1<state.policy.taskBudget)list.push("PING");
  if(count>=state.requiredPings&&state.nodes.length<state.policy.taskBudget)list.push("SYSTEM_HEALTH");
  need(list.length>0,"PLAN_BUDGET");return list;
 }
 function reduce(state,op,now){
  if(op.type!=="ACK"||state.status!=="ACTIVE"||now>=state.expires||op.decision!=="ACCEPT"||state.events.some(e=>e.eventId===op.eventId))return base.reduce(state,op,now);
  const s=copy(state);
  need(op.expectedRevision===s.revision,"STALE_REVISION");
  const n=s.nodes.find(x=>s.active&&x.id===s.active.nodeId);
  need(n&&s.active.phase==="AWAITING_ACK"&&op.eventId===s.active.eventId&&op.sequence===s.active.sequence&&op.correlationId===s.id&&op.taskId===n.taskId,"ACK_MISMATCH");
  need(choices(s,op.receipt).includes(op.nextAction),"POLICY_DECISION");
  if(n.id==="N1")s.requiredPings=op.receipt.value.queue.pending>s.policy.pendingThreshold?s.policy.maxPings:s.policy.minPings;
  if(op.nextAction!=="FINISH"){
   need(s.nodes.length<s.policy.taskBudget,"PLAN_BUDGET");
   s.nodes.push({id:"N"+(s.nodes.length+1),command:op.nextAction,deps:[n.id],status:"WAITING"});
  }
  return base.reduce(s,op,now);
 }
 return {init,reduce,choices};
}
function makeAdapter(core,io){
 const clone=x=>JSON.parse(JSON.stringify(x)), need=(x,m)=>{if(!x)throw Error(m)}, ready=(s,n)=>n.status==="WAITING"&&n.deps.every(d=>s.nodes.some(v=>v.id===d&&v.status==="DONE"));
 const marker=e=>`ACC-ORCHESTRATION-V3\nWORKFLOW=${e.correlationId}\nEVENT_ID=${e.eventId}\nSEQUENCE=${e.sequence}\nTASK_ID=${e.taskId}`;
 function save(w){const raw=JSON.stringify(w);need(raw.length<=8500&&/^[\x00-\x7F]*$/.test(raw),"STATE_SIZE");io.save(raw);need(io.load()===raw,"PERSIST_READBACK");return w}
 function init(spec,now,initialMarker,firstNode){need(!io.load(),"STATE_EXISTS");const state=core.init(spec,now);need(state.nodes.some(n=>n.id===firstNode&&ready(state,n)),"INITIAL_NODE");const rows=io.rows();need(!rows.some(r=>state.nodes.some(n=>r[0]===state.id+"-"+n.id)),"TASK_ID_EXISTS");return save({state,phase:"ACTIVE",reason:"",nextNode:firstNode,priorMarker:initialMarker,decisions:[],receipts:[],dispatch:null})}
 function tick(now){
  const raw=io.load();if(!raw)return "UNCONFIGURED";let w=JSON.parse(raw);
  if(w.phase!=="ACTIVE")return w.phase;
  const hold=code=>{w.phase="HOLD";w.reason=code;save(w);return "HOLD"};
  const apply=(type,props={})=>{w.state=core.reduce(w.state,{type,expectedRevision:w.state.revision,...props},now)};
  const rowsFor=id=>io.rows().filter(r=>r[0]===id);
  const rowFor=(id,command)=>{const rows=rowsFor(id);need(rows.length<=1,"DUPLICATE_TASK");if(!rows.length)return null;need(rows[0][1]===command,"COMMAND_MISMATCH");return rows[0]};
  try{
   if(!io.enabled())return hold("OWNER_STOP");
   if(now>=w.state.expires)return hold("EXPIRED");
   const acks=io.acks().filter(a=>a[0]===w.state.id);
   const normalized=[];let invalidCount=0;
   for(const a of acks){
    // V2 decision envelope: column G MUST be empty. Timestamp/result are never supplied by the model.
    if(!(a.length===8&&typeof a[1]==="string"&&/^[1-8]$/.test(String(a[2]))&&typeof a[3]==="string"&&["ACCEPT","HOLD"].includes(a[4])&&typeof a[5]==="string"&&a[6]===""&&a[7]==="ORCH-V3")){invalidCount++;continue}
    const v=[a[0],a[1],Number(a[2]),a[3],a[4],a[5],"","ORCH-V3"];
    const old=w.decisions.find(x=>x[1]===v[1]);
    if(old){need(JSON.stringify(old)===JSON.stringify(v),"ACK_HISTORY_CONFLICT");continue}
    const e=w.state.active;
    if(!(e&&e.phase==="AWAITING_ACK"&&v[1]===e.eventId&&v[2]===e.sequence&&v[3]===e.taskId)){return hold("ACK_WRONG_EVENT")}
    const prior=normalized.find(x=>x[1]===v[1]);need(!prior||JSON.stringify(prior)===JSON.stringify(v),"CONFLICTING_ACK");if(!prior)normalized.push(v)
   }
   if(invalidCount!== (w.invalidAckCount||0)){w.invalidAckCount=invalidCount;save(w)}
   const e=w.state.active;
   if(e){
    const a=normalized.find(x=>x[1]===e.eventId);
    if(a&&!w.decisions.some(x=>x[1]===a[1])){
     const n=w.state.nodes.find(x=>x.id===e.nodeId),snapshot=w.receipts.find(x=>x.eventId===e.eventId);need(n&&snapshot,"RECEIPT_SNAPSHOT_MISSING");const row=rowFor(e.taskId,n.command);need(row&&row[2]==="DONE"&&Date.parse(row[4])===e.processed&&row[4]===snapshot.processedUtc&&row[3]===snapshot.value,"RECEIPT_CHANGED");
     if((w.settleAttempts||0)>=3)return hold("PR_SETTLE_LIMIT");w.settleAttempts=(w.settleAttempts||0)+1;save(w);try{io.settle(marker(e))}catch(err){if(["PR_IDENTITY","MARKER_MISMATCH"].includes(String(err.message)))return hold(String(err.message));return "WAIT_PR_SETTLE"}w.settleAttempts=0;
     const receipt={command:n.command,value:n.command==="PING"?row[3]:JSON.parse(row[3])};
     apply("ACK",{eventId:e.eventId,sequence:e.sequence,correlationId:e.correlationId,taskId:e.taskId,decision:a[4],nextAction:a[5],receipt});
     w.decisions.push(a);w.priorMarker=marker(e);w.dispatch=null;
     if(w.state.status==="HOLD")return hold("SEMANTIC_HOLD");
     if(w.state.status==="DONE"){need(a[5]==="FINISH","FINAL_NEXT_NODE");w.phase="DONE";w.nextNode="";save(w);return "DONE"}
     const next=w.state.nodes.find(n=>ready(w.state,n));need(next&&next.command===a[5],"NEXT_NODE_NOT_READY");w.nextNode=next.id;save(w)
    }else{
     if(now<e.nextAt)return "WAIT_ACK";
     apply("RESERVE",{eventId:e.eventId});if(w.state.status==="HOLD")return hold("DLQ_ACK_TIMEOUT");save(w);
     try{io.publish(marker(e),w.priorMarker)}catch(err){if(["PR_IDENTITY","MARKER_MISMATCH"].includes(String(err.message)))return hold(String(err.message));return "PUBLISH_UNCERTAIN"}
     return "PUBLISHED";
    }
   }
   let n=w.state.nodes.find(x=>x.status==="DISPATCHED");
   if(!n){
    n=w.state.nodes.find(x=>x.id===w.nextNode&&ready(w.state,x));need(n,"NEXT_NODE_NOT_READY");
    need(!rowFor(w.state.id+"-"+n.id,n.command),"TASK_ID_EXISTS");
    apply("DISPATCH",{nodeId:n.id});n=w.state.nodes.find(x=>x.id===n.id);
    w.dispatch={taskId:n.taskId,phase:"INTENT"};save(w);
    try{io.append(n.taskId,n.command)}catch(_){}
    const row=rowFor(n.taskId,n.command);if(!row)return hold("DISPATCH_UNCERTAIN_NO_ROW");
    w.dispatch.phase="CONFIRMED";save(w);return "DISPATCHED"
   }
   need(w.dispatch&&w.dispatch.taskId===n.taskId,"DISPATCH_JOURNAL");
   const row=rowFor(n.taskId,n.command);if(!row)return hold("DISPATCH_UNCERTAIN_NO_ROW");
   if(w.dispatch.phase==="INTENT"){w.dispatch.phase="CONFIRMED";save(w)}
   if(row[2]==="PENDING"||row[2]==="RUNNING")return "WAIT_RESULT";
   if(row[2]!=="DONE")return hold("TASK_NOT_DONE");
   const processed=Date.parse(row[4]);const value=n.command==="PING"?row[3]:JSON.parse(row[3]);
   apply("RESULT",{nodeId:n.id,taskId:n.taskId,receipt:{command:n.command,status:row[2],processed,value}});w.receipts.push({eventId:w.state.active.eventId,taskId:n.taskId,processedUtc:row[4],value:row[3]});save(w);
   const event=w.state.active;apply("RESERVE",{eventId:event.eventId});save(w);
   try{io.publish(marker(event),w.priorMarker)}catch(err){if(["PR_IDENTITY","MARKER_MISMATCH"].includes(String(err.message)))return hold(String(err.message));return "PUBLISH_UNCERTAIN"}
   return "PUBLISHED";
  }catch(e){const code=String(e.message);if(["PERSIST_READBACK","STATE_SIZE"].includes(code))throw e;return hold(/^[A-Z_]{1,64}$/.test(code)?code:"VALIDATION_OR_IO_FAILURE")}
 }
 return {init,tick,marker};
}

/** STAGING ONLY. Never paste/deploy before explicit preflight approval.
 * Generated from existing core + adapter. One writer; no production script edits.
 */
const AO_WB='1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const AO_PR='https://api.github.com/repos/khoa412729/Fundamentals/pulls/10';
const AO_HEADER=['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'];
const AO_WORKFLOW='ACC-ORCH-20261213-03';
const AO_ACK_HEADER=['Workflow ID','Event ID','Sequence','Task ID','Decision','Next node','Processed UTC','Protocol'];
const AO_PRIOR='ACC-ORCHESTRATION-V2\nWORKFLOW=ACC-ORCH-20261213-02\nEVENT_ID=ACC-ORCH-20261213-02-E4\nSEQUENCE=4\nTASK_ID=ACC-ORCH-20261213-02-D';
function aoNeed(x,m){if(!x)throw Error(m)}
function aoLock(fn){const l=LockService.getScriptLock();aoNeed(l.tryLock(1000),'BUSY');try{return fn()}finally{l.releaseLock()}}
function aoTriggers(){return ScriptApp.getProjectTriggers().filter(t=>t.getHandlerFunction()==='autonomousOrchestrationTick')}
function aoRead(range,header){const rows=Sheets.Spreadsheets.Values.get(AO_WB,range,{valueRenderOption:'UNFORMATTED_VALUE'}).values||[];aoNeed(JSON.stringify(rows[0])===JSON.stringify(header),'SHEET_SCHEMA');return rows.slice(1)}
function aoPR(method,payload){const token=PropertiesService.getUserProperties().getProperty('AO_TOKEN');aoNeed(!!token,'TOKEN_MISSING');const o={method,headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},muteHttpExceptions:true,followRedirects:false};if(payload){o.contentType='application/json';o.payload=JSON.stringify(payload)}const resp=UrlFetchApp.fetch(AO_PR,o);aoNeed(resp.getResponseCode()===200,'GITHUB_HTTP');const p=JSON.parse(resp.getContentText());aoNeed(p.number===10&&p.title==='[ACC-EVENT-TEST-02]'&&p.draft===true&&p.merged===false&&p.head.ref==='acc-github-publisher-pilot'&&p.head.repo.full_name==='khoa412729/Fundamentals'&&p.base.ref==='main'&&p.base.repo.full_name==='khoa412729/Fundamentals','PR_IDENTITY');return p}
function aoPublish(marker,prior){let p=aoPR('get');aoNeed(p.body===marker||p.body===prior,'MARKER_MISMATCH');if(p.body===prior){aoNeed(p.state==='open','MARKER_MISMATCH');p=aoPR('patch',{body:marker});aoNeed(p.body===marker&&p.state==='open','MARKER_MISMATCH')}if(p.state==='closed'){p=aoPR('patch',{state:'open'});aoNeed(p.state==='open'&&p.body===marker,'MARKER_MISMATCH')}p=aoPR('patch',{state:'closed'});aoNeed(p.state==='closed'&&p.body===marker,'MARKER_MISMATCH');p=aoPR('patch',{state:'open'});aoNeed(p.state==='open'&&p.body===marker,'MARKER_MISMATCH')}
function aoSettle(marker){let p=aoPR('get');aoNeed(p.body===marker,'MARKER_MISMATCH');if(p.state==='closed')p=aoPR('patch',{state:'open'});aoNeed(p.state==='open'&&p.body===marker,'MARKER_MISMATCH')}
function aoIO(){const p=PropertiesService.getScriptProperties();return {load:()=>p.getProperty('AO_STATE_V3'),save:raw=>p.setProperty('AO_STATE_V3',raw),enabled:()=>p.getProperty('AO_ENABLED')==='ON',rows:()=>aoRead('Commands!A1:G1000',AO_HEADER),acks:()=>aoRead('OrchestrationAck!A1:H500',AO_ACK_HEADER).map(r=>Array.from({length:8},(_,i)=>r[i]===undefined?'':r[i])),append:(id,c)=>{aoNeed(aoRead('Commands!A1:G1000',AO_HEADER).length<999,'QUEUE_FULL');Sheets.Spreadsheets.Values.append({values:[[id,c,'PENDING']]},AO_WB,'Commands!A1:G1000',{valueInputOption:'RAW',insertDataOption:'OVERWRITE'})},publish:aoPublish,settle:aoSettle}}
function aoCleanup(){const p=PropertiesService.getScriptProperties();p.setProperty('AO_ENABLED','OFF');PropertiesService.getUserProperties().deleteProperty('AO_TOKEN');p.deleteProperty('AO_TOKEN');p.deleteProperty('AO_DEADLINE_UTC');p.deleteProperty('AO_PLAN_V3');aoTriggers().forEach(t=>ScriptApp.deleteTrigger(t))}
function autonomousOrchestrationTick(){return aoLock(()=>{const io=aoIO();const result=makeAdapter(adaptiveCore(orchestrationCore()),io).tick(Date.now());if(['DONE','HOLD'].includes(result))aoCleanup();console.log(result);return result})}
function stopAutonomousOrchestration(){return aoLock(()=>{PropertiesService.getScriptProperties().setProperty('AO_ENABLED','OFF');try{makeAdapter(adaptiveCore(orchestrationCore()),aoIO()).tick(Date.now())}finally{aoCleanup()}return 'STOPPED'})}
function autonomousOrchestrationStatus(){const p=PropertiesService.getScriptProperties();const w=JSON.parse(p.getProperty('AO_STATE_V3')||'null');console.log(JSON.stringify({phase:w?w.phase:'UNCONFIGURED',reason:w?w.reason:'',revision:w?w.state.revision:null,triggerCount:aoTriggers().length,invalidAckCount:w?w.invalidAckCount||0:0,accepted:w?w.decisions.length:0,plan:w?w.state.nodes.map(n=>({id:n.id,command:n.command,status:n.status})):[],requiredPings:w?w.state.requiredPings:null,enabled:p.getProperty('AO_ENABLED')==='ON'}))}
function armAutonomousOrchestration(){return aoLock(()=>{const p=PropertiesService.getScriptProperties(),io=aoIO();aoNeed(io.enabled()&&!io.load()&&ScriptApp.getProjectTriggers().length===0,'NOT_FRESH');aoNeed(!io.acks().some(r=>r[0]===AO_WORKFLOW),'ACK_INBOX_NOT_EMPTY');const priorState=JSON.parse(p.getProperty('AO_STATE_V2')||'null');aoNeed(priorState&&priorState.phase==='DONE','LEGACY_STATE_NOT_TERMINAL');const u=PropertiesService.getUserProperties();const enrolled=p.getProperty('AO_TOKEN');aoNeed(!!enrolled&&!u.getProperty('AO_TOKEN'),'TOKEN_ENROLLMENT');u.setProperty('AO_TOKEN',enrolled);p.deleteProperty('AO_TOKEN');try{const pr=aoPR('get');aoNeed(pr.state==='open'&&pr.body===AO_PRIOR,'MARKER_MISMATCH');const now=Date.now(),deadline=Date.parse(p.getProperty('AO_DEADLINE_UTC')||'');aoNeed(Number.isFinite(deadline)&&deadline>now&&deadline-now<=7200000,'DEADLINE');const plan=JSON.parse(p.getProperty('AO_PLAN_V3')||'null');aoNeed(plan&&Object.keys(plan).sort().join(',')==='objective,policy','MANIFEST_FIELDS');const spec={id:AO_WORKFLOW,expires:deadline,objective:plan.objective,policy:plan.policy};makeAdapter(adaptiveCore(orchestrationCore()),io).init(spec,now,AO_PRIOR,'N1');try{ScriptApp.newTrigger('autonomousOrchestrationTick').timeBased().everyMinutes(5).create();aoNeed(aoTriggers().length===1,'TRIGGER_COUNT')}catch(e){aoCleanup();throw Error('ARM_FAILED')}console.log('ARMED '+AO_WORKFLOW);return 'ARMED'}catch(e){aoCleanup();throw Error('ARM_PREFLIGHT_FAILED')}})}

/** Owner-run preflight only: no command, PR, trigger or token changes. */
function preflightAutonomousOrchestration(){return aoLock(()=>{
 const p=PropertiesService.getScriptProperties(),u=PropertiesService.getUserProperties();
 const pk=p.getKeys(),uk=u.getKeys(),triggers=ScriptApp.getProjectTriggers().length;
 const prior=JSON.parse(p.getProperty('AO_STATE_V2')||'null');const status={triggerCount:triggers,legacyPhase:prior?prior.phase:'MISSING',legacyReason:prior?prior.reason:'',legacyAccepted:prior?prior.decisions.length:0,legacyTokenKeyPresent:pk.includes('RP_TOKEN')||uk.includes('RP_TOKEN'),newTokenKeyPresent:pk.includes('AO_TOKEN')||uk.includes('AO_TOKEN'),stateExists:pk.includes('AO_STATE_V3'),queueRead:false,ackRead:false,ackWrite:false};
 try{
  aoNeed(triggers===0&&!status.legacyTokenKeyPresent&&!status.newTokenKeyPresent&&!status.stateExists&&status.legacyPhase==='DONE','NOT_FRESH');
  const rows=aoRead('Commands!A1:G1000',AO_HEADER);status.queueRead=true;
  aoNeed(rows.length<995&&!rows.some(r=>String(r[0]).startsWith('ACC-ORCH-20261213-03-')),'QUEUE_PREFLIGHT');
  aoNeed(!aoRead('OrchestrationAck!A1:H500',AO_ACK_HEADER).some(r=>r[0]===AO_WORKFLOW),'ACK_INBOX_NOT_EMPTY');status.ackRead=true;
  // Idempotent same-value header probe; never touches Commands or any receipt.
  Sheets.Spreadsheets.Values.update({values:[['Protocol']]},AO_WB,'OrchestrationAck!H1',{valueInputOption:'RAW'});
  aoNeed(!aoRead('OrchestrationAck!A1:H500',AO_ACK_HEADER).some(r=>r[0]===AO_WORKFLOW),'ACK_READBACK');status.ackWrite=true;
  status.result='PASS'
 }catch(e){status.result='HOLD';status.reason=['NOT_FRESH','QUEUE_PREFLIGHT','ACK_INBOX_NOT_EMPTY','ACK_READBACK','SHEET_SCHEMA'].includes(e.message)?e.message:'ACCESS_OR_IO_FAILURE'}
 console.log(JSON.stringify(status));return status
})}
