// Headless-compatible ACC workbook lookup.
const BRIDGE_VERSION = '1.1.12';
// Library v2 uses the retained Zalo v1.1.2 wire protocol; this is NOT the deployed runtime version.
const ZALO_WIRE_VERSION = '1.1.2';
const EXPECTED_ID = '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const HEADERS = ['ID', 'Command', 'Status', 'Result', 'Processed UTC', 'Not Before UTC', 'Checkpoint JSON'];
const MAX_BATCH = 20;
const MAX_QUEUE_ROWS = 1000, MAX_RESULT_CHARS = 40000, WORKER_BUDGET_MS = 240000;
// Optional owner-selected data scope. No fixed row/column cap when unset.
function ownerDataCap_(key) {
  if(typeof PropertiesService==='undefined')return null;
  const raw=PropertiesService.getScriptProperties().getProperty(key);
  if(raw===null||raw==='')return null;
  const n=Number(raw);
  if(!Number.isSafeInteger(n)||n<1)throw Error('Invalid owner data scope: '+key);
  return n;
}

function queueSheet_() {
  const ss = SpreadsheetApp.openById(EXPECTED_ID);
  if (!ss || ss.getId() !== EXPECTED_ID) throw new Error('Wrong bound spreadsheet');
  const sheet = ss.getSheetByName('Commands');
  if (!sheet || JSON.stringify(sheet.getRange(1, 1, 1, 7).getValues()[0]) !== JSON.stringify(HEADERS)) {
    throw new Error('Queue schema mismatch');
  }
  return sheet;
}

const COMMANDS = ['PING','TIME_UTC','VERSION','SYSTEM_HEALTH','QUEUE_SUMMARY','LIST_SHEETS','GENERATE_REPORT','DATA_PROFILE','DATA_VALIDATE','DATA_SUMMARY','WORKFLOW_LIST','WF_SYSTEM_CHECK','WF_DATA_AUDIT','WF_DATA_REVIEW','SCHEDULER_STATUS','JOB_SYSTEM_CHECK','JOB_DATA_AUDIT','JOB_DATA_REVIEW','JOB_DEMO_RETRY','JOB_DEMO_EXHAUST','OPS_STATUS','CHECKPOINT_CHECK','GH_READ_FUND','GH_READ_RIFT','JOB_GH_CI_REVIEW','JOB_GH_CROSS_CI','JOB_OPS_REVIEW','JOB_OPS_REVIEW_NOW','JOB_ZALO_READ_SUMMARY','ZALO_READ_RECEIPT','JOB_ANDROID_HEALTH','ANDROID_HEALTH_RECEIPT'];

// Snapshot is taken before the current command's terminal status is written.
function summarizeQueue_(rows) {
  const counts = {total:0,pending:0,done:0,error:0,other:0};
  const byCommand = {};
  COMMANDS.concat(['UNKNOWN']).forEach(c => { byCommand[c] = {total:0,pending:0,done:0,error:0,other:0}; });
  rows.forEach(row => {
    if (!row.some(v => v !== '' && v != null)) return;
    const key = ({PENDING:'pending',DONE:'done',ERROR:'error'})[row[2]];
    const status = ['pending','done','error'].includes(key) ? key : 'other';
    const command = COMMANDS.includes(row[1]) ? row[1] : 'UNKNOWN';
    counts.total++; counts[status]++;
    byCommand[command].total++; byCommand[command][status]++;
  });
  return {counts,byCommand};
}


function dataType_(value, formula) {
  if (formula) return 'formula';
  if (value === '' || value == null || (typeof value === 'string' && !value.trim())) return 'blank';
  if (typeof value === 'number' && Number.isFinite(value)) return 'number';
  if (typeof value === 'string') return 'text';
  if (typeof value === 'boolean') return 'boolean';
  if (Object.prototype.toString.call(value) === '[object Date]') return 'date';
  return 'other';
}

// Chunked input; return aggregates and column positions, never raw cell values.
function dataAccumulator_(header, headerFormulas) {
  const width = header.length;
  const issues = {invalidHeaders:0,duplicateHeaders:0,missingCells:0,formulaCells:0,emptyRows:0,otherCells:0};
  const seen = new Set();
  const columns = header.map((v,i) => {
    const literal = typeof v === 'string' && v.trim() && !headerFormulas[i];
    if (!literal) issues.invalidHeaders++;
    else {
      const key = v.trim().toLowerCase();
      if (seen.has(key)) issues.duplicateHeaders++;
      seen.add(key);
    }
    if (headerFormulas[i]) issues.formulaCells++;
    return {column:i+1,types:{blank:0,number:0,text:0,boolean:0,date:0,formula:0,other:0},numeric:{count:0,min:null,max:null,mean:null}};
  });
  let activeRows=0;
  function add(values,formulas) {
  for(let r=0;r<values.length;r++){
    const types=values[r].map((v,c)=>dataType_(v,formulas[r][c]));
    if(types.every(t=>t==='blank')) { issues.emptyRows++; continue; }
    activeRows++;
    types.forEach((t,c)=>{
      const col=columns[c];
      col.types[t]++;
      if(t==='blank') issues.missingCells++;
      if(t==='formula') issues.formulaCells++;
      if(t==='other') issues.otherCells++;
      if(t==='number'){
        const v=values[r][c], n=col.numeric;
        n.count++;
        n.min=n.min===null?v:Math.min(n.min,v);
        n.max=n.max===null?v:Math.max(n.max,v);
        n.mean=n.count===1?v:n.mean*((n.count-1)/n.count)+v/n.count;
      }
    });
  }
  }
  function finish(){
  columns.forEach(c=>{if(c.numeric.mean!==null&&!Number.isFinite(c.numeric.mean))c.numeric.mean=null;});
  return {activeRows,columns:width,issues,valid:activeRows>0&&Object.values(issues).every(x=>x===0),profiles:columns};
  }
  return {add,finish};
}
function analyzeData_(values,formulas){
 const a=dataAccumulator_(values[0],formulas[0]);
 a.add(values.slice(1),formulas.slice(1));return a.finish();
}

function readData_(sheet) {
  const data=sheet.getParent().getSheetByName('Data');
  if(!data) return {error:'Data sheet missing'};
  const rows=data.getLastRow(), cols=data.getLastColumn();
  if(rows<1||cols<1) return {error:'Data sheet has no header'};
  const maxRows=ownerDataCap_('ACC_MAX_DATA_ROWS'),maxCols=ownerDataCap_('ACC_MAX_DATA_COLS');
  if((maxRows!==null&&rows-1>maxRows)||(maxCols!==null&&cols>maxCols))return {error:'Data exceeds owner-configured scope'};
  const header=data.getRange(1,1,1,cols),a=dataAccumulator_(header.getValues()[0],header.getFormulas()[0]);
  // Chunk size controls memory, not the number of rows processed.
  const chunk=Math.max(1,Math.floor(20000/cols));
  for(let start=2;start<=rows;start+=chunk){
    const r=data.getRange(start,1,Math.min(chunk,rows-start+1),cols);
    a.add(r.getValues(),r.getFormulas());
  }
  return a.finish();
}


// Workflow size follows the registered catalog; no independent fixed ceiling.
const WORKFLOW_TASKS = ['VERSION','PING','SYSTEM_HEALTH','DATA_PROFILE','DATA_VALIDATE','DATA_SUMMARY','GH_READ_FUND','GH_READ_RIFT','GH_DISPATCH_FUND','GH_POLL_FUND','GH_DISPATCH_RIFT','GH_POLL_RIFT','OPS_MON_SNAPSHOT','OPS_CAPACITY','OPS_EXECUTION_REVIEW'];
const WORKFLOW_GATES = {version:'VERSION',pong:'PING',healthy:'SYSTEM_HEALTH',validData:'DATA_VALIDATE',ghFundSuccess:'GH_POLL_FUND',ghRiftSuccess:'GH_POLL_RIFT',monReady:'OPS_MON_SNAPSHOT',capacityReady:'OPS_CAPACITY'};
const WORKFLOWS = {
  WF_SYSTEM_CHECK:[
    {id:'version',command:'VERSION',depends:[],gate:'version'},
    {id:'ping',command:'PING',depends:['version'],gate:'pong'},
    {id:'health',command:'SYSTEM_HEALTH',depends:['ping'],gate:'healthy'}
  ],
  WF_DATA_AUDIT:[
    {id:'profile',command:'DATA_PROFILE',depends:[]},
    {id:'validate',command:'DATA_VALIDATE',depends:['profile'],gate:'validData'},
    {id:'summary',command:'DATA_SUMMARY',depends:['validate']}
  ],
  WF_DATA_REVIEW:[
    {id:'profile',command:'DATA_PROFILE',depends:[]},
    {id:'validate',command:'DATA_VALIDATE',depends:['profile']},
    {id:'summary',command:'DATA_SUMMARY',depends:['validate']}
  ],
  WF_GH_CI_REVIEW:[{id:'fund',command:'GH_READ_FUND',depends:[]},{id:'rift',command:'GH_READ_RIFT',depends:[]}],
  WF_OPS_REVIEW:[{id:'health',command:'SYSTEM_HEALTH',depends:[],gate:'healthy'},{id:'monitor',command:'OPS_MON_SNAPSHOT',depends:['health'],gate:'monReady'},{id:'capacity',command:'OPS_CAPACITY',depends:['monitor'],gate:'capacityReady'},{id:'review',command:'OPS_EXECUTION_REVIEW',depends:[]}],
  WF_GH_CROSS_CI:[{id:'dispatchfund',command:'GH_DISPATCH_FUND',depends:[]},{id:'pollfund',command:'GH_POLL_FUND',depends:['dispatchfund'],gate:'ghFundSuccess'},{id:'dispatchrift',command:'GH_DISPATCH_RIFT',depends:['pollfund']},{id:'pollrift',command:'GH_POLL_RIFT',depends:['dispatchrift'],gate:'ghRiftSuccess'}]
};

const MAX_WORKFLOW_STEPS = Math.max(...Object.values(WORKFLOWS).map(p=>p.length));
function validatePlan_(plan) {
  if(!Array.isArray(plan)||!plan.length) return false;
  const seen=new Set();
  for(const step of plan){
    if(!step||typeof step.id!=='string'||!/^[a-z][a-z0-9_]{0,31}$/.test(step.id)||seen.has(step.id)||
      !WORKFLOW_TASKS.includes(step.command)||!Array.isArray(step.depends)||
      new Set(step.depends).size!==step.depends.length||!step.depends.every(d=>seen.has(d))) return false;
    if(step.gate!==undefined&&(!Object.prototype.hasOwnProperty.call(WORKFLOW_GATES,step.gate)||WORKFLOW_GATES[step.gate]!==step.command)) return false;
    seen.add(step.id);
  }
  return true;
}

function gatePass_(gate,value,version=BRIDGE_VERSION){
  switch(gate){
    case 'version': return value===version;
    case 'pong': return value==='PONG';
    case 'healthy': return !!value&&value.runtimeVersion===version&&value.workerTriggers===1&&value.maxBatch===MAX_BATCH;
    case 'monReady': return opsMonGate_(value);
    case 'capacityReady': return opsCapacityGate_(value,version);
    case 'validData': return !!value&&value.valid===true;
    case 'ghFundSuccess': return ghGate_(value,'fund');
    case 'ghRiftSuccess': return ghGate_(value,'rift');
    default: return false;
  }
}

function dataOutput_(command,data,now){
  if(data.error) return ['ERROR',data.error,now];
  const base={sheet:'Data',activeRows:data.activeRows,columns:data.columns};
  let value;
  if(command==='DATA_PROFILE') value={...base,profiles:data.profiles.map(c=>({column:c.column,types:c.types}))};
  else if(command==='DATA_VALIDATE') value={...base,valid:data.valid,issues:data.issues};
  else if(command==='DATA_SUMMARY') value={...base,numeric:data.profiles.map(c=>({column:c.column,...c.numeric}))};
  else return ['ERROR','Unknown data command',now];
  return ['DONE',JSON.stringify(value),now];
}

function runWorkflow_(name,plan,execute,now){
  if(!validatePlan_(plan)) return ['ERROR','Invalid workflow definition',now];
  const steps=[],states=new Map();
  for(const step of plan){
    const entry={id:step.id,command:step.command,depends:step.depends,...(step.gate?{gate:step.gate}:{})};
    if(step.depends.some(d=>states.get(d)!=='DONE')){
      entry.status='SKIPPED'; entry.reason='Dependency not satisfied';
    } else {
      try{
        const output=execute(step.command);
        if(!Array.isArray(output)||!['DONE','ERROR'].includes(output[0])||typeof output[1]!=='string') throw new Error('Invalid step output');
        if(output[0]==='ERROR'){
          entry.status='ERROR'; entry.reason=output[1];
        } else {
          const typed=step.command==='SYSTEM_HEALTH'||step.command.startsWith('DATA_')?JSON.parse(output[1]):output[1];
          entry.result=typed;
          entry.status=step.gate&&!gatePass_(step.gate,typed)?'BLOCKED':'DONE';
          if(entry.status==='BLOCKED') entry.reason='Quality gate not satisfied';
        }
      }catch(err){entry.status='ERROR';entry.reason='Step execution failed';}
    }
    states.set(step.id,entry.status);steps.push(entry);
  }
  const outcome=steps.some(x=>x.status==='ERROR')?'FAILED':steps.some(x=>x.status==='BLOCKED'||x.status==='SKIPPED')?'BLOCKED':'COMPLETED';
  const counts={done:0,blocked:0,error:0,skipped:0};
  steps.forEach(x=>counts[x.status.toLowerCase()]++);
  return [outcome==='FAILED'?'ERROR':'DONE',JSON.stringify({workflow:name,runtimeVersion:BRIDGE_VERSION,outcome,counts,steps}),now];
}

function executeWorkflow_(name,now,rows,sheet){
  // A single bounded data analysis is shared by every data step in this invocation.
  let snapshot,loaded=false;
  const execute=command=>{
    if(command.startsWith('DATA_')){
      if(!loaded){snapshot=readData_(sheet);loaded=true;}
      return dataOutput_(command,snapshot,now);
    }
    return executeCommand_(command,now,rows,sheet);
  };
  return runWorkflow_(name,WORKFLOWS[name],execute,now);
}


const JOB_PLANS={JOB_SYSTEM_CHECK:'WF_SYSTEM_CHECK',JOB_DATA_AUDIT:'WF_DATA_AUDIT',JOB_DATA_REVIEW:'WF_DATA_REVIEW',JOB_DEMO_RETRY:'WF_SYSTEM_CHECK',JOB_DEMO_EXHAUST:'WF_SYSTEM_CHECK',JOB_GH_CI_REVIEW:'WF_GH_CI_REVIEW',JOB_GH_CROSS_CI:'WF_GH_CROSS_CI',JOB_OPS_REVIEW:'WF_OPS_REVIEW',JOB_OPS_REVIEW_NOW:'WF_OPS_REVIEW'};
const MAX_ATTEMPTS=3, RETRY_DELAYS_MS=[60000,120000], CHECKPOINT_LIMIT=40000;
const isJob_=c=>Object.prototype.hasOwnProperty.call(JOB_PLANS,c);
function utc_(x){return typeof x==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString()===x;}
function jobPlan_(name,version=BRIDGE_VERSION){const p=isJob_(name)?WORKFLOWS[JOB_PLANS[name]]:null;return name==='JOB_OPS_REVIEW'&&['0.9.0','1.0.0'].includes(version)?p.slice(0,3):p;}
function newJob_(id,command,schedule,now){
  if(!isJob_(command)||!utc_(now)||(schedule!==''&&!utc_(schedule)))throw new Error('Invalid job schedule');
  return {schema:2,version:BRIDGE_VERSION,id,command,schedule,createdAt:now,nextAt:schedule||now,cursor:0,attempt:0,inFlight:false,steps:[],events:[],snapshot:null};
}
function digest_(s){
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,s,Utilities.Charset.UTF_8)
    .map(b=>('0'+(b&255).toString(16)).slice(-2)).join('');
}
function sealCheckpoint_(state){
  return JSON.stringify({algorithm:'SHA-256',state,digest:digest_(JSON.stringify(state))});
}
function openCheckpoint_(raw){
  if(typeof raw!=='string'||raw.length>CHECKPOINT_LIMIT)throw new Error('Invalid checkpoint');
  const e=JSON.parse(raw);
  if(!e||e.algorithm!=='SHA-256'||!e.state||typeof e.state!=='object'||Array.isArray(e.state)||
    Object.keys(e).length!==3||typeof e.digest!=='string'||!/^[a-f0-9]{64}$/.test(e.digest)||
    digest_(JSON.stringify(e.state))!==e.digest)throw new Error('Checkpoint checksum mismatch');
  return e.state;
}
// Replay the event sequence; checksum detects accidental corruption, not malicious writers.
function checkpointTraceValid_(j,plan){
  const events=j.events;
  if(!events.every((e,i)=>e&&utc_(e.atUtc)&&Date.parse(e.atUtc)>=Date.parse(j.createdAt)&&
     (!j.schedule||Date.parse(e.atUtc)>=Date.parse(j.schedule))&&
     (!i||Date.parse(e.atUtc)>=Date.parse(events[i-1].atUtc))&&
     ['ATTEMPT_STARTED','RETRY_WAIT','DONE','BLOCKED','ERROR','SKIPPED'].includes(e.kind)&&
     Number.isInteger(e.attempt)&&e.attempt>=0&&e.attempt<=MAX_ATTEMPTS))return false;
  let pos=0;
  for(let i=0;i<=j.cursor&&i<plan.length;i++){
    const p=plan[i],completed=i<j.cursor,record=completed?j.steps[i]:null;
    const depsOK=p.depends.every(d=>j.steps.slice(0,i).some(x=>x.id===d&&x.status==='DONE'));
    let n=0,inFlight=false,ended=false,retryAt=null,last=null;
    while(pos<events.length&&events[pos].step===p.id){
      const e=events[pos++];last=e;
      if(ended)return false;
      if(e.kind==='ATTEMPT_STARTED'){
        if(!depsOK||inFlight||e.attempt!==n+1||n>=MAX_ATTEMPTS||(retryAt!==null&&Date.parse(e.atUtc)<retryAt))return false;
        n++;inFlight=true;retryAt=null;
      }else if(e.kind==='RETRY_WAIT'){
        if(!inFlight||e.attempt!==n||n>=MAX_ATTEMPTS)return false;
        inFlight=false;retryAt=Date.parse(e.atUtc)+RETRY_DELAYS_MS[n-1];
      }else{
        if(!completed||e.kind!==record.status||e.attempt!==record.attempts||e.reason!==record.reason)return false;
        if(e.kind==='SKIPPED'){
          if(depsOK||n!==0||e.attempt!==0||inFlight)return false;
        }else if(!depsOK||!inFlight||e.attempt!==n)return false;
        inFlight=false;ended=true;
      }
    }
    if(completed){
      if(!ended||n!==record.attempts)return false;
      const has=Object.prototype.hasOwnProperty.call(record,'result');
      if(record.status==='DONE'&&(!has||(p.gate&&!gatePass_(p.gate,record.result,j.version))))return false;
      if(record.status==='BLOCKED'&&(!has||!p.gate||gatePass_(p.gate,record.result,j.version)))return false;
      if(['ERROR','SKIPPED'].includes(record.status)&&has)return false;
    }else{
      if(ended||n!==j.attempt||inFlight!==j.inFlight)return false;
      if(retryAt!==null&&Date.parse(j.nextAt)!==retryAt)return false;
      if(inFlight&&last&&Date.parse(j.nextAt)>Date.parse(last.atUtc))return false;
      if(n===0&&i>0&&j.nextAt!==events[pos-1]?.atUtc)return false;
    }
  }
  return pos===events.length;
}
function restoreJob_(raw,id,command,schedule){
  if(typeof raw!=='string'||raw.length>CHECKPOINT_LIMIT)throw new Error('Invalid checkpoint');
  const j=openCheckpoint_(raw),plan=jobPlan_(command);
  if(!j||!plan||j.schema!==2||j.version!==BRIDGE_VERSION||j.id!==id||j.command!==command||j.schedule!==schedule||
     !utc_(j.createdAt)||!utc_(j.nextAt)||!Number.isInteger(j.cursor)||j.cursor<0||j.cursor>=plan.length||
     !Number.isInteger(j.attempt)||j.attempt<0||j.attempt>MAX_ATTEMPTS||typeof j.inFlight!=='boolean'||
     (j.inFlight&&j.attempt===0)||(!j.inFlight&&j.attempt===MAX_ATTEMPTS)||
     !Array.isArray(j.steps)||j.steps.length!==j.cursor||!Array.isArray(j.events)||j.events.length>plan.length*MAX_ATTEMPTS*2||
     (j.snapshot!==null&&(!j.snapshot||typeof j.snapshot!=='object'||Array.isArray(j.snapshot))))throw new Error('Invalid checkpoint');
  for(let i=0;i<j.steps.length;i++){
    const x=j.steps[i],p=plan[i];
    if(!x||x.id!==p.id||x.command!==p.command||JSON.stringify(x.depends)!==JSON.stringify(p.depends)||
       x.gate!==p.gate||!['DONE','BLOCKED','ERROR','SKIPPED'].includes(x.status)||
       !Number.isInteger(x.attempts)||x.attempts<0||x.attempts>MAX_ATTEMPTS||
       (x.status==='SKIPPED'&&(x.attempts!==0||Object.prototype.hasOwnProperty.call(x,'result')))||
       (x.status!=='SKIPPED'&&x.attempts<1))throw new Error('Invalid checkpoint step');
  }
  if(!checkpointTraceValid_(j,plan))throw new Error('Checkpoint trace mismatch');
  return j;
}
function jobEvent_(j,kind,step,now,reason){
  j.events.push({kind,step:step.id,attempt:j.attempt,atUtc:now,...(reason?{reason}:{})});
}
function finishJobStep_(j,step,entry,now){
  j.steps.push({id:step.id,command:step.command,depends:step.depends,...(step.gate?{gate:step.gate}:{}),attempts:j.attempt,...entry});
  jobEvent_(j,entry.status,step,now,entry.reason);
  j.cursor++;j.attempt=0;j.inFlight=false;j.nextAt=now;
}
function retryJob_(j,step,now,reason){
  j.inFlight=false;
  if(j.attempt<MAX_ATTEMPTS){
    j.nextAt=new Date(Date.parse(now)+RETRY_DELAYS_MS[j.attempt-1]).toISOString();
    jobEvent_(j,'RETRY_WAIT',step,now,reason);
  } else finishJobStep_(j,step,{status:'ERROR',reason:'Retry limit reached: '+reason},now);
}
function retryableJobError_(err){
  // Conservative classification; never persist raw exception text.
  if(err&&err.accDemoTransient===true)return 'Simulated transient error';
  const m=String(err&&err.message||'');
  return /temporarily unavailable|service unavailable|internal error|try again later|timed? out|timeout|too many times in a short time/i.test(m)?'Transient service error':null;
}
function jobOutput_(j,now){
  const plan=jobPlan_(j.command,j.version);
  if(j.cursor<plan.length)return ['PENDING','','',j.schedule,sealCheckpoint_(j)];
  const counts={done:0,blocked:0,error:0,skipped:0};
  j.steps.forEach(x=>counts[x.status.toLowerCase()]++);
  const outcome=counts.error?'FAILED':counts.blocked||counts.skipped?'BLOCKED':'COMPLETED';
  const result={jobId:j.id,workflow:JOB_PLANS[j.command],command:j.command,runtimeVersion:j.version,outcome,counts,steps:j.steps,createdAt:j.createdAt,finishedAt:now,retryCount:j.events.filter(e=>e.kind==='RETRY_WAIT').length,events:j.events};
  return [outcome==='FAILED'?'ERROR':'DONE',JSON.stringify(result),now,j.schedule,sealCheckpoint_(j)];
}
// One durable transition per jobTick_. The worker may invoke it repeatedly for ready steps.
function jobTick_(j,now,execute,save){
  if(Date.parse(now)<Date.parse(j.nextAt))return false;
  const plan=jobPlan_(j.command,j.version),step=plan[j.cursor];
  if(!step||!validatePlan_(plan))throw new Error('Invalid job plan');
  if(j.inFlight){
    if(ghDispatchStep_(step.command)) finishJobStep_(j,step,{status:'ERROR',reason:'Dispatch outcome uncertain; reconcile GitHub before any new job'},now);
    else retryJob_(j,step,now,'Interrupted attempt');
    save(j,now);return true;
  }
  if(step.depends.some(d=>!j.steps.some(x=>x.id===d&&x.status==='DONE'))){
    finishJobStep_(j,step,{status:'SKIPPED',reason:'Dependency not satisfied'},now);save(j,now);return true;
  }
  j.attempt++;j.inFlight=true;jobEvent_(j,'ATTEMPT_STARTED',step,now);save(j,now);
  let entry;
  try{
    const output=execute(step.command,j);
    if(!Array.isArray(output)||!['DONE','ERROR'].includes(output[0])||typeof output[1]!=='string')throw new Error('Invalid step output');
    if(output[0]==='ERROR')entry={status:'ERROR',reason:output[1]};
    else{
      const value=step.command==='SYSTEM_HEALTH'||step.command.startsWith('DATA_')||step.command.startsWith('GH_')||step.command.startsWith('OPS_')?JSON.parse(output[1]):output[1];
      entry={status:step.gate&&!gatePass_(step.gate,value)?'BLOCKED':'DONE',result:value};
      if(entry.status==='BLOCKED')entry.reason='Quality gate not satisfied';
    }
  }catch(err){
    const reason=ghDispatchStep_(step.command)?null:retryableJobError_(err);
    if(reason){retryJob_(j,step,now,reason);save(j,now);return true;}
    entry={status:'ERROR',reason:ghDispatchStep_(step.command)?'Dispatch stopped; reconcile arm and GitHub run before new submission':'Step execution failed'};
  }
  finishJobStep_(j,step,entry,now);save(j,now);return true;
}
// Continue ready steps without creating another trigger. Existing budgets, row checks
// and per-transition checkpoint writes are supplied by the worker.
function drainReadyJob_(j,clock,allowed,execute,save,onTransition){
  const plan=jobPlan_(j.command,j.version);
  while(j.cursor<plan.length&&allowed()){
    const now=clock();
    if(Date.parse(now)<Date.parse(j.nextAt))break;
    const before=j.cursor;
    if(!jobTick_(j,now,(c,state)=>execute(c,state,now),save))break;
    onTransition();
    // Retry/recovery did not advance a step: yield until a later invocation.
    if(j.cursor===before)break;
  }
}
function jobExecute_(command,j,now,rows,sheet){
  if(command==='OPS_MON_SNAPSHOT')return ['DONE',JSON.stringify(opsMonitorSnapshot_(sheet.getParent(),now)),now];
  if(command==='OPS_CAPACITY')return ['DONE',JSON.stringify(opsCapacity_(sheet,now)),now];
  if(command==='OPS_EXECUTION_REVIEW')return ['DONE',JSON.stringify(executionReview_(sheet,now)),now];
  if(command.startsWith('GH_'))return ['DONE',JSON.stringify(ghJobStep_(command,j,now)),now];
  // Explicit demo commands only: deterministic failure injection in PING.
  if(command==='PING'&&(j.command==='JOB_DEMO_EXHAUST'||(j.command==='JOB_DEMO_RETRY'&&j.attempt===1))){
    const err=new Error('Controlled demo fault');err.accDemoTransient=true;throw err;
  }
  if(command.startsWith('DATA_')){
    if(j.snapshot===null)j.snapshot=readData_(sheet);
    return dataOutput_(command,j.snapshot,now);
  }
  return executeCommand_(command,now,rows,sheet);
}
function schedulerStatus_(rows,now){
  const counts={pending:0,scheduled:0,active:0,waitingRetry:0,interrupted:0,invalid:0};
  rows.forEach(r=>{
    if(r[2]!=='PENDING'||!isJob_(r[1]))return;
    counts.pending++;
    try{
      const schedule=r[5]||'',raw=r[6]||'';
      if(schedule!==''&&!utc_(schedule))throw new Error('Invalid schedule');
      if(!raw){if(schedule&&Date.parse(schedule)>Date.parse(now))counts.scheduled++;else counts.active++;return;}
      const j=restoreJob_(raw,r[0],r[1],schedule);
      if(j.inFlight)counts.interrupted++;
      else if(j.attempt>0&&Date.parse(j.nextAt)>Date.parse(now))counts.waitingRetry++;
      else counts.active++;
    }catch(e){counts.invalid++;}
  });
  return {runtimeVersion:BRIDGE_VERSION,maxAttempts:MAX_ATTEMPTS,retryDelaysMs:RETRY_DELAYS_MS,stepsPerInvocation:MAX_BATCH,readyStepDrain:true,counts};
}


function opsMode_(ops){
  if(!ops)return 'INVALID';
  const r=ops.getRange(1,1,2,2),v=r.getValues(),f=r.getFormulas();
  if(f.some(row=>row.some(Boolean))||JSON.stringify(v[0])!==JSON.stringify(['Setting','Value'])||v[1][0]!=='Worker mode'||!['RUN','PAUSE'].includes(v[1][1]))return 'INVALID';
  return v[1][1];
}
// Existing receipts must remain readable regardless of today's append preferences.
function queueWithinLimit_(count){return Number.isSafeInteger(count)&&count>=0;}
function ownerAppendAllowed_(key,count){const cap=ownerDataCap_(key);return queueWithinLimit_(count)&&(cap===null||count<cap);}
function ensureAppendRow_(sheet,row){
 if(!Number.isSafeInteger(row)||row!==sheet.getLastRow()+1)throw Error('Append position changed');
 const max=sheet.getMaxRows();
 if(row>max)sheet.insertRowsAfter(max,row-max);
 if(sheet.getLastRow()+1!==row||sheet.getMaxRows()<row)throw Error('Append grid unavailable');
}
function capacityGrid_(sheet){return sheet&&typeof sheet.getMaxRows==='function'?sheet.getMaxRows()-1:null;}
function boundedResult_(output,now){
  return typeof output[1]==='string'&&output[1].length<=MAX_RESULT_CHARS?output:['ERROR','Result size limit exceeded',now];
}
function checkpointCheck_(rows){
  const counts={pendingJobs:0,uninitialized:0,verified:0,invalid:0};
  rows.forEach(r=>{
    if(r[2]!=='PENDING'||!isJob_(r[1]))return;
    counts.pendingJobs++;
    try{
      if(typeof r[0]!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(r[0])||(r[5]!==''&&r[5]!=null&&!utc_(r[5])))throw new Error('Invalid entry');
      if(r[6]===''||r[6]==null)counts.uninitialized++;
      else{restoreJob_(r[6],r[0],r[1],r[5]||'');counts.verified++;}
    }catch(e){counts.invalid++;}
  });
  return {runtimeVersion:BRIDGE_VERSION,algorithm:'SHA-256',schema:2,counts};
}
function opsStatus_(rows,sheet){
  const ops=sheet.getParent().getSheetByName('Ops');
  return {runtimeVersion:BRIDGE_VERSION,mode:opsMode_(ops),queue:summarizeQueue_(rows).counts,limits:{maxQueueRows:MAX_QUEUE_ROWS,maxBatch:MAX_BATCH,maxResultChars:MAX_RESULT_CHARS,maxCheckpointChars:CHECKPOINT_LIMIT,softBudgetMs:WORKER_BUDGET_MS},capacityPolicy:{queueHistoricalThreshold:MAX_QUEUE_ROWS,queueOwnerAppendCap:ownerDataCap_('ACC_MAX_QUEUE_ROWS'),queueGridRows:capacityGrid_(sheet),monitorOwnerAppendCap:ownerDataCap_('ACC_MAX_MONITOR_ROWS'),archiveOwnerAppendCap:ownerDataCap_('ACC_MAX_ARCHIVE_CHUNKS')},checkpoint:{schema:2,algorithm:'SHA-256'}};
}
function opsTelemetry_(ops,status,processed,deferred){
  if(!ops)return;
  try{ops.getRange(4,2,4,1).setNumberFormat('@').setValues([[new Date().toISOString()],[status],[String(processed)],[String(deferred)]]);SpreadsheetApp.flush();}
  catch(e){console.log('Operational telemetry write deferred');}
}

function executeCommand_(command, now, rows, sheet) {
  const result = value => ['DONE', typeof value === 'string' ? value : JSON.stringify(value), now];
  switch (command) {
    case 'GH_READ_FUND': return result(ghRead_('fund'));
    case 'GH_READ_RIFT': return result(ghRead_('rift'));
    case 'PING': return result('PONG');
    case 'TIME_UTC': return result(now);
    case 'VERSION': return result(BRIDGE_VERSION);
    case 'SYSTEM_HEALTH': return result({
      runtimeVersion:BRIDGE_VERSION, checkedAtUtc:now,
      workerTriggers:ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'processCommands').length,
      maxBatch:MAX_BATCH, queue:summarizeQueue_(rows).counts
    });
    case 'QUEUE_SUMMARY': return result(summarizeQueue_(rows).counts);
    case 'LIST_SHEETS': {
      const tabs = sheet.getParent().getSheets();
      return result({total:tabs.length,names:tabs.slice(0,50).map(s=>s.getName()),truncated:tabs.length>50});
    }
    case 'GENERATE_REPORT': return result({runtimeVersion:BRIDGE_VERSION,asOfUtc:now,...summarizeQueue_(rows)});
    case 'DATA_PROFILE':
    case 'DATA_VALIDATE':
    case 'DATA_SUMMARY': {
      return dataOutput_(command,readData_(sheet),now);
    }
    case 'SCHEDULER_STATUS': return result(schedulerStatus_(rows,now));
    case 'OPS_STATUS': return result(opsStatus_(rows,sheet));
    case 'CHECKPOINT_CHECK': return result(checkpointCheck_(rows));
    case 'WORKFLOW_LIST': return result({runtimeVersion:BRIDGE_VERSION,maxSteps:MAX_WORKFLOW_STEPS,workflows:Object.keys(WORKFLOWS).map(name=>({name,steps:WORKFLOWS[name]}))});
    case 'WF_SYSTEM_CHECK':
    case 'WF_DATA_AUDIT':
    case 'WF_DATA_REVIEW': return executeWorkflow_(command,now,rows,sheet);
    default: return ['ERROR', 'Unknown command', now];
  }
}

// Optional pure self-test, no spreadsheet writes or trigger changes.
function selfTest() {
  const t = '2026-12-08T00:00:00.000Z';
  const rows = [['A','PING','DONE','PONG',t],['B','GENERATE_REPORT','PENDING','',''],['C','BAD','ERROR','Unknown command',t],['','','','','']];
  const assert = (ok,msg) => { if (!ok) throw new Error(msg); };
  const summary = summarizeQueue_(rows);
  assert(summary.counts.total===3 && summary.counts.done===1 && summary.counts.pending===1 && summary.counts.error===1,'counts');
  assert(summary.byCommand.UNKNOWN.error===1,'unknown grouping');
  assert(executeCommand_('PING',t,rows,null)[1]==='PONG','ping');
  assert(executeCommand_('TIME_UTC',t,rows,null)[1]===t,'time');
  assert(executeCommand_('INVALID',t,rows,null)[0]==='ERROR','reject');
  assert(JSON.parse(executeCommand_('QUEUE_SUMMARY',t,rows,null)[1]).total===3,'summary');
  assert(JSON.parse(executeCommand_('GENERATE_REPORT',t,rows,null)[1]).runtimeVersion===BRIDGE_VERSION,'version');
  assert(executeCommand_('VERSION',t,rows,null)[1]===BRIDGE_VERSION,'version command');
  assert(COMMANDS.includes('VERSION') && summarizeQueue_([['D','VERSION','DONE','1.0.0',t]]).byCommand.VERSION.done===1,'version registry');
  const fakeSheet={getParent:()=>({getSheets:()=>[{getName:()=> 'Commands'}]})};
  assert(JSON.parse(executeCommand_('LIST_SHEETS',t,rows,fakeSheet)[1]).names[0]==='Commands','list sheets');
  const values=[['Item','Group','Value','Note'],['A','X',10,'ok'],['B','X',20,'ok'],['C','Y',30,'ok'],['D','Y',40,'']];
  const formulas=values.map(r=>r.map(()=> ''));
  const dataRange={getValues:()=>values,getFormulas:()=>formulas};
  const mockData={getLastRow:()=>5,getLastColumn:()=>4,getRange:(r,c,n,w)=>({getValues:()=>values.slice(r-1,r-1+n),getFormulas:()=>formulas.slice(r-1,r-1+n)})};
  const mockQueue={getParent:()=>({getSheetByName:n=>n==='Data'?mockData:null})};
  const parsed=c=>JSON.parse(executeCommand_(c,t,rows,mockQueue)[1]);
  assert(parsed('DATA_PROFILE').activeRows===4,'profile rows');
  assert(parsed('DATA_PROFILE').profiles[2].types.number===4,'profile numeric type');
  assert(parsed('DATA_PROFILE').profiles[3].types.blank===1,'profile missing');
  assert(parsed('DATA_VALIDATE').valid===false && parsed('DATA_VALIDATE').issues.missingCells===1,'validation missing');
  const numeric=parsed('DATA_SUMMARY').numeric[2];
  assert(numeric.count===4&&numeric.min===10&&numeric.max===40&&numeric.mean===25,'numeric aggregates');
  assert(parsed('DATA_SUMMARY').numeric[0].count===0&&parsed('DATA_SUMMARY').numeric[0].mean===null,'non-numeric');
  const clean=analyzeData_([['x'],[1]],[[''],['']]);
  assert(clean.valid && clean.activeRows===1,'valid dataset');
  const bad=analyzeData_([['X',' x ',''],[1,2,3],['','','']],[['','',''],['','=1',''],['','','']]);
  assert(!bad.valid&&bad.issues.duplicateHeaders===1&&bad.issues.invalidHeaders===1,'header validation');
  assert(bad.issues.emptyRows===1&&bad.issues.formulaCells===1&&bad.profiles[1].numeric.count===0,'formula exclusion and empty row');
  assert(dataType_('   ','')==='blank'&&dataType_(false,'')==='boolean'&&dataType_(new Date(),'')==='date','typed cells');
  const missing={getParent:()=>({getSheetByName:()=>null})};
  assert(executeCommand_('DATA_PROFILE',t,rows,missing)[0]==='ERROR','missing data sheet');
  const wide=Array.from({length:502},(_,r)=>Array.from({length:21},(_,c)=>r===0?'C'+c:r));
  const wf=wide.map(r=>r.map(()=>''));
  const oversized={getParent:()=>({getSheetByName:()=>({getLastRow:()=>502,getLastColumn:()=>21,getRange:(r,c,n,w)=>({getValues:()=>wide.slice(r-1,r-1+n),getFormulas:()=>wf.slice(r-1,r-1+n)})})})};
  assert(readData_(oversized).activeRows===501&&readData_(oversized).columns===21,'extended data read');
  assert(!analyzeData_([['x']],[['']]).valid,'header-only invalid');
  const workflowResult=o=>JSON.parse(o[1]);
  const audit=workflowResult(executeCommand_('WF_DATA_AUDIT',t,rows,mockQueue));
  assert(audit.outcome==='BLOCKED'&&audit.counts.done===1&&audit.counts.blocked===1&&audit.counts.skipped===1,'audit gate');
  assert(audit.steps[1].result.issues.missingCells===1&&audit.steps[2].status==='SKIPPED'&&!('result' in audit.steps[2]),'blocked dependency');
  const review=workflowResult(executeCommand_('WF_DATA_REVIEW',t,rows,mockQueue));
  assert(review.outcome==='COMPLETED'&&review.counts.done===3&&review.steps[1].result.valid===false,'review permits findings');
  assert(review.steps[2].result.numeric[2].mean===25,'review summary');
  const cleanValues=[['Value'],[10],[20]];
  let reads=0;
  const cleanQueue={getParent:()=>({getSheetByName:()=>({getLastRow:()=>3,getLastColumn:()=>1,getRange:(r,c,n,w)=>{reads++;return {getValues:()=>cleanValues.slice(r-1,r-1+n),getFormulas:()=>[[''],[''],['']].slice(r-1,r-1+n)};}})})};
  const cleanAudit=workflowResult(executeCommand_('WF_DATA_AUDIT',t,rows,cleanQueue));
  assert(cleanAudit.outcome==='COMPLETED'&&cleanAudit.steps[2].result.numeric[0].mean===15,'clean audit');
  assert(reads===2,'shared chunked data read');
  const missingRun=executeCommand_('WF_DATA_AUDIT',t,rows,missing);
  assert(missingRun[0]==='ERROR'&&workflowResult(missingRun).outcome==='FAILED','missing data workflow');
  assert(workflowResult(missingRun).steps.slice(1).every(x=>x.status==='SKIPPED'),'failed dependency');
  const health=JSON.stringify({runtimeVersion:BRIDGE_VERSION,workerTriggers:1,maxBatch:20});
  const systemExec=c=>['DONE',c==='VERSION'?BRIDGE_VERSION:c==='PING'?'PONG':health,t];
  assert(workflowResult(runWorkflow_('WF_SYSTEM_CHECK',WORKFLOWS.WF_SYSTEM_CHECK,systemExec,t)).outcome==='COMPLETED','system workflow');
  let calls=0;
  const wrong=workflowResult(runWorkflow_('WF_SYSTEM_CHECK',WORKFLOWS.WF_SYSTEM_CHECK,c=>{calls++;return ['DONE','old',t];},t));
  assert(wrong.outcome==='BLOCKED'&&calls===1&&wrong.counts.skipped===2,'stop dependent steps');
  const thrown=runWorkflow_('WF_SYSTEM_CHECK',WORKFLOWS.WF_SYSTEM_CHECK,()=>{throw new Error('private');},t);
  assert(thrown[0]==='ERROR'&&workflowResult(thrown).steps[0].reason==='Step execution failed'&&!thrown[1].includes('private'),'isolated exception');
  assert(!validatePlan_([{id:'x',command:'PING',depends:['future']}]),'reject forward dependency');
  assert(!validatePlan_([{id:'x',command:'WF_DATA_AUDIT',depends:[]}]),'reject recursion');
  assert(!validatePlan_([{id:'x',command:'PING',depends:[],gate:'validData'}]),'reject wrong gate');
  assert(!validatePlan_([{id:'x',command:'PING',depends:[]},{id:'x',command:'PING',depends:[]}]),'reject duplicate step');
  assert(validatePlan_(Array.from({length:6},(_,i)=>({id:'x'+i,command:'PING',depends:[]}))),'valid longer plan');
  const list=workflowResult(executeCommand_('WORKFLOW_LIST',t,rows,null));
  assert(list.workflows.length===6&&list.workflows.every(w=>validatePlan_(w.steps)),'workflow catalog');
  assert(!gatePass_('validData',{valid:'true'})&&!gatePass_('healthy',{runtimeVersion:BRIDGE_VERSION,workerTriggers:2,maxBatch:20}),'strict gates');
  const at=m=>new Date(Date.parse(t)+m*60000).toISOString();
  const j=newJob_('J','JOB_SYSTEM_CHECK',at(2),t);
  let persisted=null, executions=0, saves=0;
  const save=(state,now)=>{persisted=JSON.parse(JSON.stringify(state));saves++;};
  const exec=c=>{executions++;return systemExec(c);};
  assert(jobTick_(j,t,exec,save)===false&&executions===0&&saves===0,'not before gate');
  assert(jobTick_(j,at(2),exec,save)&&j.cursor===1&&saves===2&&executions===1,'one step and intent checkpoint');
  const j2=restoreJob_(sealCheckpoint_(persisted),'J','JOB_SYSTEM_CHECK',at(2));
  jobTick_(j2,at(7),exec,save);
  assert(j2.cursor===2&&j2.steps[0].result===BRIDGE_VERSION&&executions===2,'resume without repeating completed step');
  const j3=restoreJob_(sealCheckpoint_(persisted),'J','JOB_SYSTEM_CHECK',at(2));
  jobTick_(j3,at(12),exec,save);
  assert(JSON.parse(jobOutput_(j3,at(12))[1]).outcome==='COMPLETED'&&executions===3,'durable completion');
  const d=newJob_('R','JOB_DEMO_RETRY','',t);
  const demoExec=(c,state)=>c==='SYSTEM_HEALTH'?systemExec(c):jobExecute_(c,state,t,rows,null);
  jobTick_(d,t,demoExec,save);
  jobTick_(d,at(5),demoExec,save);
  assert(d.cursor===1&&d.attempt===1&&d.nextAt===at(6)&&!d.inFlight,'transient retry delay');
  assert(!jobTick_(d,at(5),demoExec,save),'retry not due');
  const d2=restoreJob_(sealCheckpoint_(persisted),'R','JOB_DEMO_RETRY','');
  jobTick_(d2,at(10),demoExec,save);
  assert(d2.cursor===2&&d2.steps[1].attempts===2&&d2.steps[1].status==='DONE','retry success');
  jobTick_(d2,at(15),demoExec,save);
  assert(JSON.parse(jobOutput_(d2,at(15))[1]).retryCount===1,'retry history');
  const e=newJob_('E','JOB_DEMO_EXHAUST','',t);
  [0,5,10,15,20].forEach(m=>jobTick_(e,at(m),demoExec,save));
  const eo=jobOutput_(e,at(20)),er=JSON.parse(eo[1]);
  assert(eo[0]==='ERROR'&&er.outcome==='FAILED'&&er.steps[1].attempts===3,'retry exhaustion');
  assert(er.steps[2].status==='SKIPPED'&&er.retryCount===2,'exhausted dependency');
  const a=newJob_('A','JOB_DATA_AUDIT','',t);
  [0,5,10].forEach(m=>jobTick_(a,at(m),(c,state)=>jobExecute_(c,state,at(m),rows,mockQueue),save));
  assert(JSON.parse(jobOutput_(a,at(10))[1]).outcome==='BLOCKED'&&a.steps[2].status==='SKIPPED','durable quality gate');
  const dr=newJob_('D','JOB_DATA_REVIEW','',t);
  jobTick_(dr,t,(c,state)=>jobExecute_(c,state,t,rows,mockQueue),save);
  const dr2=restoreJob_(sealCheckpoint_(persisted),'D','JOB_DATA_REVIEW','');
  [5,10].forEach(m=>jobTick_(dr2,at(m),(c,state)=>jobExecute_(c,state,at(m),rows,missing),save));
  assert(dr2.steps[2].result.numeric[2].mean===25,'persisted aggregate snapshot across invocations');
  const interrupted=newJob_('I','JOB_SYSTEM_CHECK','',t);
  let intent;
  try{jobTick_(interrupted,t,()=>{throw new Error('must not execute');},state=>{intent=sealCheckpoint_(state);throw new Error('simulated interruption after intent');});}catch(e){}
  const recovered=restoreJob_(intent,'I','JOB_SYSTEM_CHECK','');
  assert(recovered.inFlight&&recovered.attempt===1,'intent survives interruption');
  let retryCalls=0;
  jobTick_(recovered,at(5),()=>{retryCalls++;return systemExec('VERSION');},save);
  assert(!recovered.inFlight&&recovered.nextAt===at(6)&&retryCalls===0,'recover interrupted attempt');
  jobTick_(recovered,at(10),()=>{retryCalls++;return systemExec('VERSION');},save);
  assert(recovered.cursor===1&&recovered.steps[0].attempts===2&&retryCalls===1,'resume interrupted step');
  let reject=false;try{restoreJob_(sealCheckpoint_(recovered),'OTHER','JOB_SYSTEM_CHECK','');}catch(e){reject=true;}
  assert(reject,'checkpoint identity');
  reject=false;try{newJob_('X','JOB_SYSTEM_CHECK','2026-12-08',t);}catch(e){reject=true;}
  assert(reject,'reject invalid schedule');
  const perm=newJob_('P','JOB_SYSTEM_CHECK','',t);
  jobTick_(perm,t,()=>{throw new Error('Permission denied');},save);
  assert(perm.steps[0].status==='ERROR'&&perm.steps[0].attempts===1&&!JSON.stringify(perm).includes('Permission denied'),'permanent error not retried');
  const st=schedulerStatus_([['J','JOB_SYSTEM_CHECK','PENDING','','',at(2),'']],t);
  assert(st.counts.scheduled===1&&st.counts.pending===1,'scheduler status');
  assert(!retryableJobError_(new Error('Daily quota exceeded'))&&!!retryableJobError_(new Error('Service temporarily unavailable')),'retry classification');
  const badRestore=(raw,id='J',command='JOB_SYSTEM_CHECK',schedule=at(2))=>{try{restoreJob_(raw,id,command,schedule);return false;}catch(e){return true;}};
  assert(digest_('abc')==='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad','known SHA-256 vector');
  const sealed=sealCheckpoint_(j);
  assert(openCheckpoint_(sealed).schema===2&&openCheckpoint_(sealed).id==='J','sealed roundtrip');
  assert(badRestore(sealed.replace(BRIDGE_VERSION,'0.6.9')),'reject altered payload');
  assert(badRestore(JSON.stringify(j)),'reject unsigned legacy checkpoint');
  const forged=JSON.parse(JSON.stringify(j));forged.events[0].attempt=2;
  assert(badRestore(sealCheckpoint_(forged)),'reject resealed invalid attempt trace');
  const wrongResult=JSON.parse(JSON.stringify(j));wrongResult.steps[0].result='bad';
  assert(badRestore(sealCheckpoint_(wrongResult)),'reject resealed failed gate');
  const invalidTime=JSON.parse(JSON.stringify(j));invalidTime.events[0].atUtc=t;
  assert(badRestore(sealCheckpoint_(invalidTime)),'reject pre-schedule event');
  assert(badRestore(sealCheckpoint_(j),'OTHER'),'reject checkpoint transplant');
  const ck=checkpointCheck_([['J','JOB_SYSTEM_CHECK','PENDING','','',at(2),sealed],['U','JOB_SYSTEM_CHECK','PENDING','','','',''],['X','JOB_SYSTEM_CHECK','PENDING','','','','bad']]);
  assert(ck.counts.verified===1&&ck.counts.uninitialized===1&&ck.counts.invalid===1,'checkpoint scan');
  assert(queueWithinLimit_(1000)&&queueWithinLimit_(1001)&&!queueWithinLimit_(-1),'historical queue remains readable');
  assert(boundedResult_(['DONE','a'.repeat(40001),t],t)[0]==='ERROR','result cap');
  assert(boundedResult_(['DONE','a'.repeat(40000),t],t)[0]==='DONE','result boundary');
  const fakeOps=(mode,formula='')=>({getRange:()=>({getValues:()=>[['Setting','Value'],['Worker mode',mode]],getFormulas:()=>[['',''],['',formula]]})});
  assert(opsMode_(fakeOps('RUN'))==='RUN'&&opsMode_(fakeOps('PAUSE'))==='PAUSE','maintenance control');
  assert(opsMode_(fakeOps('RUN','=1'))==='INVALID'&&opsMode_(fakeOps('unknown'))==='INVALID'&&opsMode_(null)==='INVALID','fail closed control');
  const os=opsStatus_(rows,{getParent:()=>({getSheetByName:()=>fakeOps('RUN')})});
  assert(os.mode==='RUN'&&os.limits.maxQueueRows===1000&&os.limits.maxBatch===20&&os.checkpoint.schema===2,'operational status');
  assert(openCheckpoint_(jobOutput_(j3,at(12))[4]).cursor===3,'terminal sealed checkpoint');
  console.log('77 assertions passed');
}

function processCommands() {
  const lock=LockService.getScriptLock();
  if(!lock.tryLock(1000))return {runtimeVersion:BRIDGE_VERSION,status:'BUSY',processed:0,deferred:0};
  const deadline=Date.now()+WORKER_BUDGET_MS;
  let ops=null,processed=0,deferred=0,workerStatus='OK',zblLease=null;
  try{
    const sheet=queueSheet_(),count=sheet.getLastRow()-1;
    ops=sheet.getParent().getSheetByName('Ops');
    try{zblLease=zblBeginLocked_();}catch(e){console.log('Zalo library isolated');}
    const mode=opsMode_(ops);
    if(mode!=='RUN'){workerStatus=mode==='PAUSE'?'PAUSED':'INVALID_CONTROL';return {runtimeVersion:BRIDGE_VERSION,status:workerStatus,processed,deferred};}
    if(!queueWithinLimit_(count)){workerStatus='QUEUE_LIMIT';return {runtimeVersion:BRIDGE_VERSION,status:workerStatus,processed,deferred};}
    const range=count?sheet.getRange(2,1,count,7):null,rows=range?range.getValues():[],formulas=range?range.getFormulas():[],seen=new Map();
    rows.forEach(row=>{if(typeof row[0]==='string'&&row[0])seen.set(row[0],(seen.get(row[0])||0)+1);});
    for(let i=0;i<rows.length&&processed<MAX_BATCH&&Date.now()<deadline;i++){
      try{
      const [id,command,status,result,timestamp,schedule,raw]=rows[i];
      if(status!=='PENDING')continue;
      if(opsMode_(ops)!=='RUN'){workerStatus='PAUSED_OR_INVALID_CONTROL';break;}
      const now=new Date().toISOString(),target=sheet.getRange(i+2,1,1,7);
      const unchanged=()=>JSON.stringify(target.getValues()[0])===JSON.stringify(rows[i])&&JSON.stringify(target.getFormulas()[0])===JSON.stringify(formulas[i]);
      if(!unchanged())continue;
      const invalid=formulas[i].some(Boolean)||typeof id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(id)||seen.get(id)!==1||result!==''||timestamp!=='';
      let output;
      if(invalid||(id.startsWith(NOW_PREFIX)&&command!==NOW_COMMAND)||(id.startsWith('ZALO-REQ-')&&command!==ZALO_REQ)||(id.startsWith('ZALO-REC-')&&command!==ZALO_REC)||(id.startsWith('ANDROID-REQ-')&&command!==ANDROID_REQ)||(id.startsWith('ANDROID-REC-')&&command!==ANDROID_REC))output=['ERROR','Invalid or duplicate queue entry',now];
      else if(command===ZALO_REQ||command===ZALO_REC)output=zaloExecute_(rows[i],rows,now);
      else if(command===ANDROID_REQ||command===ANDROID_REC)output=androidWorker_(rows[i],rows,formulas,sheet,now);
      else if(!isJob_(command)&&(schedule!==''||raw!==''))output=['ERROR','Scheduling fields reserved for JOB commands',now];
      else if(isJob_(command)){
        let j;
        try{
          if(schedule!==''&&!utc_(schedule))throw new Error('Invalid schedule');
          if(command==='JOB_OPS_REVIEW'&&!autoIdentity_(id,schedule))throw new Error('Invalid registered task identity');
          if(id.startsWith(NOW_PREFIX)&&command!==NOW_COMMAND)throw new Error('Reserved Run Now identity');
          if(command===NOW_COMMAND){
            if(!nowIdentity_(id,schedule,raw,now))throw new Error('Invalid Run Now identity');
            if(!autoMode_(ops)||rows.some(r=>r[1]===AUTO_COMMAND&&r[2]==='PENDING'))continue;
            // Already-admitted read-only work does not require a fresh append slot.
          }
          j=raw===''?newJob_(id,command,schedule,now):restoreJob_(raw,id,command,schedule);
        }catch(e){output=['ERROR','Invalid schedule or checkpoint; manual review required',now];}
        if(j){
          const save=(state,at)=>{
            const next=jobOutput_(state,at);
            if(next[4].length>CHECKPOINT_LIMIT||next[1].length>CHECKPOINT_LIMIT)throw new Error('Checkpoint size limit');
            if(!unchanged())throw new Error('Queue row changed during checkpoint');
            sheet.getRange(i+2,4,1,4).setNumberFormat('@');
            sheet.getRange(i+2,3,1,5).setValues([next]);
            SpreadsheetApp.flush();
            rows[i]=[id,command,...next];formulas[i]=['','','','','','',''];
          };
          try{
            drainReadyJob_(j,()=>new Date().toISOString(),
              ()=>processed<MAX_BATCH&&Date.now()<deadline&&opsMode_(ops)==='RUN'&&unchanged(),
              (c,state,at)=>jobExecute_(c,state,at,rows,sheet),save,()=>{processed++;});
            continue;
          }catch(e){
            if(e&&e.message==='Checkpoint size limit')output=['ERROR','Checkpoint size limit; retained last persisted checkpoint',now];
            else throw e;
          }
        }
      }else{
        try{output=executeCommand_(command,now,rows,sheet);}
        catch(e){output=['ERROR','Command execution failed',now];}
      }
      if(!unchanged())continue;
      output=boundedResult_(output,now);
      sheet.getRange(i+2,4,1,2).setNumberFormat('@');
      sheet.getRange(i+2,3,1,3).setValues([output]);
      rows[i]=[id,command,...output,schedule,rows[i][6]];processed++;
      }catch(e){deferred++;processed++;console.log('Queue row deferred; existing checkpoint preserved');}
    }
    if(workerStatus==='OK'&&deferred)workerStatus='ROW_ERRORS_DEFERRED';
    else if(workerStatus==='OK'&&processed>=MAX_BATCH)workerStatus='BATCH_LIMIT';
    else if(workerStatus==='OK'&&Date.now()>=deadline)workerStatus='TIME_BUDGET';
    SpreadsheetApp.flush();
    if(workerStatus==='OK'&&deadline-Date.now()>=60000&&opsMode_(ops)==='RUN'){try{relArchiveTick_(sheet.getParent(),ops,deadline);}catch(e){console.log('Archive isolated');}try{monTick_(sheet.getParent(),ops,deadline);}catch(e){console.log('Monitor isolated; inspect Ops monitor status');}try{autoTick_(sheet,ops,deadline);}catch(e){console.log('Orchestrator isolated; inspect Ops task status');}try{relHealth_(sheet,ops,deadline,rows,formulas);}catch(e){try{relHealthFallback_(sheet,ops);}catch(ignored){console.log('Health dashboard deferred');}}}
  }catch(e){workerStatus='WORKER_ERROR';throw e;}
  finally{
    try{
      opsTelemetry_(ops,workerStatus,processed,deferred);
      if(workerStatus==='OK'&&ops&&deadline-Date.now()>=60000&&opsMode_(ops)==='RUN'){
        try{zennyExecutionRelayLocked_(queueSheet_(),ops,deadline);}catch(e){console.log('Zenny relay isolated; inspect finite acceptance');}
      }
      if(zblLease&&workerStatus==='OK'&&ops&&Date.now()<deadline&&opsMode_(ops)==='RUN'){
        try{zblEndLocked_(queueSheet_(),ops,zblLease,new Date().toISOString());}
        catch(e){console.log('Zalo library isolated; no further action');}
      }
    }finally{lock.releaseLock();}
  }
  return {runtimeVersion:BRIDGE_VERSION,status:workerStatus,processed,deferred};
}

// Existing authenticated Apps Script editor / authorized invocation surface.
// Does not create a trigger, expose a web endpoint or grant new scopes.
function runWorkerNow(){return processCommands();}

function install() {
  const sheet = queueSheet_();
  processCommands();
  const existing = ScriptApp.getProjectTriggers().filter(
    t => t.getHandlerFunction() === 'processCommands');
  if (!existing.length) ScriptApp.newTrigger('processCommands').timeBased().everyMinutes(5).create();
  sheet.getParent().getSheetByName('Guide').getRange('B2')
    .setValue('Installed v1.1.12; verify SYSTEM_HEALTH via scheduled execution');
}

function uninstall() {
  const sheet = queueSheet_();
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'processCommands')
    .forEach(t => ScriptApp.deleteTrigger(t));
  sheet.getParent().getSheetByName('Guide').getRange('B2').setValue('Trigger removed by owner');
}


// v0.7 candidate: exact repository/workflow allowlist. No arbitrary URL, command or ref.
const GH_TARGETS=Object.freeze({
  fund:Object.freeze({repo:'khoa412729/Fundamentals',workflow:445008838,branch:'main',path:'.github/workflows/apps-script-ci.yml'}),
  rift:Object.freeze({repo:'khoa412729/Rift-suite',workflow:444998482,branch:'main',path:'.github/workflows/suite-yi-lab.yml'})
});
const GH_API='https://api.github.com/repos/';
const GH_API_VERSION='2026-03-10';
function ghNeed_(ok,msg){if(!ok)throw new Error(msg);}
function ghTarget_(key){ghNeed_(Object.prototype.hasOwnProperty.call(GH_TARGETS,key),'Unknown target');return GH_TARGETS[key];}
function ghDispatchStep_(c){return c==='GH_DISPATCH_FUND'||c==='GH_DISPATCH_RIFT';}
function ghProperties_(){return PropertiesService.getScriptProperties();}
function ghToken_(write){const s=ghProperties_().getProperty(write?'ACC_GITHUB_WRITE_TOKEN':'ACC_GITHUB_READ_TOKEN');ghNeed_(typeof s==='string'&&s.length>=20&&s.length<=512&&!/\s/.test(s),'GitHub credential not configured');return s;}
function ghRequest_(key,path,method,write,payload){
  ghNeed_(method==='get'&&write===false,'v0.8 monitoring-only; GitHub write disabled');
  const t=ghTarget_(key);
  const allowedGet=[ '/actions/workflows/'+t.workflow+'/runs?branch=main&per_page=1','/git/ref/heads/main','/actions/workflows/'+t.workflow ];
  const getOK=method==='get'&&(allowedGet.includes(path)||/^\/actions\/runs\/[1-9][0-9]{0,15}$/.test(path));
  const postOK=method==='post'&&write===true&&path==='/actions/workflows/'+t.workflow+'/dispatches'&&JSON.stringify(payload)==='{"ref":"main"}';
  ghNeed_(getOK||postOK,'Request outside allowlist');
  const options={method,headers:{Accept:'application/vnd.github+json',Authorization:'Bearer '+ghToken_(write),'X-GitHub-Api-Version':GH_API_VERSION},muteHttpExceptions:true,followRedirects:false,validateHttpsCertificates:true};
  if(postOK){options.contentType='application/json';options.payload=JSON.stringify(payload);}
  let response;
  try{response=UrlFetchApp.fetch(GH_API+t.repo+path,options);}
  catch(e){throw new Error(method==='post'?'Dispatch outcome uncertain':'GitHub read temporarily unavailable');}
  const code=response.getResponseCode();
  if(code!==200){
    if(method==='get'&&(code===429||code>=500&&code<=599))throw new Error('GitHub read temporarily unavailable');
    throw new Error(code===401?'GitHub authentication rejected':code===403?'GitHub permission or rate limit rejected':code===404?'GitHub target inaccessible':'GitHub read rejected');
  }
  const raw=response.getContentText();
  ghNeed_(typeof raw==='string'&&raw.length<=250000,'GitHub response size');
  try{return JSON.parse(raw);}catch(e){throw new Error('GitHub response invalid');}
}
function ghRunId_(id){return Number.isSafeInteger(id)&&id>0;}
function ghSha_(s){return typeof s==='string'&&/^[a-f0-9]{40}$/.test(s);}
function ghRun_(key,x,expected){
  const t=ghTarget_(key);
  ghNeed_(x&&ghRunId_(x.id)&&x.workflow_id===t.workflow&&x.repository?.full_name===t.repo&&x.head_branch===t.branch&&ghSha_(x.head_sha)&&Number.isSafeInteger(x.run_attempt)&&x.run_attempt>=1,'GitHub run identity mismatch');
  ghNeed_(['queued','in_progress','completed','waiting','requested','pending'].includes(x.status),'Unknown run status');
  ghNeed_(typeof x.created_at==='string'&&Number.isFinite(Date.parse(x.created_at))&&typeof x.updated_at==='string'&&Number.isFinite(Date.parse(x.updated_at)),'Invalid run timestamps');
  if(x.status==='completed')ghNeed_(['success','failure','cancelled','skipped','timed_out','action_required','neutral','stale','startup_failure'].includes(x.conclusion),'Missing terminal conclusion');
  else ghNeed_(x.conclusion==null,'Unexpected conclusion');
  if(expected)ghNeed_(x.id===expected.runId&&x.head_sha===expected.headSha&&x.event==='workflow_dispatch'&&x.run_attempt===1,'Dispatched run identity mismatch');
  return {repository:t.repo,workflowId:t.workflow,runId:x.id,branch:t.branch,headSha:x.head_sha,status:x.status,conclusion:x.conclusion??null,runAttempt:x.run_attempt,createdUtc:x.created_at,updatedUtc:x.updated_at};
}
function ghRead_(key){
  const t=ghTarget_(key),x=ghRequest_(key,'/actions/workflows/'+t.workflow+'/runs?branch=main&per_page=1','get',false);
  ghNeed_(x&&Array.isArray(x.workflow_runs)&&x.workflow_runs.length<=1,'Invalid workflow list');
  return x.workflow_runs.length?ghRun_(key,x.workflow_runs[0]):{repository:t.repo,workflowId:t.workflow,status:'NO_RUN',conclusion:null};
}
// A short-lived, one-job owner arm is installed directly in Script Properties. Queue cells never grant authority.
// Pre-consume each target before the POST; never blindly retry or reuse an ambiguous dispatch.
function ghArm_(j,key,now){
  const p=ghProperties_(),raw=p.getProperty('ACC_GITHUB_DISPATCH_ARM');
  ghNeed_(typeof raw==='string'&&raw.length<=1500,'Dispatch not armed');
  let a;try{a=JSON.parse(raw);}catch(e){throw new Error('Dispatch arm invalid');}
  ghNeed_(a&&Object.keys(a).sort().join(',')==='expiresUtc,fundReceipt,heads,jobId,used'&&a.jobId===j.id&&j.command==='JOB_GH_CROSS_CI'&&utc_(a.expiresUtc)&&Date.parse(a.expiresUtc)>Date.parse(now)&&Date.parse(a.expiresUtc)-Date.parse(now)<=3600000&&a.heads&&Object.keys(a.heads).sort().join(',')==='fund,rift'&&ghSha_(a.heads.fund)&&ghSha_(a.heads.rift)&&Array.isArray(a.used)&&a.used.every(x=>x==='fund'||x==='rift')&&new Set(a.used).size===a.used.length&&!a.used.includes(key)&&(key!=='rift'||a.used.includes('fund'))&&(a.fundReceipt===null||ghReceiptValid_(a.fundReceipt,'fund',a.heads.fund))&&(key!=='fund'||a.fundReceipt===null),'Dispatch authority absent, expired or consumed');
  return {p,a,raw};
}
function ghReceiptValid_(r,key,head){const t=ghTarget_(key);return !!r&&r.repository===t.repo&&r.workflowId===t.workflow&&ghRunId_(r.runId)&&r.headSha===head&&ghSha_(head)&&utc_(r.submittedUtc);}
function ghDispatch_(key,j,now){
  throw new Error('v0.8 monitoring-only; dispatch disabled');
  const t=ghTarget_(key),{p,a,raw}=ghArm_(j,key,now);
  if(key==='rift'){
    // Sheet checksums are not authentication. Require worker-owned receipt in Script Properties
    // and independently re-read the exact successful Fundamentals run before any dependent POST.
    const receipt=j.steps.find(x=>x.id==='dispatchfund'&&x.status==='DONE')?.result;
    ghNeed_(a.fundReceipt&&JSON.stringify(receipt)===JSON.stringify(a.fundReceipt),'Fundamentals receipt not reserved by worker');
    const checked=ghPoll_('fund',j);
    ghNeed_(ghGate_(checked,'fund'),'Fundamentals CI not successful');
  }
  // Contents read needed only for dispatch token to verify owner-approved branch SHA.
  const ref=ghRequest_(key,'/git/ref/heads/main','get',true);
  ghNeed_(ref?.ref==='refs/heads/main'&&ref.object?.type==='commit'&&ref.object.sha===a.heads[key],'Approved head changed');
  const wf=ghRequest_(key,'/actions/workflows/'+t.workflow,'get',true);
  ghNeed_(wf?.id===t.workflow&&wf.state==='active'&&wf.path===t.path,'Workflow unavailable');
  ghNeed_(p.getProperty('ACC_GITHUB_DISPATCH_ARM')===raw,'Dispatch arm changed');
  a.used.push(key);
  const consumed=JSON.stringify(a);p.setProperty('ACC_GITHUB_DISPATCH_ARM',consumed);
  ghNeed_(p.getProperty('ACC_GITHUB_DISPATCH_ARM')===consumed,'Dispatch reservation not persisted');
  const r=ghRequest_(key,'/actions/workflows/'+t.workflow+'/dispatches','post',true,{ref:'main'});
  ghNeed_(r&&ghRunId_(r.workflow_run_id),'Dispatch receipt missing; reconcile');
  const receipt={repository:t.repo,workflowId:t.workflow,runId:r.workflow_run_id,headSha:a.heads[key],submittedUtc:now};
  if(key==='fund'){
    ghNeed_(p.getProperty('ACC_GITHUB_DISPATCH_ARM')===consumed,'Dispatch arm changed after POST');
    a.fundReceipt=receipt;
    const updated=JSON.stringify(a);p.setProperty('ACC_GITHUB_DISPATCH_ARM',updated);
    ghNeed_(p.getProperty('ACC_GITHUB_DISPATCH_ARM')===updated,'Fundamentals receipt not persisted');
  }
  return receipt;
}
function ghPoll_(key,j){
  const t=ghTarget_(key),step=key==='fund'?'dispatchfund':'dispatchrift',receipt=j.steps.find(x=>x.id===step&&x.status==='DONE')?.result;
  ghNeed_(receipt&&receipt.repository===t.repo&&receipt.workflowId===t.workflow&&ghRunId_(receipt.runId)&&ghSha_(receipt.headSha)&&utc_(receipt.submittedUtc),'Missing exact dispatch receipt');
  const r=ghRun_(key,ghRequest_(key,'/actions/runs/'+receipt.runId,'get',false),receipt);
  ghNeed_(Date.parse(r.createdUtc)>=Date.parse(receipt.submittedUtc)-1000,'Run predates dispatch');
  // Existing retry budget is reused for observation only. Never resend a POST.
  if(r.status!=='completed')throw new Error('GitHub run temporarily unavailable');
  return r;
}
function ghGate_(v,key){const t=ghTarget_(key);return !!v&&v.repository===t.repo&&v.workflowId===t.workflow&&ghRunId_(v.runId)&&ghSha_(v.headSha)&&v.status==='completed'&&v.conclusion==='success'&&v.runAttempt===1;}
// Owner runs this function once in editor after source promotion; does not install or process jobs.
// Returns only safe booleans to execution log, not token values or external response bodies.
function authorizeGithubBridge(){
  queueSheet_();
  const ready={runtimeVersion:BRIDGE_VERSION,readConfigured:!!ghProperties_().getProperty('ACC_GITHUB_READ_TOKEN'),writeConfigured:!!ghProperties_().getProperty('ACC_GITHUB_WRITE_TOKEN')};
  // Explicitly exercise UrlFetch authorization using a fixed GET only, with read token.
  // No dispatch; any error is sanitized.
  if(!ready.readConfigured)throw new Error('Configure read token in Script Properties first');
  try{ghRead_('fund');ghRead_('rift');}catch(e){throw new Error('GitHub read authorization or connectivity failed');}
  console.log(JSON.stringify({...ready,readProbe:'PASS'}));
}
function ghJobStep_(c,j,now){
  switch(c){
    case 'GH_READ_FUND': return ghRead_('fund');
    case 'GH_READ_RIFT': return ghRead_('rift');
    case 'GH_DISPATCH_FUND':return ghDispatch_('fund',j,now);
    case 'GH_DISPATCH_RIFT':return ghDispatch_('rift',j,now);
    case 'GH_POLL_FUND':return ghPoll_('fund',j);
    case 'GH_POLL_RIFT':return ghPoll_('rift',j);
    default:throw new Error('Unknown GitHub job step');
  }
}

// Autonomous read-only monitoring. All writes are to the bound workbook. Worker owns Monitor rows.
const MON_HEADERS=['Attempt ID','Target','Slot UTC','Started UTC','State','Receipt JSON','SHA-256'];
const MON_SLOT=1800000,MON_MAX_ROWS=5000,MON_DAILY_GETS=240,MON_RETRY=[300000,600000],MON_TARGETS=['fund','rift'];
function monAssert_(ok){if(!ok)throw Error('Monitor integrity or control invalid');}
function monMode_(ops){
  const r=ops.getRange(9,1,1,2),v=r.getValues()[0],f=r.getFormulas()[0];
  return !f.some(Boolean)&&v[0]==='Monitor mode'&&v[1]==='ON'?'ON':'OFF';
}
function monStatus_(ops,status){ops.getRange(10,2,1,1).setNumberFormat('@').setValues([[status]]);SpreadsheetApp.flush();}
function monSlot_(now){return new Date(Math.floor(Date.parse(now)/MON_SLOT)*MON_SLOT).toISOString();}
function monId_(key,slot,n){return key+'-'+slot.replace(/[^0-9]/g,'')+'-'+n;}
function monFingerprint_(v){return digest_(JSON.stringify([v.repository,v.workflowId,v.runId??null,v.runAttempt??null,v.headSha??null,v.status,v.conclusion]));}
function monRow_(id,key,slot,started,state,receipt){
 const raw=JSON.stringify(receipt);const r=[id,key,slot,started,state,raw];return [...r,digest_(JSON.stringify(r))];
}
function monValidate_(rows,now,seed=null){
 const seen=new Set(),attempts=new Map(),last=new Map(seed?Object.entries(seed.last):[]);let reserved=seed&&seed.day===now.slice(0,10)?seed.reserved:0,cut=seed?seed.cut:'';
 for(const r of rows){
  monAssert_(r.length===7&&r.every(x=>typeof x==='string')&&r[5].length<=8000&&r[6]===digest_(JSON.stringify(r.slice(0,6))));
  const [id,key,slot,start,state,raw]=r,receipt=JSON.parse(raw),group=key+slot,n=(attempts.get(group)||[]).length+1;
  monAssert_((!seed||slot>seed.cut)&&slot>=cut);cut=slot;
  monAssert_(MON_TARGETS.includes(key)&&utc_(slot)&&utc_(start)&&slot===monSlot_(start)&&Date.parse(start)<=Date.parse(now)&&id===monId_(key,slot,n)&&!seen.has(id)&&n<=3&&['RESERVED','VERIFIED','RETRY','EXCEPTION'].includes(state));
  const groupRows=attempts.get(group)||[],prev=groupRows[groupRows.length-1];
  monAssert_(!prev||prev[4]==='RETRY'&&Date.parse(start)>=Date.parse(prev[3])+MON_RETRY[n-2]);
  if(state==='RESERVED')monAssert_(receipt.reservedGets===2&&Object.keys(receipt).length===1);
  else {
   monAssert_(receipt.reservedGets===2&&utc_(receipt.finishedUtc)&&Date.parse(receipt.finishedUtc)>=Date.parse(start)&&Date.parse(receipt.finishedUtc)<=Date.parse(now));
   if(state==='VERIFIED'){
    const v=receipt.observation,t=ghTarget_(key);
    monAssert_(v&&v.repository===t.repo&&v.workflowId===t.workflow&&receipt.fingerprint===monFingerprint_(v)&&receipt.change===(last.get(key)===receipt.fingerprint?'UNCHANGED':last.has(key)?'CHANGED':'INITIAL'));
    monAssert_(receipt.outcome===(v.status==='NO_RUN'?'NO_RUN':v.status!=='completed'?'IN_PROGRESS':v.conclusion==='success'?'SUCCESS':'CI_EXCEPTION'));
    last.set(key,receipt.fingerprint);
   }else monAssert_(['TRANSIENT','PERMANENT','INTERRUPTED'].includes(receipt.reason)&&(state!=='RETRY'||receipt.reason==='TRANSIENT'&&n<3));
  }
  seen.add(id);attempts.set(group,[...(attempts.get(group)||[]),r]);if(start.slice(0,10)===now.slice(0,10))reserved+=2;
 }
 return {attempts,last,reserved};
}
function monRead_(key){
 const v=ghRead_(key);
 // No run is an observation, not a successful CI. Corroborate absence by a second list GET.
 const exact=v.status==='NO_RUN'?ghRead_(key):ghRun_(key,ghRequest_(key,'/actions/runs/'+v.runId,'get',false));
 if(JSON.stringify(v)!==JSON.stringify(exact))throw Error('GitHub run temporarily unavailable');
 if(v.status!=='NO_RUN')monAssert_(Date.parse(v.updatedUtc)>=Date.parse(v.createdUtc));
 return v;
}
function monTick_(book,ops,deadline){
 let stage='CONTROL';
 try{
  if(monMode_(ops)!=='ON'||opsMode_(ops)!=='RUN')return;
  stage='LEDGER_SCHEMA';const sheet=book.getSheetByName('Monitor');monAssert_(sheet&&sheet.getLastRow()>=1);
  const range=sheet.getRange(1,1,sheet.getLastRow(),7),all=range.getValues();
  monAssert_(!range.getFormulas().some(r=>r.some(Boolean))&&JSON.stringify(all[0])===JSON.stringify(MON_HEADERS));
  const rows=all.slice(1),now=new Date().toISOString();
  stage='LEDGER_VERIFY';const seed=relSeed_(book,rows,now);let state=monValidate_(rows,now,seed);
  // Recover uncertain reservations without issuing another GET for that attempt.
  for(let i=0;i<rows.length;i++)if(rows[i][4]==='RESERVED'){
   stage='RECOVERY';const r=rows[i],closed=monRow_(...r.slice(0,4),'EXCEPTION',{reservedGets:2,finishedUtc:now,reason:'INTERRUPTED'});
   sheet.getRange(i+2,1,1,7).setNumberFormat('@').setValues([closed]);SpreadsheetApp.flush();rows[i]=closed;
  }
  state=monValidate_(rows,now,seed);
  let work=0;
  for(const key of MON_TARGETS){
   if(opsMode_(ops)!=='RUN'||monMode_(ops)!=='ON'||deadline-Date.now()<60000)break;
   const start=new Date().toISOString(),slot=monSlot_(start),prior=state.attempts.get(key+slot)||[],n=prior.length+1,p=prior[prior.length-1];
   if(p&&(p[4]!=='RETRY'||n>3||Date.parse(start)<Date.parse(p[3])+MON_RETRY[n-2]))continue;
   if(monCircuitOpen_(rows,key,start))continue;
   if(!ownerAppendAllowed_('ACC_MAX_MONITOR_ROWS',rows.length)){monStatus_(ops,'LEDGER_OWNER_CAPACITY');return;}
   // Count reserved calls, not successful responses. Day boundary recomputed before each reservation.
   state=monValidate_(rows,start,seed);
   if(state.reserved+2>MON_DAILY_GETS){monStatus_(ops,'DAILY_BUDGET_EXHAUSTED');return;}
   stage='RESERVE';ensureAppendRow_(sheet,rows.length+2);const id=monId_(key,slot,n),r=monRow_(id,key,slot,start,'RESERVED',{reservedGets:2}),dest=sheet.getRange(rows.length+2,1,1,7);
   monAssert_(dest.getValues()[0].every(v=>v==='')&&!dest.getFormulas()[0].some(Boolean));
   dest.setNumberFormat('@').setValues([r]);SpreadsheetApp.flush();
   monAssert_(JSON.stringify(dest.getValues()[0])===JSON.stringify(r));rows.push(r);
   stage='READ';let outcome,receipt;
   try{
    const v=monRead_(key),fingerprint=monFingerprint_(v);
    outcome='VERIFIED';receipt={reservedGets:2,finishedUtc:new Date().toISOString(),observation:v,fingerprint,change:state.last.get(key)===fingerprint?'UNCHANGED':state.last.has(key)?'CHANGED':'INITIAL',outcome:v.status==='NO_RUN'?'NO_RUN':v.status!=='completed'?'IN_PROGRESS':v.conclusion==='success'?'SUCCESS':'CI_EXCEPTION'};
   }catch(e){
    const transient=e&&e.message==='GitHub read temporarily unavailable'||e&&e.message==='GitHub run temporarily unavailable';
    outcome=transient&&n<3?'RETRY':'EXCEPTION';receipt={reservedGets:2,finishedUtc:new Date().toISOString(),reason:transient?'TRANSIENT':'PERMANENT',diagnostic:relDiagnostic_(e)};
   }
   stage='CLOSE';const closed=monRow_(id,key,slot,start,outcome,receipt);
   monAssert_(JSON.stringify(dest.getValues()[0])===JSON.stringify(r));dest.setValues([closed]);SpreadsheetApp.flush();
   monAssert_(JSON.stringify(dest.getValues()[0])===JSON.stringify(closed));rows[rows.length-1]=closed;work++;
   state=monValidate_(rows,new Date().toISOString(),seed);
  }
  // Status summarizes each target's latest attempt, including older unresolved exceptions.
  const summary=MON_TARGETS.map(k=>{const matches=rows.filter(x=>x[1]===k),r=matches[matches.length-1];return k+':'+(r?r[4]==='VERIFIED'?JSON.parse(r[5]).outcome:r[4]:'NO_OBSERVATION');}).join(' ');
  stage='STATUS';const breakers=MON_TARGETS.filter(k=>monCircuitOpen_(rows,k,new Date().toISOString()));monStatus_(ops,(work?'CHECKED ':'NO_NEW_ATTEMPT ')+summary+(breakers.length?' CIRCUIT_OPEN:'+breakers.join(','):'')+(rows.length>=4500?' CAPACITY_WARNING':''));
 }catch(e){try{monStatus_(ops,'MONITOR_ERROR:'+stage);}catch(ignored){console.log('Monitor status write failed at '+stage);}}
}

// Registered operations plan. Existing Job Engine persists intent, dependency state and terminal receipt.
// One job per UTC day; no extra GitHub calls and no arbitrary runtime plan from cells.
const AUTO_COMMAND='JOB_OPS_REVIEW',AUTO_PREFIX='AUTO-V09-',AUTO_QUEUE_SOFT=900,AUTO_MON_SOFT=4500,AUTO_FRESH_MS=40*60000;
function autoIdentity_(id,schedule){return utc_(schedule)&&schedule.slice(11)==='00:00:00.000Z'&&id===AUTO_PREFIX+schedule.slice(0,10).replace(/-/g,'');}
// Owner-requested one-off read-only review: one deterministic identity per UTC day.
// Empty schedule means run at next eligible worker tick. An existing checkpoint may resume across midnight.
const NOW_COMMAND='JOB_OPS_REVIEW_NOW',NOW_PREFIX='NOW-OPS-';
function nowIdentity_(id,schedule,raw,now){
 if(schedule!==''||!utc_(now))return false;
 const created=raw===''?now:openCheckpoint_(raw).createdAt;
 return utc_(created)&&Date.parse(created)<=Date.parse(now)&&id===NOW_PREFIX+created.slice(0,10).replace(/-/g,'');
}
function monCircuitOpen_(rows,key,now){const r=rows.filter(x=>x[1]===key),last=r[r.length-1];return !!last&&last[4]==='EXCEPTION'&&Date.parse(now)-Date.parse(JSON.parse(last[5]).finishedUtc)<3600000;}
function opsMonitorRows_(book,now){
 const sheet=book.getSheetByName('Monitor'),n=sheet&&sheet.getLastRow();
 monAssert_(n>=1);
 const range=sheet.getRange(1,1,n,7),v=range.getValues();
 monAssert_(JSON.stringify(v[0])===JSON.stringify(MON_HEADERS)&&!range.getFormulas().some(r=>r.some(Boolean)));
 const rows=v.slice(1);monValidate_(rows,now,relSeed_(book,rows,now));return rows;
}
function opsMonitorSnapshot_(book,now){
 const rows=opsMonitorRows_(book,now);
 const targets=MON_TARGETS.map(key=>{
  const matches=rows.filter(r=>r[1]===key),r=matches[matches.length-1];
  if(!r||r[4]!=='VERIFIED')return {target:key,state:r?r[4]:'MISSING'};
  const x=JSON.parse(r[5]);return {target:key,state:r[4],attemptId:r[0],slotUtc:r[2],finishedUtc:x.finishedUtc,hash:r[6],outcome:x.outcome,observation:x.observation};
 });
 return {asOfUtc:now,targets};
}
function opsMonGate_(v){
 if(!v||!utc_(v.asOfUtc)||!Array.isArray(v.targets)||v.targets.length!==2)return false;
 return v.targets.every((x,i)=>{
  const key=MON_TARGETS[i],t=ghTarget_(key),o=x&&x.observation;
  return x&&x.target===key&&x.state==='VERIFIED'&&x.outcome==='SUCCESS'&&utc_(x.slotUtc)&&utc_(x.finishedUtc)&&Date.parse(x.finishedUtc)>=Date.parse(x.slotUtc)&&Date.parse(v.asOfUtc)-Date.parse(x.finishedUtc)>=0&&Date.parse(v.asOfUtc)-Date.parse(x.finishedUtc)<=AUTO_FRESH_MS&&typeof x.attemptId==='string'&&[1,2,3].some(n=>x.attemptId===monId_(key,x.slotUtc,n))&&/^[a-f0-9]{64}$/.test(x.hash)&&o&&o.repository===t.repo&&o.workflowId===t.workflow&&o.status==='completed'&&o.conclusion==='success'&&ghRunId_(o.runId)&&ghSha_(o.headSha)&&o.branch==='main';
 });
}
function opsCapacity_(sheet,now){const rows=opsMonitorRows_(sheet.getParent(),now);return {asOfUtc:now,queueRows:sheet.getLastRow()-1,monitorRows:rows.length,queueSoft:AUTO_QUEUE_SOFT,monitorSoft:AUTO_MON_SOFT,capacityPolicy:'OWNER_APPEND_V1'};}
function opsCapacityGate_(v,version=BRIDGE_VERSION){
 if(!v||!utc_(v.asOfUtc)||v.queueSoft!==AUTO_QUEUE_SOFT||v.monitorSoft!==AUTO_MON_SOFT||!queueWithinLimit_(v.queueRows)||!queueWithinLimit_(v.monitorRows))return false;
 // Historical checkpoints retain their original gate semantics. New capacity snapshots report findings without blocking read-only review.
 return (version===BRIDGE_VERSION&&v.capacityPolicy==='OWNER_APPEND_V1')||(v.capacityPolicy===undefined&&v.queueRows<AUTO_QUEUE_SOFT&&v.monitorRows<AUTO_MON_SOFT);
}
function autoMode_(ops){const r=ops.getRange(11,1,1,2),v=r.getValues()[0];return !r.getFormulas()[0].some(Boolean)&&v[0]==='Task mode'&&v[1]==='ON';}
function autoStatus_(ops,s){ops.getRange(12,2,1,1).setNumberFormat('@').setValues([[s]]);SpreadsheetApp.flush();}
function autoTerminal_(r){
 if(r[2]==='PENDING')return 'ACTIVE';
 if(!['DONE','ERROR'].includes(r[2]))throw Error('Invalid task state');
 // Terminal errors without a sealed checkpoint are visible failures, never successes.
 if(r[2]==='ERROR')return 'FAILED';
 const j=openCheckpoint_(r[6]),out=JSON.parse(r[3]),plan=jobPlan_(AUTO_COMMAND,j.version);
 if(j.id!==r[0]||j.command!==AUTO_COMMAND||j.schedule!==r[5]||!['0.9.0','1.0.0','1.1.0','1.1.1','1.1.2','1.1.3','1.1.4','1.1.5','1.1.6','1.1.7','1.1.8','1.1.9','1.1.10','1.1.11',BRIDGE_VERSION].includes(j.version)||j.cursor!==plan.length||j.inFlight||!checkpointTraceValid_(j,plan)||JSON.stringify(jobOutput_(j,r[4]))!==JSON.stringify(r.slice(2)))throw Error('Invalid terminal task receipt');
 return out.outcome;
}
function dailyReviewRecovery_(status,rows,formulas,now){
 const m=/^(AUTO-V09-([0-9]{8})) BLOCKED$/.exec(status);
 if(!m||!utc_(now)||!Array.isArray(rows)||!Array.isArray(formulas)||rows.length!==formulas.length)return null;
 const pick=id=>{const a=rows.map((r,i)=>({r,i})).filter(x=>x.r[0]===id);return a.length===1&&!formulas[a[0].i].some(Boolean)?a[0].r:null;};
 try{
  const old=pick(m[1]),fresh=pick('NOW-OPS-'+m[2]);
  if(!old||!fresh||old[1]!==AUTO_COMMAND||!autoIdentity_(old[0],old[5])||autoTerminal_(old)!=='BLOCKED'||fresh[1]!==NOW_COMMAND||fresh[2]!=='DONE'||fresh[5]!=='')return null;
  const a=openCheckpoint_(old[6]),j=openCheckpoint_(fresh[6]),out=JSON.parse(fresh[3]),plan=jobPlan_(NOW_COMMAND,j.version);
  // Only a monitor-only transient failure can be reconciled by a later successful read-only review.
  const mon=a.steps.find(x=>x.id==='monitor'),review=a.steps.find(x=>x.id==='review');
  if(!mon||mon.status!=='BLOCKED'||!review||review.status!=='DONE'||!review.result.findings.length||!review.result.findings.every(x=>MON_TARGETS.includes(x.target)&&x.code==='EXCEPTION:TRANSIENT_HTTP'))return null;
  if(!plan||j.schema!==2||j.id!==fresh[0]||j.command!==NOW_COMMAND||j.schedule!==''||!nowIdentity_(fresh[0],'',fresh[6],now)||!['1.1.6','1.1.7','1.1.8','1.1.9','1.1.10','1.1.11',BRIDGE_VERSION].includes(j.version)||j.cursor!==plan.length||j.inFlight||!checkpointTraceValid_(j,plan)||JSON.stringify(jobOutput_(j,fresh[4]))!==JSON.stringify(fresh.slice(2)))return null;
  if(out.outcome!=='COMPLETED'||!utc_(fresh[4])||Date.parse(fresh[4])<=Date.parse(old[4])||Date.parse(fresh[4])>Date.parse(now)||!j.steps.some(x=>x.id==='review'&&x.status==='DONE'&&x.result.classification==='NO_CURRENT_FINDINGS'&&Array.isArray(x.result.findings)&&x.result.findings.length===0))return null;
  return {status:status+'; RECOVERED '+fresh[0],receiptId:fresh[0],finishedUtc:fresh[4]};
 }catch(e){return null;}
}
function autoTick_(sheet,ops,deadline){
 let stage='CONTROL';
 try{
  if(opsMode_(ops)!=='RUN'||!autoMode_(ops)||deadline-Date.now()<60000)return;
  stage='QUEUE';const n=sheet.getLastRow()-1;
  const range=n?sheet.getRange(2,1,n,7):null,rows=range?range.getValues():[],formulas=range?range.getFormulas():[],seen=new Set();
  const registered=rows.filter(r=>r[1]===AUTO_COMMAND||String(r[0]).startsWith(AUTO_PREFIX));
  for(const r of registered){const i=rows.indexOf(r);if(formulas[i].some(Boolean)||r[1]!==AUTO_COMMAND||!autoIdentity_(r[0],r[5])||seen.has(r[0]))throw Error('Invalid task registry');seen.add(r[0]);}
  const now=new Date().toISOString(),schedule=now.slice(0,10)+'T00:00:00.000Z',id=AUTO_PREFIX+schedule.slice(0,10).replace(/-/g,'');
  if(registered.some(r=>Date.parse(r[5])>Date.parse(schedule)))throw Error('Future task identity');
  const existing=registered.find(r=>r[0]===id);
  if(existing){autoStatus_(ops,id+' '+autoTerminal_(existing));return;}
  if(registered.some(r=>r[2]==='PENDING')){autoStatus_(ops,'PREVIOUS_TASK_ACTIVE');return;}
  if(rows.some(r=>r[1]===NOW_COMMAND&&r[2]==='PENDING')){autoStatus_(ops,'RUN_NOW_ACTIVE');return;}
  const history=registered.slice().sort((a,b)=>a[5].localeCompare(b[5])).slice(-3).map(autoTerminal_);
  if(history.length===3&&history.every(x=>x!=='COMPLETED')){autoStatus_(ops,'TASK_CIRCUIT_OPEN_REVIEW_REQUIRED');return;}
  stage='CAPACITY';if(!opsCapacityGate_(opsCapacity_(sheet,now))){autoStatus_(ops,'CAPACITY_MONITOR');return;}
  stage='ADMISSION';if(!ownerAppendAllowed_('ACC_MAX_QUEUE_ROWS',n)){autoStatus_(ops,'CAPACITY_QUEUE_OWNER');return;}
  ensureAppendRow_(sheet,n+2);const dest=sheet.getRange(n+2,1,1,7),row=[id,AUTO_COMMAND,'PENDING','','',schedule,''];
  if(sheet.getLastRow()!==n+1||dest.getValues()[0].some(v=>v!=='')||dest.getFormulas()[0].some(Boolean)||opsMode_(ops)!=='RUN'||!autoMode_(ops))throw Error('Admission changed');
  dest.setNumberFormat('@').setValues([row]);SpreadsheetApp.flush();
  if(JSON.stringify(dest.getValues()[0])!==JSON.stringify(row))throw Error('Admission readback');
  autoStatus_(ops,id+' SCHEDULED');
 }catch(e){try{autoStatus_(ops,'TASK_ERROR:'+stage);}catch(ignored){console.log('Task status deferred');}}
}

// Bounded archive: append immutable checksum envelope, verify readback, then remove exact prefix.
// Only whole expired slots are eligible; latest per-target receipts stay active. Daily quota and fingerprint seed retained.
const REL_HEADER=['Chunk ID','Previous SHA-256','Payload JSON','SHA-256'];
const REL_MAX_CHUNKS=2000,REL_BATCH=32,REL_MIN_BATCH=16,REL_AGE=7200000,REL_MAX_PAYLOAD=35000;
const REL_HEALTH=['Runtime version','Worker observed UTC','Active monitor rows','Archived chunks','Archived attempts','Reserved GETs UTC day','Fundamentals latest','Rift-suite latest','Daily task status','Archive status','Exception inbox','Soak first UTC','Soak last UTC','Soak observed cycles','Soak gap count','Soak status','Queue rows','Archive audit','Soak exception cycles'];
function relDiagnostic_(e){
 const m=e&&e.message;
 return m==='GitHub credential not configured'?'CREDENTIAL_MISSING':m==='GitHub authentication rejected'?'AUTH_REJECTED':m==='GitHub permission or rate limit rejected'?'ACCESS_OR_RATE_LIMIT':m==='GitHub target inaccessible'?'TARGET_INACCESSIBLE':m==='GitHub read temporarily unavailable'?'TRANSIENT_HTTP':m==='GitHub run temporarily unavailable'?'OBSERVATION_CHANGED':'READ_REJECTED';
}
function relMode_(ops){const r=ops.getRange(13,1,1,2),v=r.getValues()[0];return !r.getFormulas()[0].some(Boolean)&&v[0]==='Reliability mode'&&v[1]==='ON';}
function relStatus_(ops,s){ops.getRange(14,2,1,1).setNumberFormat('@').setValues([[s]]);SpreadsheetApp.flush();}
function relRead_(sheet,r,c,n,w){const a=sheet.getRange(r,c,n,w),v=a.getValues();monAssert_(!a.getFormulas().some(x=>x.some(Boolean)));return v;}
function relArchive_(book){const sh=book.getSheetByName('MonitorArchive');if(!sh)return null;const n=sh.getLastRow();monAssert_(n>=1&&JSON.stringify(relRead_(sh,1,1,1,4)[0])===JSON.stringify(REL_HEADER));return sh;}
function relEmpty_(){return {cut:'',last:{},day:'',reserved:0,total:0};}
function relSeedValid_(v){return v&&typeof v.cut==='string'&&(v.cut===''||utc_(v.cut))&&v.last&&Object.keys(v.last).every(k=>MON_TARGETS.includes(k)&&/^[a-f0-9]{64}$/.test(v.last[k]))&&typeof v.day==='string'&&(v.day===''||/^\d{4}-\d{2}-\d{2}$/.test(v.day))&&Number.isInteger(v.reserved)&&v.reserved>=0&&v.reserved<=MON_DAILY_GETS&&Number.isInteger(v.total)&&v.total>=0;}
function relAfter_(before,rows,now){
 monAssert_(relSeedValid_(before)&&rows.length>0&&rows.length<=REL_BATCH&&rows.every(r=>r[4]!=='RESERVED'));
 const state=monValidate_(rows,now,before),end=rows[rows.length-1],day=end[3].slice(0,10);
 return {cut:end[2],last:Object.fromEntries(state.last),day,reserved:(before.day===day?before.reserved:0)+2*rows.filter(r=>r[3].slice(0,10)===day).length,total:before.total+rows.length};
}
function relChunk_(before,previous,rows,now){
 const after=relAfter_(before,rows,now),raw=JSON.stringify({before,after,rows});
 monAssert_(raw.length<=REL_MAX_PAYLOAD&&relSeedValid_(after));
 const r=['ARC-'+rows[0][0],previous,raw];return [...r,digest_(JSON.stringify(r))];
}
function relDecode_(r,now){
 monAssert_(r.length===4&&r.every(v=>typeof v==='string')&&r[2].length<=REL_MAX_PAYLOAD&&r[3]===digest_(JSON.stringify(r.slice(0,3))));
 const p=JSON.parse(r[2]);monAssert_(JSON.stringify(relChunk_(p.before,r[1],p.rows,now))===JSON.stringify(r));return p;
}
function relTail_(book,now){
 const sh=relArchive_(book);if(!sh||sh.getLastRow()===1)return {sh,count:0,seed:relEmpty_(),hash:'',rows:[]};
 const n=sh.getLastRow(),start=Math.max(2,n-1),tail=relRead_(sh,start,1,n-start+1,4),r=tail[tail.length-1],p=relDecode_(r,now);
 if(n===2)monAssert_(r[1]===''&&JSON.stringify(p.before)===JSON.stringify(relEmpty_()));
 else {const prev=tail[0],q=relDecode_(prev,now);monAssert_(r[1]===prev[3]&&JSON.stringify(q.after)===JSON.stringify(p.before));}
 return {sh,count:n-1,seed:p.after,hash:r[3],rows:p.rows,previous:r[1]};
}
function relOverlap_(rows,t){
 if(!t.rows.length)return false;
 const overlap=rows.some(r=>r[2]<=t.seed.cut);
 if(overlap)monAssert_(rows.length>=t.rows.length&&JSON.stringify(rows.slice(0,t.rows.length))===JSON.stringify(t.rows)&&rows.slice(t.rows.length).every(r=>r[2]>t.seed.cut));
 return overlap;
}
const REL_HEAD='ACC_REL_ARCHIVE_HEAD_V1',REL_AUDIT='ACC_REL_ARCHIVE_AUDIT_V1',REL_AUDIT_BLOCK='ACC_REL_ARCHIVE_AUDIT_BLOCK_V1';
function relHead_(t){return JSON.stringify({count:t.count,hash:t.hash});}
function relCheckHead_(t,rows,allowAdopt){
 const p=ghProperties_(),raw=p.getProperty(REL_HEAD);
 monAssert_(!p.getProperty(REL_AUDIT_BLOCK));
 if(!t.count){monAssert_(!raw||raw===relHead_(t));return;}
 if(raw===relHead_(t))return;
 // Only adopt the one next chunk if the copied prefix still exists byte-for-byte.
 const previous=raw?JSON.parse(raw):{count:0,hash:''};
 monAssert_(allowAdopt&&previous.count===t.count-1&&previous.hash===t.previous&&relOverlap_(rows,t));
 p.setProperty(REL_HEAD,relHead_(t));monAssert_(p.getProperty(REL_HEAD)===relHead_(t));
}
function relSeedFromTail_(t,rows){relCheckHead_(t,rows,false);monAssert_(!relOverlap_(rows,t));return t.count?t.seed:null;}
function relSeed_(book,rows,now){return relSeedFromTail_(relTail_(book,now),rows);}
function relAudit_(t,now){
 const props=ghProperties_();
 monAssert_(!props.getProperty(REL_AUDIT_BLOCK));
 if(!t.count)return 'EMPTY';
 const raw=props.getProperty(REL_AUDIT),old=raw?JSON.parse(raw):null;
 let state=old||{cursor:0,hash:'',seed:relEmpty_(),verifiedUtc:''};
 try{
  monAssert_(Number.isInteger(state.cursor)&&state.cursor>=0&&state.cursor<=t.count&&relSeedValid_(state.seed));
  if(state.cursor===t.count){monAssert_(state.hash===t.hash&&JSON.stringify(state.seed)===JSON.stringify(t.seed));state={cursor:0,hash:'',seed:relEmpty_(),verifiedUtc:state.verifiedUtc};}
  const n=Math.min(4,t.count-state.cursor),rows=relRead_(t.sh,state.cursor+2,1,n,4);
  for(const r of rows){const q=relDecode_(r,now);monAssert_(r[1]===state.hash&&JSON.stringify(q.before)===JSON.stringify(state.seed));state.cursor++;state.hash=r[3];state.seed=q.after;}
  if(state.cursor===t.count){monAssert_(state.hash===t.hash&&JSON.stringify(state.seed)===JSON.stringify(t.seed));state.verifiedUtc=now;}
  props.setProperty(REL_AUDIT,JSON.stringify(state));
  return state.cursor===t.count?'FULL_CHAIN_VERIFIED '+state.verifiedUtc:'AUDIT '+state.cursor+'/'+t.count;
 }catch(e){props.setProperty(REL_AUDIT_BLOCK,'REVIEW_REQUIRED');throw Error('Archive audit blocked');}
}
function relPrefix_(rows,now,first){
 let n=0,eligible=0;
 for(let i=0;i<Math.min(rows.length,REL_BATCH);i++){
  const r=rows[i];if(r[4]==='RESERVED'||Date.parse(now)-Date.parse(r[3])<REL_AGE)break;
  // A slot must be moved as a unit; leave a more recent receipt for each target.
  const rest=rows.slice(i+1);
  if(rest.length&&rest[0][2]>r[2]&&MON_TARGETS.every(k=>rest.some(x=>x[1]===k))){eligible=i+1;if(JSON.stringify(rows.slice(0,i+1)).length<REL_MAX_PAYLOAD-2000)n=i+1;}
 }
 return n>0&&(first||eligible>=REL_MIN_BATCH)?n:0;
}
function relActive_(book){const sh=book.getSheetByName('Monitor'),n=sh&&sh.getLastRow();monAssert_(n>=1);const all=relRead_(sh,1,1,n,7);monAssert_(JSON.stringify(all[0])===JSON.stringify(MON_HEADERS));return {sh,rows:all.slice(1)};}
function relPrune_(book,ops,active,t,now){
 const n=t.rows.length;monAssert_(n>0&&relOverlap_(active.rows,t)&&JSON.stringify(relRead_(active.sh,2,1,n,7))===JSON.stringify(t.rows)&&opsMode_(ops)==='RUN'&&relMode_(ops));
 // Confirm copied bytes immediately before removing exact duplicate rows. No unverified deletion.
 const tail=relTail_(book,now);monAssert_(tail.hash===t.hash&&JSON.stringify(tail.rows)===JSON.stringify(t.rows));relCheckHead_(tail,active.rows,false);
 monValidate_(active.rows.slice(n),now,t.seed);
 active.sh.deleteRows(2,n);SpreadsheetApp.flush();
 const after=relActive_(book);monAssert_(JSON.stringify(after.rows)===JSON.stringify(active.rows.slice(n)));
 // Restore fixed active grid; safe to retry grid expansion independently.
 if(after.sh.getMaxRows()<MON_MAX_ROWS+1)after.sh.insertRowsAfter(after.sh.getMaxRows(),MON_MAX_ROWS+1-after.sh.getMaxRows());
 SpreadsheetApp.flush();
}
function relArchiveTick_(book,ops,deadline){
 let stage='CONTROL';
 try{
  if(!relMode_(ops)||opsMode_(ops)!=='RUN'||deadline-Date.now()<90000)return;
  const now=new Date().toISOString();stage='VERIFY';const active=relActive_(book),tail=relTail_(book,now);monAssert_(tail.sh);relCheckHead_(tail,active.rows,true);relAudit_(tail,now);
  if(relOverlap_(active.rows,tail)){stage='RECOVER_COPY';relPrune_(book,ops,active,tail,now);relStatus_(ops,'ARCHIVE_RECOVERED');return;}
  monValidate_(active.rows,now,tail.count?tail.seed:null);
  if(active.sh.getMaxRows()<MON_MAX_ROWS+1)active.sh.insertRowsAfter(active.sh.getMaxRows(),MON_MAX_ROWS+1-active.sh.getMaxRows());
  const n=relPrefix_(active.rows,now,tail.count===0);
  if(!n){relStatus_(ops,'ARCHIVE_READY');return;}
  if(!ownerAppendAllowed_('ACC_MAX_ARCHIVE_CHUNKS',tail.count)){relStatus_(ops,'ARCHIVE_OWNER_CAPACITY');return;}
  stage='COPY';ensureAppendRow_(tail.sh,tail.count+2);const r=relChunk_(tail.seed,tail.hash,active.rows.slice(0,n),now),dest=tail.sh.getRange(tail.count+2,1,1,4);
  monAssert_(dest.getValues()[0].every(v=>v==='')&&!dest.getFormulas()[0].some(Boolean));
  dest.setNumberFormat('@').setValues([r]);SpreadsheetApp.flush();
  monAssert_(JSON.stringify(dest.getValues()[0])===JSON.stringify(r));
  stage='PRUNE';const next=relTail_(book,now);relCheckHead_(next,active.rows,true);relPrune_(book,ops,active,next,now);relStatus_(ops,'ARCHIVE_VERIFIED_'+n);
 }catch(e){try{relStatus_(ops,'ARCHIVE_ERROR:'+stage);}catch(ignored){console.log('Archive status unavailable');}}
}
function relHealth_(sheet,ops,deadline,rows=[],formulas=[]){
 if(!relMode_(ops)||opsMode_(ops)!=='RUN'||deadline-Date.now()<30000)return;
 const book=sheet.getParent(),health=book.getSheetByName('Health');if(!health)return;
 const now=new Date().toISOString(),active=relActive_(book),t=relTail_(book,now);
 const m=relRead_(health,1,1,REL_HEALTH.length,2);monAssert_(JSON.stringify(m.map(r=>r[0]))===JSON.stringify(REL_HEALTH));
 const ctl=relRead_(ops,9,1,6,2),issues=[],snap=[];
 let reserve=0;
 try{const state=monValidate_(active.rows,now,relSeedFromTail_(t,active.rows));reserve=state.reserved;}catch(e){issues.push('LEDGER_INTEGRITY');}
 for(const key of MON_TARGETS){
  const matches=active.rows.filter(r=>r[1]===key),r=matches[matches.length-1],p=r?JSON.parse(r[5]):null;
  const state=r?r[4]==='VERIFIED'?p.outcome:r[4]+':'+(p.diagnostic||p.reason||'RESERVED'):'MISSING';
  if(state!=='SUCCESS')issues.push(key+':'+state);
  else if(Date.parse(now)-Date.parse(p.finishedUtc)>40*60000)issues.push(key+':STALE');
  snap.push(state);
 }
 if(!ghProperties_().getProperty('ACC_GITHUB_READ_TOKEN'))issues.push('CREDENTIAL_MISSING');
 if(ctl[5][1].startsWith('ARCHIVE_ERROR')||['ARCHIVE_FULL','ARCHIVE_OWNER_CAPACITY'].includes(ctl[5][1]))issues.push(ctl[5][1]);
 const recovered=dailyReviewRecovery_(ctl[3][1],rows,formulas,now);
 if(/ERROR|FAILED|BLOCKED|CIRCUIT|CAPACITY/.test(ctl[3][1])&&!recovered)issues.push(ctl[3][1]);
 if(sheet.getLastRow()-1>=AUTO_QUEUE_SOFT)issues.push('QUEUE_CAPACITY');
 if(active.rows.length>=AUTO_MON_SOFT)issues.push('MONITOR_CAPACITY');
 const first=m[11][1]||now,last=m[12][1]||'',cycles=Number(m[13][1]||0),gaps=Number(m[14][1]||0);
 monAssert_(utc_(first)&&(!last||utc_(last))&&Number.isSafeInteger(cycles)&&cycles>=0&&Number.isSafeInteger(gaps)&&gaps>=0);
 const slot=x=>Math.floor(Date.parse(x)/300000),advance=!last||slot(now)>slot(last);
 const count=cycles+(advance?1:0),gap=gaps+(last&&advance?Math.max(0,slot(now)-slot(last)-1):0);
 const prevIssues=Number(m[18][1]||0);monAssert_(Number.isSafeInteger(prevIssues)&&prevIssues>=0);const exceptionCycles=prevIssues+(advance&&issues.length?1:0);
 const soak=Date.parse(now)-Date.parse(first)>=86400000&&count>=276&&gap<=12&&exceptionCycles===0&&issues.length===0?'24H_OBSERVED_WITHIN_GAP_BUDGET':'COLLECTING_OR_REVIEW';
 const auditRaw=ghProperties_().getProperty(REL_AUDIT),audit=auditRaw?JSON.parse(auditRaw):null;const auditStatus=ghProperties_().getProperty(REL_AUDIT_BLOCK)?'REVIEW_REQUIRED':audit?(audit.cursor===t.count?'FULL_CHAIN_VERIFIED '+audit.verifiedUtc:'AUDIT '+audit.cursor+'/'+t.count):'NOT_YET_OBSERVED';
 const values=[BRIDGE_VERSION,now,String(active.rows.length),String(t.count),String(t.seed.total),String(reserve),...snap,recovered?recovered.status:ctl[3][1],ctl[5][1],issues.join(' | ')||'NONE',first,now,String(count),String(gap),soak,String(sheet.getLastRow()-1),auditStatus,String(exceptionCycles)];
 health.getRange(1,2,values.length,1).setNumberFormat('@').setValues(values.map(v=>[v]));SpreadsheetApp.flush();
}

function relHealthFallback_(sheet,ops){
 if(!relMode_(ops)||opsMode_(ops)!=='RUN')return;
 const h=sheet.getParent().getSheetByName('Health');if(!h)return;
 const labels=relRead_(h,1,1,REL_HEALTH.length,2);
 monAssert_(JSON.stringify(labels.map(r=>r[0]))===JSON.stringify(REL_HEALTH));
 // Never make stale healthy metrics appear current after an integrity or storage failure.
 h.getRange(11,2,1,1).setNumberFormat('@').setValues([['HEALTH_REVIEW_REQUIRED; inspect Ops B10/B12/B14']]);
 h.getRange(16,2,1,1).setNumberFormat('@').setValues([['COLLECTING_OR_REVIEW']]);
 const count=Number(labels[18][1]||0);if(Number.isSafeInteger(count)&&count>=0)h.getRange(19,2,1,1).setNumberFormat('@').setValues([[String(count+1)]]);
 SpreadsheetApp.flush();
}

// v1.1 candidate: independent read-only review in the existing daily plan.
// Findings are not actions; no new jobs, network calls, credential mutations or storage pruning.
function executionReview_(sheet,now){
 const book=sheet.getParent(),active=relActive_(book),tail=relTail_(book,now);
 relCheckHead_(tail,active.rows,false);monAssert_(!relOverlap_(active.rows,tail));
 const ledger=monValidate_(active.rows,now,tail.count?tail.seed:null);
 return executionReviewResult_(now,sheet.getLastRow()-1,active.rows,tail.count,ledger.reserved,{queue:ownerDataCap_('ACC_MAX_QUEUE_ROWS'),monitor:ownerDataCap_('ACC_MAX_MONITOR_ROWS'),archive:ownerDataCap_('ACC_MAX_ARCHIVE_CHUNKS')});
}
function executionReviewResult_(now,queueRows,rows,chunks,reserved,ownerCaps=null){
 monAssert_(utc_(now)&&Number.isSafeInteger(queueRows)&&queueRows>=0&&Array.isArray(rows)&&Number.isSafeInteger(chunks)&&chunks>=0&&Number.isSafeInteger(reserved)&&reserved>=0&&reserved<=MON_DAILY_GETS);
 const capacities=[
  {resource:'QUEUE',used:queueRows,reviewAt:AUTO_QUEUE_SOFT,limit:ownerCaps?ownerCaps.queue:MAX_QUEUE_ROWS},
  {resource:'ACTIVE_MONITOR',used:rows.length,reviewAt:AUTO_MON_SOFT,limit:ownerCaps?ownerCaps.monitor:MON_MAX_ROWS},
  {resource:'ARCHIVE_CHUNKS',used:chunks,reviewAt:Math.floor(REL_MAX_CHUNKS*0.9),limit:ownerCaps?ownerCaps.archive:REL_MAX_CHUNKS},
  {resource:'MONITOR_GET_RESERVATIONS_UTC_DAY',used:reserved,reviewAt:Math.floor(MON_DAILY_GETS*0.9),limit:MON_DAILY_GETS}
 ].map(x=>({...x,remaining:x.limit===null?null:Math.max(0,x.limit-x.used),state:x.limit!==null&&x.used>=x.limit?'AT_LIMIT':x.used>=x.reviewAt?'REVIEW':'OK'}));
 const findings=capacities.filter(x=>x.state!=='OK').map(x=>({resource:x.resource,code:x.state,action:x.resource==='MONITOR_GET_RESERVATIONS_UTC_DAY'?'REVIEW_QUOTA_WAIT_FOR_UTC_RESET':'OWNER_REVIEW_CAPACITY_PRESERVE_HISTORY'}));
 const diagnosticActions={TRANSIENT_HTTP:'OBSERVE_EXISTING_RETRY_POLICY',OBSERVATION_CHANGED:'OBSERVE_EXISTING_RETRY_POLICY',AUTH_REJECTED:'OWNER_CHECK_TOKEN_AUTH',ACCESS_OR_RATE_LIMIT:'OWNER_CHECK_PERMISSION_OR_RATE_LIMIT',CREDENTIAL_MISSING:'OWNER_CHECK_CREDENTIAL_CONFIGURATION',TARGET_INACCESSIBLE:'OWNER_CHECK_TARGET_ACCESS',READ_REJECTED:'OWNER_REVIEW_READ_FAILURE',INTERRUPTED:'REVIEW_INTERRUPTED_RESERVATION',TRANSIENT:'OBSERVE_EXISTING_RETRY_POLICY',PERMANENT:'OWNER_REVIEW_READ_FAILURE'};
 const targets=MON_TARGETS.map(target=>{
  const matches=rows.filter(r=>r[1]===target),last=matches[matches.length-1];
  if(!last)return {target,code:'MISSING',action:'REVIEW_MONITOR_COVERAGE'};
  const p=JSON.parse(last[5]),age=p.finishedUtc?Date.parse(now)-Date.parse(p.finishedUtc):null;
  if(last[4]==='VERIFIED'){
   if(p.outcome==='SUCCESS')return {target,code:age>AUTO_FRESH_MS?'STALE':'SUCCESS',action:age>AUTO_FRESH_MS?'REVIEW_MONITOR_FRESHNESS':'NONE',attemptId:last[0],ageMs:age};
   const code=['CI_EXCEPTION','IN_PROGRESS','NO_RUN'].includes(p.outcome)?p.outcome:'UNKNOWN';
   return {target,code,action:code==='IN_PROGRESS'?'OBSERVE_EXISTING_MONITOR':'OWNER_REVIEW_CI_RESULT',attemptId:last[0],ageMs:age};
  }
  const d=p.diagnostic||p.reason,known=Object.prototype.hasOwnProperty.call(diagnosticActions,d),code=known?d:'UNKNOWN';
  return {target,code:last[4]+':'+code,action:last[4]==='RESERVED'?'OBSERVE_EXISTING_RESERVATION_RECOVERY':last[4]==='EXCEPTION'&&['TRANSIENT_HTTP','OBSERVATION_CHANGED','TRANSIENT'].includes(code)?'OWNER_REVIEW_EXHAUSTED_RETRY':known?diagnosticActions[d]:'OWNER_REVIEW_MONITOR_RECEIPT',attemptId:last[0],ageMs:age};
 });
 // Retain evidence of a recovered transient in the active ledger; not an unresolved finding.
 const recentFaults=rows.filter(r=>r[4]==='RETRY'||r[4]==='EXCEPTION').slice(-5).map(r=>({target:r[1],attemptId:r[0],state:r[4]}));
 for(const t of targets)if(t.code!=='SUCCESS')findings.push({target:t.target,code:t.code,action:t.action});
 return {asOfUtc:now,classification:findings.length?'REVIEW_REQUIRED':'NO_CURRENT_FINDINGS',capacities,targets,recentFaults,findings,execution:'READ_ONLY_REVIEW',additionalGithubGets:0,automaticRepair:false};
}

// Zalo dispatch contract candidate: host-mediated, one-shot, aggregate only.
// Not a new scheduler. Sheet ACL is the trust boundary, not a signed host receipt.
const ZALO_REQ='JOB_ZALO_READ_SUMMARY', ZALO_REC='ZALO_READ_RECEIPT';
const ZALO_SCOPE='SELF_CHAT_VISIBLE_AGGREGATE', ZALO_TTL_MS=15*60000;
function zaloKeys_(o,keys){
  return !!o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===keys.slice().sort().join('|');
}
function zaloId_(id){return typeof id==='string'&&/^ZALO-REQ-[a-zA-Z0-9_-]{8,45}$/.test(id);}
function zaloReceiptId_(id){return 'ZALO-REC-'+id.slice(9);}
function zaloAggregate_(r){
  if(!zaloKeys_(r,['status','scope','count','categories','review_required','raw_messages_exported','auto_create']))return false;
  if(r.status!=='READ_PASS'||r.scope!==ZALO_SCOPE||r.raw_messages_exported!==false||r.auto_create!==false)return false;
  if(!Number.isSafeInteger(r.count)||r.count<1||r.count>20||!zaloKeys_(r.categories,['TEST','OTHER','REVIEW_CANDIDATE']))return false;
  const v=Object.values(r.categories);
  return v.every(x=>Number.isSafeInteger(x)&&x>=0)&&v.reduce((a,b)=>a+b,0)===r.count&&r.review_required===r.categories.REVIEW_CANDIDATE;
}
function zaloIssue_(id,now){
  if(!zaloId_(id)||!utc_(now))throw new Error('Invalid Zalo dispatch identity');
  const state={schema:1,kind:'ZALO_HOST_DISPATCH',requestId:id,scope:ZALO_SCOPE,issuedAt:now,expiresAt:new Date(Date.parse(now)+ZALO_TTL_MS).toISOString(),hostRequired:true,version:ZALO_WIRE_VERSION};
  return {state,digest:digest_(JSON.stringify(state))};
}
function zaloTicket_(raw,id,now){
  if(typeof raw!=='string'||raw.length>4096||!utc_(now))throw new Error('Invalid ticket');
  const e=JSON.parse(raw),s=e.state;
  if(!zaloKeys_(e,['state','digest'])||!zaloKeys_(s,['schema','kind','requestId','scope','issuedAt','expiresAt','hostRequired','version'])||
     !zaloId_(id)||s.requestId!==id||s.schema!==1||s.kind!=='ZALO_HOST_DISPATCH'||s.scope!==ZALO_SCOPE||s.hostRequired!==true||s.version!==ZALO_WIRE_VERSION||
     !utc_(s.issuedAt)||!utc_(s.expiresAt)||Date.parse(s.expiresAt)-Date.parse(s.issuedAt)!==ZALO_TTL_MS||
     Date.parse(now)<Date.parse(s.issuedAt)||Date.parse(now)>=Date.parse(s.expiresAt)||
     e.digest!==digest_(JSON.stringify(s)))throw new Error('Invalid or stale dispatch ticket');
  return e;
}
function zaloExecute_(row,rows,now){
  const [id,command,status,result,timestamp,schedule,raw]=row;
  try{
    if(status!=='PENDING'||result!==''||timestamp!==''||schedule!=='')throw new Error('Queue fields invalid');
    if(command===ZALO_REQ){
      if(raw!=='')throw new Error('Request payload prohibited');
      return ['DONE',JSON.stringify(zaloIssue_(id,now)),now]; // DONE is ticket issuance only.
    }
    if(command!==ZALO_REC||typeof raw!=='string'||raw.length>4096)throw new Error('Receipt shape');
    const r=JSON.parse(raw);
    if(!zaloKeys_(r,['requestId','ticketDigest','localJobId','localResultDigest','finishedAt','aggregate'])||
       !zaloId_(r.requestId)||id!==zaloReceiptId_(r.requestId)||!/^[a-f0-9]{32}$/.test(r.localJobId)||
       !/^[a-f0-9]{64}$/.test(r.localResultDigest)||!utc_(r.finishedAt)||!zaloAggregate_(r.aggregate))throw new Error('Receipt fields');
    const parents=rows.filter(x=>x[0]===r.requestId);
    if(parents.length!==1||parents[0][1]!==ZALO_REQ||parents[0][2]!=='DONE')throw new Error('No issued dispatch');
    const p=parents[0],e=zaloTicket_(p[3],r.requestId,now);
    if(p[4]!==e.state.issuedAt||p[5]!==''||p[6]!==''||r.ticketDigest!==e.digest||
       Date.parse(r.finishedAt)<Date.parse(e.state.issuedAt)||Date.parse(r.finishedAt)>Date.parse(now))throw new Error('Receipt binding');
    if(rows.some(x=>x[0]===id&&x!==row&&x[2]==='DONE'))throw new Error('Duplicate receipt');
    return ['DONE',JSON.stringify({status:'HOST_RECEIPT_ACCEPTED',requestId:r.requestId,ticketDigest:e.digest,localJobId:r.localJobId,localResultDigest:r.localResultDigest,aggregate:r.aggregate,attestation:'TRUSTED_SHEET_HOST_ASSERTION'}),now];
  }catch(e){return ['ERROR','Zalo contract rejected; no external action',now];}
}


// Additive ACC library adapter, disabled unless explicitly armed by owner.
// Called under the existing ACC script lock. Library uses its own lock.
// No new triggers or source-version promotion here.
function zblNeed_(ok){if(!ok)throw Error('ZBL_REJECTED');}
function zblConfig_(){
 const p=PropertiesService.getScriptProperties();
 if(p.getProperty('ZBL151_ENABLED')!=='ON')return null;
 const id=p.getProperty('ZBL151_APPROVED_ID'),key=p.getProperty('ZBL151_ACC_KEY');
 zblNeed_(zaloId_(id)&&id.startsWith('ZALO-REQ-iso')&&typeof key==='string'&&/^[a-f0-9]{64}$/.test(key));
 return {id,key};
}
function zblBeginLocked_(){
 const c=zblConfig_();if(!c)return null;
 const r=ZennyBridge.bridgeAccInvalidate(c.id,c.key);
 zblNeed_(r&&r.status==='INVALIDATED'&&(r.intent===null||Array.isArray(r.intent)));
 return {id:c.id,key:c.key,intent:r.intent};
}
function zblEndLocked_(sheet,ops,lease,now){
 if(!lease)return 'DISABLED';
 const c=zblConfig_();zblNeed_(c&&c.id===lease.id&&c.key===lease.key);
 zblNeed_(sheet.getParent().getId()===EXPECTED_ID&&sheet.getName()==='Commands'&&opsMode_(ops)==='RUN');
 const telemetry=ops.getRange(4,2,2,1),tv=telemetry.getValues();
 zblNeed_(!telemetry.getFormulas().some(r=>r.some(Boolean))&&utc_(tv[0][0])&&tv[1][0]==='OK'&&Date.parse(now)-Date.parse(tv[0][0])>=0&&Date.parse(now)-Date.parse(tv[0][0])<=15000);
 const reg=sheet.getParent().getSheetByName('Registry');
 zblNeed_(reg&&reg.getLastRow()>=30&&reg.getLastRow()<=100);
 const rg=reg.getRange(2,1,reg.getLastRow()-1,1),names=rg.getValues().map(r=>r[0]);
 zblNeed_(!rg.getFormulas().some(r=>r.some(Boolean))&&names.filter(x=>x===ZALO_REQ).length===1&&names.filter(x=>x===ZALO_REC).length===1);
 const n=sheet.getLastRow()-1;zblNeed_(queueWithinLimit_(n)&&n<=MAX_QUEUE_ROWS);
 if(!n)return 'NO_TICKET';
 const range=sheet.getRange(2,1,n,7),rows=range.getValues(),formulas=range.getFormulas();
 const exact=id=>rows.map((r,i)=>({r,i})).filter(x=>x.r[0]===id);
 const parent=exact(c.id),rr=exact(zaloReceiptId_(c.id));
 zblNeed_(parent.length<=1&&rr.length<=1);
 if(!parent.length||parent[0].r[2]!=='DONE')return 'NO_TICKET';
 const x=parent[0],row=x.r;
 zblNeed_(!formulas[x.i].some(Boolean)&&row[1]===ZALO_REQ&&row[5]===''&&row[6]==='');
 const ticket=zaloTicket_(row[3],c.id,now);zblNeed_(row[4]===ticket.state.issuedAt);
 function validate(r){
   zblNeed_(Array.isArray(r)&&r.length===7&&r[0]===zaloReceiptId_(c.id)&&r[1]===ZALO_REC&&['PENDING','DONE'].includes(r[2])&&r[5]==='');
   const candidate=[r[0],r[1],'PENDING','','','',r[6]];
   const res=zaloExecute_(candidate,[row],now);
   zblNeed_(res[0]==='DONE');
   if(r[2]==='DONE')zblNeed_(JSON.stringify(JSON.parse(r[3]))===JSON.stringify(JSON.parse(res[1]))&&utc_(r[4])&&Date.parse(r[4])>=Date.parse(JSON.parse(r[6]).finishedAt)&&Date.parse(r[4])<Date.parse(ticket.state.expiresAt));
   else zblNeed_(r[3]===''&&r[4]==='');
 }
 let receipt=rr.length?rr[0].r:null;
 if(receipt){zblNeed_(!formulas[rr[0].i].some(Boolean));validate(receipt);}
 if(lease.intent){
   validate(lease.intent);zblNeed_(lease.intent[2]==='PENDING');
   if(receipt)zblNeed_(receipt[6]===lease.intent[6]);
   else{
     // No unbounded append or write to an existing row. Cooperating writers use ACC lock.
     zblNeed_(n<MAX_QUEUE_ROWS&&n+2<=sheet.getMaxRows()&&Date.parse(ticket.state.expiresAt)-Date.parse(now)>=60000);
     const dest=sheet.getRange(n+2,1,1,7);
     zblNeed_(sheet.getLastRow()===n+1&&dest.getValues()[0].every(v=>v==='')&&dest.getFormulas()[0].every(v=>v===''));
     dest.setNumberFormat('@').setValues([lease.intent]);SpreadsheetApp.flush();
     receipt=dest.getValues()[0];validate(receipt);zblNeed_(receipt[6]===lease.intent[6]);
   }
 }
 const result=ZennyBridge.bridgeAccPublish(c.id,c.key,{row,receipt,observedUtc:now,registry:[ZALO_REQ,ZALO_REC],health:{version:ZALO_WIRE_VERSION,mode:'RUN',status:'OK',observedUtc:now}});
 zblNeed_(result&&result.status==='PUBLISHED'&&result.intent===null);
 return 'PUBLISHED';
}


// Android v0.2 additive candidate; invoked only under existing ACC worker lock.
const ANDROID_REQ='JOB_ANDROID_HEALTH',ANDROID_REC='ANDROID_HEALTH_RECEIPT',ANDROID_SCOPE='ANDROID_PRIVATE_STATE_HEALTH';
const ANDROID_VERSION=BRIDGE_VERSION,ANDROID_REVISION=26;
function androidNeed_(v){if(!v)throw Error('ANDROID_ADMISSION_REJECTED');}
function androidKeys_(o,k){return !!o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===k.slice().sort().join('|');}
function androidHex_(a){return a.map(x=>((x+256)%256).toString(16).padStart(2,'0')).join('');}
function androidMac_(k,kind,p){androidNeed_(/^[a-f0-9]{64}$/.test(k||''));return androidHex_(Utilities.computeHmacSha256Signature('acc-android-v02:'+kind+':'+p,k,Utilities.Charset.UTF_8));}
function androidEq_(a,b){if(typeof a!=='string'||typeof b!=='string'||a.length!==b.length)return false;let n=0;for(let i=0;i<a.length;i++)n|=a.charCodeAt(i)^b.charCodeAt(i);return n===0;}
function androidDigest_(p){return androidHex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,p,Utilities.Charset.UTF_8));}
function androidSign_(k,kind,obj){const payload=JSON.stringify(obj);return {payload,mac:androidMac_(k,kind,payload)};}
function androidDecode_(k,kind,e){androidNeed_(androidKeys_(e,['payload','mac'])&&typeof e.payload==='string'&&e.payload.length<=4096&&androidEq_(e.mac,androidMac_(k,kind,e.payload)));return JSON.parse(e.payload);}
function androidTime_(s){androidNeed_(typeof s==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s);return Date.parse(s);}
function androidGrant_(g){androidNeed_(androidKeys_(g,['id','key','sourceBlob'])&&/^ANDROID-REQ-[a-f0-9]{32}$/.test(g.id)&&/^[a-f0-9]{64}$/.test(g.key)&&/^[a-f0-9]{40}$/.test(g.sourceBlob));}
function androidTicket_(g,e,now){
 androidGrant_(g);const t=androidDecode_(g.key,'ticket',e);
 androidNeed_(androidKeys_(t,['id','target','scope','version','revision','sourceBlob','issuedAt','expiresAt'])&&t.id===g.id&&t.target==='ANDROID'&&t.scope===ANDROID_SCOPE&&JSON.stringify([t.version,t.revision,t.sourceBlob])===JSON.stringify([ANDROID_VERSION,ANDROID_REVISION,g.sourceBlob]));
 const a=androidTime_(t.issuedAt),b=androidTime_(t.expiresAt),c=androidTime_(now);androidNeed_(b-a===900000&&a<=c&&c<b);return t;
}
function androidTransition_(row,rows,now,g){
 try{
  androidGrant_(g);androidTime_(now);
  androidNeed_(Array.isArray(row)&&row.length===7&&row[2]==='PENDING'&&row[3]===''&&row[4]===''&&row[5]==='');
  androidNeed_(rows.filter(r=>r[0]===row[0]).length===1);
  if(row[1]===ANDROID_REQ){
   androidNeed_(row[0]===g.id&&row[6]==='');
   const t={id:g.id,target:'ANDROID',scope:ANDROID_SCOPE,version:ANDROID_VERSION,revision:ANDROID_REVISION,sourceBlob:g.sourceBlob,issuedAt:now,expiresAt:new Date(Date.parse(now)+900000).toISOString()};
   return ['DONE',JSON.stringify(androidSign_(g.key,'ticket',t)),now];
  }
  androidNeed_(row[1]===ANDROID_REC&&row[0]==='ANDROID-REC-'+g.id.slice(12)&&typeof row[6]==='string'&&row[6].length<=8192);
  const p=rows.filter(r=>r[0]===g.id);androidNeed_(p.length===1&&p[0][1]===ANDROID_REQ&&p[0][2]==='DONE'&&p[0][5]===''&&p[0][6]==='');
  const env=JSON.parse(p[0][3]),t=androidTicket_(g,env,now),q=androidDecode_(g.key,'receipt',JSON.parse(row[6]));
  androidNeed_(p[0][4]===t.issuedAt&&androidKeys_(q,['id','target','scope','ticketDigest','finishedAt','integrity'])&&q.id===g.id&&q.target==='ANDROID'&&q.scope===ANDROID_SCOPE&&q.integrity===true&&q.ticketDigest===androidDigest_(env.payload));
  androidNeed_(androidTime_(q.finishedAt)>=androidTime_(t.issuedAt)&&androidTime_(q.finishedAt)<=androidTime_(now));
  return ['DONE',JSON.stringify({status:'ANDROID_RECEIPT_ACCEPTED',id:g.id,target:'ANDROID',ticketDigest:q.ticketDigest,scope:q.scope}),now];
 }catch(e){return ['ERROR','Android admission rejected; no external action',now];}
}


// The source hash is an owner-verified deployment pin, supplied out of band;
// embedding the candidate's own Git hash in its source would be circular.
function androidConfig_(){
 const p=PropertiesService.getScriptProperties();
 if(p.getProperty('ANDROID_V26_ENABLED')!=='ON')return null;
 const g={id:p.getProperty('ANDROID_V26_APPROVED_ID'),key:p.getProperty('ANDROID_V26_KEY'),sourceBlob:p.getProperty('ANDROID_V26_SOURCE_BLOB')};
 androidGrant_(g);androidNeed_(BRIDGE_VERSION===ANDROID_VERSION);return g;
}
function androidWorker_(row,rows,formulas,sheet,now){
 try{
  const g=androidConfig_();androidNeed_(g);
  const reg=sheet.getParent().getSheetByName('Registry');
  androidNeed_(reg&&reg.getLastRow()>=30&&reg.getLastRow()<=100);
  const rg=reg.getRange(2,1,reg.getLastRow()-1,1),names=rg.getValues().map(r=>r[0]);
  androidNeed_(!rg.getFormulas().some(r=>r.some(Boolean))&&names.filter(x=>x===ANDROID_REQ).length===1&&names.filter(x=>x===ANDROID_REC).length===1);
  // Validate the parent from the same locked snapshot, with a fresh read before acceptance.
  if(row[1]===ANDROID_REC){
   const i=rows.findIndex(r=>r[0]===g.id);
   androidNeed_(i>=0&&!formulas[i].some(Boolean));
   const live=sheet.getRange(i+2,1,1,7);
   androidNeed_(JSON.stringify(live.getValues()[0])===JSON.stringify(rows[i])&&!live.getFormulas()[0].some(Boolean));
  }
  return androidTransition_(row,rows,now,g);
 }catch(e){return ['ERROR','Android admission disabled or rejected',now];}
}


// Staged ACC hook. Invoke only under the EXISTING processCommands lock after
// successful opsTelemetry_, never as an independent trigger. No release mutation.
// c.sourceBlob binds the historical Release 18 daily receipt, not the hook's deployment.
const ZX_SCOPE='workspace_verify+knowledge_stats';
// Release identity comes from separately enrolled verified deployment record.
const ZX_VERSION='1.1.6';
function zxNeed_(x){if(!x)throw Error('Zenny relay rejected');}
function zxHash_(v){return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,v,Utilities.Charset.UTF_8).map(x=>('0'+(x&255).toString(16)).slice(-2)).join('');}
function zxMac_(k,kind,p){return Utilities.computeHmacSha256Signature('acc-zenny-relay-v1:'+kind+':'+p,k,Utilities.Charset.UTF_8).map(x=>('0'+(x&255).toString(16)).slice(-2)).join('');}
function zxEq_(a,b){if(typeof a!=='string'||typeof b!=='string'||a.length!==64||b.length!==64)return false;let d=0;for(let i=0;i<64;i++)d|=a.charCodeAt(i)^b.charCodeAt(i);return d===0;}
function zxCall_(c,action,fields){
 const nonce=Utilities.getUuid().replace(/-/g,''),q={id:c.id,ts:Math.floor(Date.now()/1000),nonce,action,...fields},payload=JSON.stringify(q);
 const raw=UrlFetchApp.fetch(c.url,{method:'post',contentType:'application/json',payload:JSON.stringify({role:'cloud',envelope:{payload,mac:zxMac_(c.key,'cloud-req',payload)}}),muteHttpExceptions:true,followRedirects:true});
 zxNeed_(raw.getResponseCode()===200);const e=JSON.parse(raw.getContentText());zxNeed_(typeof e.payload==='string'&&e.payload.length<=16000&&zxEq_(e.mac,zxMac_(c.key,'cloud-res',e.payload)));
 const r=JSON.parse(e.payload);zxNeed_(r.id===c.id&&r.nonce===nonce);return r;
}
function zxSelect_(rows,formulas,id,now){
 const hits=rows.map((r,i)=>({r,i})).filter(x=>x.r[0]===id);zxNeed_(hits.length<=1);
 if(!hits.length||hits[0].r[2]==='PENDING')return null;
 const {r,i}=hits[0];zxNeed_(!formulas[i].some(Boolean)&&r[1]==='JOB_OPS_REVIEW'&&r[2]==='DONE'&&autoIdentity_(id,r[5])&&autoTerminal_(r)==='COMPLETED');
 const o=JSON.parse(r[3]),env=JSON.parse(r[6]);zxNeed_(o.runtimeVersion===ZX_VERSION&&env.state.version===ZX_VERSION&&/^[a-f0-9]{64}$/.test(env.digest)&&utc_(r[4])&&Date.parse(r[4])<=now&&now-Date.parse(r[4])<=36*3600000);
 return {row:r,digest:env.digest};
}
function zennyExecutionRelayLocked_(sheet,ops,deadline){
 const p=PropertiesService.getScriptProperties();if(p.getProperty('ZX_ACC_ENABLED')!=='ON')return 'DISABLED';
 const c={id:p.getProperty('ZX_ACC_ID'),key:p.getProperty('ZX_ACC_CLOUD_KEY'),url:p.getProperty('ZX_ACC_URL'),end:p.getProperty('ZX_ACC_EXPIRES'),sourceBlob:p.getProperty('ZX_ACC_SOURCE_BLOB')};
 const now=Date.now();zxNeed_(/^AUTO-V09-\d{8}$/.test(c.id||'')&&/^[a-f0-9]{64}$/.test(c.key||'')&&/^https:\/\/script\.google\.com\/macros\/s\/[A-Za-z0-9_-]+\/exec$/.test(c.url||'')&&/^[a-f0-9]{40}$/.test(c.sourceBlob||'')&&BRIDGE_VERSION===ZX_VERSION&&utc_(c.end)&&now<Date.parse(c.end));
 zxNeed_(deadline-now>=60000&&sheet.getParent().getId()===EXPECTED_ID&&sheet.getName()==='Commands'&&opsMode_(ops)==='RUN');
 const telemetry=ops.getRange(4,2,2,1),tv=telemetry.getValues();zxNeed_(!telemetry.getFormulas().some(r=>r.some(Boolean))&&utc_(tv[0][0])&&tv[1][0]==='OK'&&now-Date.parse(tv[0][0])>=0&&now-Date.parse(tv[0][0])<=15000);
 const count=sheet.getLastRow()-1;zxNeed_(queueWithinLimit_(count)&&count<=MAX_QUEUE_ROWS);if(!count)return 'WAITING';
 const range=sheet.getRange(2,1,count,7),sel=zxSelect_(range.getValues(),range.getFormulas(),c.id,now);if(!sel)return 'WAITING';
 const old=p.getProperty('ZX_ACC_TICKET');let t;
 if(old){t=JSON.parse(old);zxNeed_(t.id===c.id&&t.receiptDigest===sel.digest&&t.finishedUtc===sel.row[4]&&t.scope===ZX_SCOPE&&t.sourceBlob===c.sourceBlob);}
 else{const z=Utilities.base64Encode(Utilities.gzip(Utilities.newBlob(JSON.stringify(sel.row),'application/json')).getBytes());zxNeed_(z.length<=5500);t={id:c.id,scope:ZX_SCOPE,sourceBlob:c.sourceBlob,receiptDigest:sel.digest,finishedUtc:sel.row[4],compressedRow:z};p.setProperty('ZX_ACC_TICKET',JSON.stringify(t));zxNeed_(p.getProperty('ZX_ACC_TICKET')===JSON.stringify(t));}
 const prior=p.getProperty('ZX_ACC_ACCEPTANCE');
 if(prior){const a=JSON.parse(prior);zxNeed_(a.id===c.id&&a.ticketDigest===zxHash_(JSON.stringify(t))&&a.receiptDigest===sel.digest);if(a.confirmed===true)return 'VERIFIED';}
 const reply=zxCall_(c,'publish',{ticket:t});zxNeed_(reply.status==='PUBLISHED'&&typeof reply.accepted==='boolean');if(!reply.receipt){zxNeed_(!prior&&!reply.accepted);return 'PUBLISHED';}
 const r=reply.receipt;zxNeed_(r.id===c.id&&r.receiptDigest===sel.digest&&r.ticketDigest===zxHash_(JSON.stringify(t))&&utc_(r.finishedUtc)&&Date.parse(r.finishedUtc)>=Date.parse(t.finishedUtc)&&Date.parse(r.finishedUtc)<=Date.now()&&Array.isArray(r.jobs)&&r.jobs.length===2&&r.jobs.every((j,i)=>j.task===['workspace_verify','knowledge_stats'][i]&&/^[a-f0-9]{32}$/.test(j.jobId)&&/^[a-f0-9]{64}$/.test(j.sha256))&&r.jobs[0].jobId!==r.jobs[1].jobId);
 const digest=zxHash_(JSON.stringify(r)),a={id:c.id,receiptDigest:sel.digest,ticketDigest:r.ticketDigest,localReceiptDigest:digest,confirmed:false};
 if(prior){const v=JSON.parse(prior);zxNeed_(v.localReceiptDigest===digest&&v.ticketDigest===a.ticketDigest);}
 p.setProperty('ZX_ACC_ACCEPTANCE',JSON.stringify(a));zxNeed_(p.getProperty('ZX_ACC_ACCEPTANCE')===JSON.stringify(a));
 const ack=zxCall_(c,'accept',{receiptDigest:digest});zxNeed_(ack.status==='ACCEPTED'&&ack.receiptDigest===digest);
 a.confirmed=true;p.setProperty('ZX_ACC_ACCEPTANCE',JSON.stringify(a));zxNeed_(p.getProperty('ZX_ACC_ACCEPTANCE')===JSON.stringify(a));return 'VERIFIED';
}
