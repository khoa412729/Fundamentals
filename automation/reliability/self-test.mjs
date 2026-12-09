import {readFileSync} from 'node:fs';import vm from 'node:vm';import crypto from 'node:crypto';import assert from 'node:assert/strict';
let now=Date.parse('2026-12-09T02:00:00.000Z'),calls=[],responses=[],ledger=[],mode='ON',status='',worker='RUN',failWrite=false;
class Clock extends Date{constructor(...a){super(...(a.length?a:[now]))}static now(){return now}}
const range=(get,set)=>({getValues:get,getFormulas:()=>get().map(r=>r.map(()=>'')),setNumberFormat(){return this},setValues(v){set(v);return this}});
const sheet={getLastRow:()=>ledger.length,getMaxRows:()=>5001,getRange:(r,c,n,w)=>range(()=>Array.from({length:n},(_,i)=>ledger[r-1+i]??Array(w).fill('')),v=>{if(failWrite)throw Error('storage');v.forEach((x,i)=>ledger[r-1+i]=x)})};
const ops={getRange:(r,c,n,w)=>r===9?range(()=>[['Monitor mode',mode]],()=>{}):r===10?range(()=>[[status]],v=>status=v[0][0]):range(()=>[['Setting','Value'],['Worker mode',worker]],()=>{})};
const book={getSheetByName:n=>n==='Monitor'?sheet:null};
const ctx=vm.createContext({Date:Clock,console,book,ops,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,s)=>Array.from(crypto.createHash('sha256').update(s).digest(),b=>b>127?b-256:b)},SpreadsheetApp:{flush(){}},PropertiesService:{getScriptProperties:()=>({getProperty:k=>k==='ACC_GITHUB_READ_TOKEN'?'mock-read-token-not-real':null})},UrlFetchApp:{fetch:(url,opt)=>{calls.push([url,opt.method]);if(!responses.length)throw Error('transport');const r=responses.shift();return {getResponseCode:()=>r.code??200,getContentText:()=>JSON.stringify(r.body)}}}});
vm.runInContext('Array.prototype.at=undefined',ctx);
const runNow=process.argv.includes('--run-now'),candidate=runNow||process.argv.includes('--candidate'),targetVersion=runNow?'1.1.1':candidate?'1.1.0':'1.0.0',dailySteps=candidate?4:3;
vm.runInContext(readFileSync(new URL(runNow?'../apps-script/Code-v1.1.1.gs':candidate?'../apps-script/Code-v1.1.gs':'../apps-script/Code-v1.0.gs',import.meta.url),'utf8'),ctx);
const run=s=>vm.runInContext(s,ctx),tick=()=>run('monTick_(book,ops,Date.now()+240000)'),reset=()=>{now=Date.parse('2026-12-09T02:00:00.000Z');calls=[];responses=[];ledger=[Array.from(run('MON_HEADERS'))];mode='ON';worker='RUN';status='';failWrite=false};
const obj=(key,id=101,conclusion='success')=>({id,workflow_id:key==='fund'?445008838:444998482,repository:{full_name:key==='fund'?'khoa412729/Fundamentals':'khoa412729/Rift-suite'},head_branch:'main',head_sha:'a'.repeat(40),run_attempt:1,status:'completed',conclusion,created_at:'2026-12-09T01:00:00Z',updated_at:'2026-12-09T01:01:00Z'});
const pair=(k,id,c)=>{const x=obj(k,id,c);responses.push({body:{workflow_runs:[x]}},{body:x})},both=()=>{pair('fund');pair('rift',202)},rec=i=>JSON.parse(ledger[i][5]);let tests=[];
function test(name,fn){reset();try{fn();tests.push({name,passed:true})}catch(e){tests.push({name,passed:false,error:String(e)})}}
test('legacy pure selfTest',()=>run('selfTest()'));
test('read-only closure two targets',()=>{both();tick();assert.equal(ledger.length,3);assert.equal(calls.length,4);assert.ok(calls.every(c=>c[1]==='get'));assert.equal(ledger[1][4],'VERIFIED');assert.equal(rec(1).change,'INITIAL');assert.equal(rec(2).outcome,'SUCCESS')});
test('same slot dedup no network',()=>{both();tick();now+=300000;tick();assert.equal(calls.length,4);assert.equal(ledger.length,3)});
test('next slot unchanged',()=>{both();tick();now+=1800000;both();tick();assert.equal(rec(3).change,'UNCHANGED');assert.equal(rec(4).change,'UNCHANGED')});
test('change and CI exception',()=>{both();tick();now+=1800000;pair('fund',303,'failure');pair('rift',202);tick();assert.equal(rec(3).change,'CHANGED');assert.equal(rec(3).outcome,'CI_EXCEPTION');assert.match(status,/fund:CI_EXCEPTION/)});
test('OFF and PAUSE',()=>{mode='OFF';tick();mode='ON';worker='PAUSE';tick();assert.equal(calls.length,0)});
test('transient retries and no duplicate',()=>{responses.push({code:429});pair('rift',202);tick();assert.equal(ledger[1][4],'RETRY');now+=240000;tick();assert.equal(calls.length,3);now+=60000;pair('fund');tick();assert.equal(ledger[3][4],'VERIFIED');assert.equal(calls.length,5)});
test('retry exhaustion',()=>{responses.push({code:503});pair('rift',202);tick();now+=300000;responses.push({code:503});tick();now+=600000;responses.push({code:503});tick();assert.equal(ledger.at(-1)[4],'EXCEPTION');now+=300000;tick();assert.equal(calls.length,5)});
test('permanent auth denied no retry',()=>{responses.push({code:403});pair('rift',202);tick();assert.equal(ledger[1][4],'EXCEPTION');now+=300000;tick();assert.equal(calls.length,3)});
test('two GET mismatch not accepted',()=>{responses.push({body:{workflow_runs:[obj('fund')]}},{body:obj('fund',303)});pair('rift',202);tick();assert.equal(ledger[1][4],'RETRY')});
test('NO_RUN not success',()=>{responses.push({body:{workflow_runs:[]}},{body:{workflow_runs:[]}});pair('rift',202);tick();assert.equal(rec(1).outcome,'NO_RUN')});
test('corruption fail closed',()=>{both();tick();ledger[1][5]='{}';now+=1800000;tick();assert.equal(calls.length,4);assert.equal(status,'MONITOR_ERROR:LEDGER_VERIFY')});
test('reservation interrupted closes without replay',()=>{ctx.t=new Date(now).toISOString();ledger.push(Array.from(run("monRow_(monId_('fund',t,1),'fund',t,t,'RESERVED',{reservedGets:2})")));pair('rift',202);tick();assert.equal(rec(1).reason,'INTERRUPTED');assert.equal(calls.length,2)});
test('storage failure before GET',()=>{failWrite=true;both();tick();assert.equal(calls.length,0)});
test('daily reservation budget guard',()=>{ctx.rows=[];ctx.t='2026-12-09T00:00:00.000Z';const rows=run("Array.from({length:120},(_,i)=>{const slot=new Date(Date.parse(t)+Math.floor(i/6)*MON_SLOT).toISOString(),key=i%6<3?'fund':'rift',n=i%3+1,start=new Date(Date.parse(slot)+[0,300000,900000][n-1]).toISOString();return monRow_(monId_(key,slot,n),key,slot,start,n<3?'RETRY':'EXCEPTION',{reservedGets:2,finishedUtc:start,reason:'TRANSIENT'})})");ledger.push(...rows.map(r=>Array.from(r)));now=Date.parse('2026-12-09T11:00:00.000Z');tick();assert.equal(calls.length,0);assert.equal(status,'DAILY_BUDGET_EXHAUSTED')});
test('dispatch hard denied before network',()=>{assert.throws(()=>run("ghRequest_('fund','/actions/workflows/445008838/dispatches','post',true,{ref:'main'})"));assert.throws(()=>run("ghDispatch_('fund',{},new Date().toISOString())"));assert.equal(calls.length,0)});
test('full worker invocation with real-shaped range and legacy queue',()=>{
 const grid={Commands:[['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'],['SMOKE','VERSION','PENDING','','','','']],Ops:[['Setting','Value'],['Worker mode','RUN'],['Instruction',''],['Last worker UTC',''],['Last worker status',''],['Processed transitions',''],['Deferred row errors',''],['',''],['Monitor mode','ON'],['Monitor status','PREPARED']],Monitor:ledger};
 const realBook={getId:()=> '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ',getSheetByName:name=>!grid[name]?null:({getParent:()=>realBook,getLastRow:()=>grid[name].length,getRange:(r,c,n,w)=>{assert.ok(Number.isInteger(n)&&Number.isInteger(w));return range(()=>Array.from({length:n},(_,i)=>Array.from({length:w},(_,j)=>grid[name][r-1+i]?.[c-1+j]??'')),v=>v.forEach((x,i)=>{const row=grid[name][r-1+i]??(grid[name][r-1+i]=[]);x.forEach((y,j)=>row[c-1+j]=y)}))}})};
 ctx.SpreadsheetApp={flush(){},getActiveSpreadsheet:()=>realBook};ctx.LockService={getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})};
 both();run('processCommands()');assert.equal(grid.Commands[1][2],'DONE');assert.equal(grid.Commands[1][3],targetVersion);assert.equal(grid.Ops[4][1],'OK');assert.equal(grid.Monitor.length,3);assert.match(grid.Ops[9][1],/^CHECKED/);
 now+=300000;run('processCommands()');assert.equal(calls.length,4);assert.match(grid.Ops[9][1],/^NO_NEW_ATTEMPT/);
 // Fault in monitor schema must not turn otherwise healthy worker into WORKER_ERROR.
 grid.Monitor[0][0]='bad';run('processCommands()');assert.equal(grid.Ops[4][1],'OK');assert.equal(grid.Ops[9][1],'MONITOR_ERROR:LEDGER_SCHEMA');
});
test('registered daily task auto admission, resume and completion',()=>{
 const grid={Commands:[['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON']],Ops:[['Setting','Value'],['Worker mode','RUN'],['Instruction',''],['Last worker UTC',''],['Last worker status',''],['Processed transitions',''],['Deferred row errors',''],['',''],['Monitor mode','ON'],['Monitor status','PREPARED'],['Task mode','ON'],['Task status','PREPARED']],Monitor:ledger};
 const realBook={getId:()=> '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ',getSheetByName:name=>!grid[name]?null:({getParent:()=>realBook,getLastRow:()=>grid[name].length,getRange:(r,c,n,w)=>range(()=>Array.from({length:n},(_,i)=>Array.from({length:w},(_,j)=>grid[name][r-1+i]?.[c-1+j]??'')),v=>v.forEach((x,i)=>{const row=grid[name][r-1+i]??(grid[name][r-1+i]=[]);x.forEach((y,j)=>row[c-1+j]=y)}))})};
 ctx.SpreadsheetApp={flush(){},getActiveSpreadsheet:()=>realBook};ctx.LockService={getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})};ctx.ScriptApp={getProjectTriggers:()=>[{getHandlerFunction:()=> 'processCommands'}]};
 both();run('processCommands()');assert.equal(grid.Commands.length,2);assert.equal(grid.Commands[1][0],'AUTO-V09-20261209');assert.equal(grid.Commands[1][2],'PENDING');assert.equal(calls.length,4);
 for(let i=0;i<dailySteps;i++){now+=300000;run('processCommands()');}
 assert.equal(grid.Commands.length,2);assert.equal(grid.Commands[1][2],'DONE');const out=JSON.parse(grid.Commands[1][3]);assert.equal(out.outcome,'COMPLETED');assert.equal(out.counts.done,dailySteps);if(candidate)assert.equal(out.steps[3].result.execution,'READ_ONLY_REVIEW');assert.match(grid.Ops[11][1],/COMPLETED/);assert.equal(calls.length,4);
 now+=300000;run('processCommands()');assert.equal(grid.Commands.length,2);
});
test('monitor circuit cools down without network',()=>{responses.push({code:403});pair('rift',202);tick();now+=1800000;pair('rift',202);tick();assert.equal(calls.length,5);assert.match(status,/CIRCUIT_OPEN:fund/);now+=1800000;both();tick();assert.equal(calls.length,9)});
test('capacity gate strict bounds',()=>{ctx.v={asOfUtc:new Date(now).toISOString(),queueRows:899,monitorRows:4499,queueSoft:900,monitorSoft:4500};assert.equal(run('opsCapacityGate_(v)'),true);ctx.v.queueRows=900;assert.equal(run('opsCapacityGate_(v)'),false);ctx.v.queueRows=899;ctx.v.monitorRows=4500;assert.equal(run('opsCapacityGate_(v)'),false)});
test('missing or stale monitor cannot pass gate',()=>{ctx.v={asOfUtc:new Date(now).toISOString(),targets:[]};assert.equal(run('opsMonGate_(v)'),false);assert.equal(run("autoIdentity_('AUTO-V09-20261209','2026-12-09T00:00:00.000Z')"),true);assert.equal(run("autoIdentity_('arbitrary','2026-12-09T00:00:00.000Z')"),false)});
test('three failed registered days open admission breaker',()=>{
 const grid=[['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'],...['06','07','08'].map(d=>['AUTO-V09-202612'+d,'JOB_OPS_REVIEW','ERROR','Recorded failure','2026-12-'+d+'T00:15:00.000Z','2026-12-'+d+'T00:00:00.000Z',''])];
 const q={getLastRow:()=>grid.length,getRange:(r,c,n,w)=>range(()=>grid.slice(r-1,r-1+n),()=>{throw Error('unexpected admission')})};
 const control={getRange:(r,c,n,w)=>r===11?range(()=>[['Task mode','ON']],()=>{}):r===12?range(()=>[[status]],v=>status=v[0][0]):range(()=>[['Setting','Value'],['Worker mode','RUN']],()=>{})};
 ctx.q=q;ctx.control=control;run('autoTick_(q,control,Date.now()+240000)');assert.equal(status,'TASK_CIRCUIT_OPEN_REVIEW_REQUIRED');assert.equal(grid.length,4);assert.equal(calls.length,0);
});
test('task circuit does not admit after duplicate ID',()=>{
 const r=['AUTO-V09-20261209','JOB_OPS_REVIEW','PENDING','','','2026-12-09T00:00:00.000Z',''];
 const grid=[[],r,r.slice()],q={getLastRow:()=>grid.length,getRange:(a,b,n,w)=>range(()=>grid.slice(a-1,a-1+n),()=>{throw Error('unexpected write')})};
 const control={getRange:(a,b,n,w)=>a===11?range(()=>[['Task mode','ON']],()=>{}):a===12?range(()=>[[status]],v=>status=v[0][0]):range(()=>[['Setting','Value'],['Worker mode','RUN']],()=>{})};
 ctx.q=q;ctx.control=control;run('autoTick_(q,control,Date.now()+240000)');assert.equal(status,'TASK_ERROR:QUEUE');assert.equal(calls.length,0);
});
test('health gate blocks dependent monitor and storage steps',()=>{ctx.t=new Date(now).toISOString();const out=run("(()=>{const j=newJob_('AUTO-V09-20261209',AUTO_COMMAND,'2026-12-09T00:00:00.000Z',t);for(let i=0;i<jobPlan_(AUTO_COMMAND).length;i++)jobTick_(j,t,()=>['DONE',JSON.stringify({runtimeVersion:BRIDGE_VERSION,workerTriggers:2,maxBatch:20}),t],()=>{});return JSON.parse(jobOutput_(j,t)[1]);})()");assert.equal(out.outcome,'BLOCKED');assert.equal(out.counts.blocked,1);assert.equal(out.counts.skipped,2)});
test('task admission soft queue cap stops before ledger reads',()=>{const q={getLastRow:()=>901,getRange:()=>{throw Error('must not read')}};const control={getRange:(a,b,n,w)=>a===11?range(()=>[['Task mode','ON']],()=>{}):a===12?range(()=>[[status]],v=>status=v[0][0]):range(()=>[['Setting','Value'],['Worker mode','RUN']],()=>{})};ctx.q=q;ctx.control=control;run('autoTick_(q,control,Date.now()+240000)');assert.equal(status,'CAPACITY_QUEUE')});


function relFixture(){
 const props=new Map([['ACC_GITHUB_READ_TOKEN','fixture-read-token-not-real']]);
 ctx.PropertiesService={getScriptProperties:()=>({getProperty:k=>props.get(k)??null,setProperty:(k,v)=>props.set(k,v)})};
 const header=Array.from(run('MON_HEADERS')),archiveHeader=Array.from(run('REL_HEADER')),healthHeader=Array.from(run('REL_HEALTH'));
 const grid={Commands:[['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON']],Monitor:[header],MonitorArchive:[archiveHeader],Ops:[['Setting','Value'],['Worker mode','RUN'],['Instruction',''],['Last worker UTC',''],['Last worker status',''],['Processed transitions',''],['Deferred row errors',''],['',''],['Monitor mode','ON'],['Monitor status','PREPARED'],['Task mode','OFF'],['Task status','PREPARED'],['Reliability mode','ON'],['Reliability status','PREPARED']],Health:healthHeader.map(x=>[x,''])};
 let failDelete=false,failCopy=false;
 const max={Monitor:5001,MonitorArchive:2001};
 const book={getId:()=> '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ',getSheetByName:name=>!grid[name]?null:({getParent:()=>book,getLastRow:()=>grid[name].length,getMaxRows:()=>max[name]??100,deleteRows:(r,n)=>{if(failDelete)throw Error('delete interrupted');grid[name].splice(r-1,n);max[name]-=n;},insertRowsAfter:(r,n)=>max[name]+=n,getRange:(r,c,n,w)=>range(()=>Array.from({length:n},(_,i)=>Array.from({length:w},(_,j)=>grid[name][r-1+i]?.[c-1+j]??'')),v=>{if(failCopy&&name==='MonitorArchive')throw Error('copy failed');v.forEach((x,i)=>{const row=grid[name][r-1+i]??(grid[name][r-1+i]=[]);x.forEach((y,j)=>row[c-1+j]=y)})})})};
 ctx.SpreadsheetApp={flush(){},getActiveSpreadsheet:()=>book};ctx.LockService={getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})};ctx.ScriptApp={getProjectTriggers:()=>[{getHandlerFunction:()=> 'processCommands'}]};
 ctx.b=book;ctx.o=book.getSheetByName('Ops');ctx.q=book.getSheetByName('Commands');
 // Four completed slots at 02:00, 02:30, 03:00, 03:30; preserve the latest two targets.
 for(let i=0;i<4;i++){now=Date.parse('2026-12-09T02:00:00.000Z')+i*1800000;both();run('monTick_(b,o,Date.now()+240000)');}
 now=Date.parse('2026-12-09T04:31:00.000Z');
 return {grid,props,archive:()=>run('relArchiveTick_(b,o,Date.now()+240000)'),health:()=>run('relHealth_(q,o,Date.now()+240000)'),failDelete:v=>failDelete=v,failCopy:v=>failCopy=v};
}
test('archive exact oldest whole slots, preserve quota, fingerprint and active grid',()=>{
 const f=relFixture(),before=JSON.stringify(f.grid.Monitor.slice(1));f.archive();
 assert.equal(f.grid.MonitorArchive.length,2);const p=JSON.parse(f.grid.MonitorArchive[1][2]);
 assert.equal(p.rows.length,4);assert.equal(JSON.stringify([...p.rows,...f.grid.Monitor.slice(1)]),before);
 assert.equal(run('relSeed_(b,relActive_(b).rows,new Date().toISOString()).reserved'),8);
 assert.equal(run('monValidate_(relActive_(b).rows,new Date().toISOString(),relSeed_(b,relActive_(b).rows,new Date().toISOString())).reserved'),16);
 both();run('monTick_(b,o,Date.now()+240000)');assert.equal(JSON.parse(f.grid.Monitor.at(-1)[5]).change,'UNCHANGED');
 f.archive();f.health();assert.equal(f.grid.Health[3][1],'1');assert.equal(f.grid.Health[4][1],'4');assert.equal(f.grid.Health[10][1],'NONE');assert.match(f.grid.Health[17][1],/FULL_CHAIN_VERIFIED/);
});
test('copy failure leaves source untouched',()=>{const f=relFixture(),before=JSON.stringify(f.grid.Monitor);f.failCopy(true);f.archive();assert.equal(JSON.stringify(f.grid.Monitor),before);assert.equal(f.grid.MonitorArchive.length,1);assert.equal(f.grid.Ops[13][1],'ARCHIVE_ERROR:COPY')});
test('interrupted delete recovery, no duplicate archive or quota replay',()=>{const f=relFixture(),before=JSON.stringify(f.grid.Monitor);f.failDelete(true);f.archive();assert.equal(JSON.stringify(f.grid.Monitor),before);assert.equal(f.grid.MonitorArchive.length,2);assert.equal(f.grid.Ops[13][1],'ARCHIVE_ERROR:PRUNE');const n=calls.length;run('monTick_(b,o,Date.now()+240000)');assert.equal(calls.length,n);f.failDelete(false);f.archive();assert.equal(f.grid.MonitorArchive.length,2);assert.equal(f.grid.Ops[13][1],'ARCHIVE_RECOVERED');assert.equal(f.grid.Monitor.length,5)});
test('archive corrupt or missing fails closed',()=>{const f=relFixture();f.archive();f.grid.MonitorArchive[1][2]='{}';const n=calls.length,before=JSON.stringify(f.grid.Monitor);f.archive();run('monTick_(b,o,Date.now()+240000)');assert.equal(calls.length,n);assert.equal(JSON.stringify(f.grid.Monitor),before);assert.match(f.grid.Ops[13][1],/^ARCHIVE_ERROR/);assert.match(f.grid.Ops[9][1],/^MONITOR_ERROR/)});
test('archive head deletion fails closed',()=>{const f=relFixture();f.archive();f.grid.MonitorArchive.splice(1);const n=calls.length;run('monTick_(b,o,Date.now()+240000)');assert.equal(calls.length,n);assert.match(f.grid.Ops[9][1],/^MONITOR_ERROR/)});
test('token diagnostics are sanitized and do not infer expiration',()=>{assert.equal(run("relDiagnostic_(new Error('GitHub authentication rejected'))"),'AUTH_REJECTED');assert.equal(run("relDiagnostic_(new Error('GitHub permission or rate limit rejected'))"),'ACCESS_OR_RATE_LIMIT');assert.equal(run("relDiagnostic_(new Error('secret raw value'))"),'READ_REJECTED')});
test('historical v0.9 actual terminal receipt still accepted, no repeat admission',()=>{const f=relFixture(),ev=JSON.parse(readFileSync(new URL('../orchestration/live-evidence.json',import.meta.url),'utf8'));ctx.r=ev.taskRow;assert.equal(run('autoTerminal_(r)'),'COMPLETED');f.grid.Commands.push(ev.taskRow);f.grid.Ops[10][1]='ON';run('autoTick_(q,o,Date.now()+240000)');assert.equal(f.grid.Commands.length,2);assert.equal(f.grid.Ops[11][1],ev.taskRow[0]+' COMPLETED')});
test('full worker invokes archive, monitor, task and dashboard without new trigger',()=>{const f=relFixture();f.grid.Commands.push(['TEST','VERSION','PENDING','','','','']);both();run('processCommands()');assert.equal(f.grid.Commands[1][3],targetVersion);assert.equal(f.grid.Ops[4][1],'OK');assert.equal(f.grid.MonitorArchive.length,2);assert.equal(f.grid.Health[0][1],targetVersion);assert.equal(f.grid.Health[13][1],'1');assert.equal(f.grid.Health[15][1],'COLLECTING_OR_REVIEW');now+=300000;run('processCommands()');assert.equal(f.grid.Health[13][1],'2')});


test('incremental chain audit detects old corruption within bounded sweep',()=>{
 const f=relFixture();f.archive();
 for(let i=0;i<24;i++){now+=1800000;both();run('monTick_(b,o,Date.now()+240000)');if(i%8===7)f.archive();}
 assert.ok(f.grid.MonitorArchive.length>=3);
 const old=f.grid.MonitorArchive[1][2];f.grid.MonitorArchive[1][2]=old+' ';
 // If old chunk is immediately previous, tail verification itself blocks before the audit.
 const before=JSON.stringify(f.grid.Monitor);for(let i=0;i<Math.ceil(f.grid.MonitorArchive.length/4)+2;i++){f.archive();if(/^ARCHIVE_ERROR/.test(f.grid.Ops[13][1]))break;}assert.equal(JSON.stringify(f.grid.Monitor),before);assert.match(f.grid.Ops[13][1],/^ARCHIVE_ERROR/);
 const c=calls.length;run('monTick_(b,o,Date.now()+240000)');assert.equal(calls.length,c);
});
test('health fallback marks stale metrics, does not falsely pass soak',()=>{
 const f=relFixture();f.archive();f.health();const at=f.grid.Health[1][1];f.grid.MonitorArchive[1][2]='{}';
 both();run('processCommands()');assert.equal(f.grid.Health[1][1],at);assert.match(f.grid.Health[10][1],/HEALTH_REVIEW_REQUIRED/);assert.equal(f.grid.Health[15][1],'COLLECTING_OR_REVIEW');assert.equal(f.grid.Ops[4][1],'OK')
});

if(candidate){
test('candidate actual wrapper uses pinned archive and no extra GET or storage writes',()=>{const f=relFixture();f.archive();const before=JSON.stringify(f.grid),p=JSON.stringify([...f.props]),n=calls.length;const v=run('executionReview_(q,new Date().toISOString())');assert.equal(v.capacities[3].used,16);assert.equal(v.capacities[2].used,1);assert.equal(JSON.stringify(f.grid),before);assert.equal(JSON.stringify([...f.props]),p);assert.equal(calls.length,n)});
test('candidate review rejects corrupted archive rather than false success',()=>{const f=relFixture();f.archive();f.grid.MonitorArchive[1][2]='{}';const n=calls.length;assert.throws(()=>run('executionReview_(q,new Date().toISOString())'));assert.equal(calls.length,n)});
}


if(runNow){
 const legacyRow=()=>JSON.parse(readFileSync(new URL('../reliability/live-evidence.json',import.meta.url),'utf8')).legacyTaskRow;
 const request=(id='NOW-OPS-20261209',schedule='')=>[id,'JOB_OPS_REVIEW_NOW','PENDING','','',schedule,''];
 const ready=()=>{const f=relFixture();f.grid.Commands.push(legacyRow());f.grid.Ops[10][1]='ON';both();run('monTick_(b,o,Date.now()+240000)');return f};
 test('Run Now full worker uses exact four-step plan; preserves scheduled job and GET budget',()=>{const f=ready(),old=JSON.stringify(f.grid.Commands[1]),n=calls.length;f.grid.Commands.push(request());for(let i=0;i<4;i++){if(i)now+=300000;run('processCommands()')}const r=f.grid.Commands[2],x=JSON.parse(r[3]);assert.equal(r[2],'DONE');assert.equal(x.outcome,'COMPLETED');assert.equal(x.counts.done,4);assert.equal(x.steps[3].result.execution,'READ_ONLY_REVIEW');assert.equal(x.steps[3].result.additionalGithubGets,0);assert.equal(calls.length,n);assert.equal(JSON.stringify(f.grid.Commands[1]),old);assert.equal(f.grid.Commands.length,3);assert.match(f.grid.Ops[11][1],/AUTO-V09-20261209 COMPLETED/);ctx.r=r;assert.equal(run("(()=>{const j=openCheckpoint_(r[6]);return checkpointTraceValid_(j,jobPlan_(j.command,j.version))&&JSON.stringify(jobOutput_(j,r[4]))===JSON.stringify(r.slice(2))})()"),true)});
 test('Run Now duplicate IDs and wrong day cannot execute',()=>{const f=ready();f.grid.Commands.push(request(),request(),request('NOW-OPS-20261210'));run('processCommands()');assert.deepEqual(f.grid.Commands.slice(2).map(r=>r[2]),['ERROR','ERROR','ERROR']);assert.equal(f.grid.Commands.length,5)});
 test('Run Now reserved identity denies other commands and nonempty schedule',()=>{const f=ready();f.grid.Commands.push(request('NOW-OPS-20261209','2026-12-09T00:00:00.000Z'),['NOW-OPS-20261208','PING','PENDING','','','','']);run('processCommands()');assert.deepEqual(f.grid.Commands.slice(2).map(r=>r[2]),['ERROR','ERROR'])});
 test('Run Now respects Task OFF and PAUSE',()=>{const f=ready();f.grid.Commands.push(request());f.grid.Ops[10][1]='OFF';run('processCommands()');assert.equal(f.grid.Commands[2][2],'PENDING');assert.equal(f.grid.Commands[2][6],'');f.grid.Ops[10][1]='ON';f.grid.Ops[1][1]='PAUSE';run('processCommands()');assert.equal(f.grid.Commands[2][6],'');f.grid.Ops[1][1]='RUN';run('processCommands()');assert.ok(f.grid.Commands[2][6])});
 test('Run Now waits for pending daily and does not duplicate scheduled job',()=>{const f=ready();f.grid.Commands[1]=['AUTO-V09-20261209','JOB_OPS_REVIEW','PENDING','','','2026-12-09T00:00:00.000Z',''];f.grid.Commands.push(request());run('processCommands()');assert.ok(f.grid.Commands[1][6]);assert.equal(f.grid.Commands[2][6],'');assert.equal(f.grid.Commands.length,3)});
 test('Run Now checkpoint resumes across UTC boundary, no new identity',()=>{ctx.t='2026-12-09T23:59:00.000Z';ctx.next='2026-12-10T00:04:00.000Z';assert.equal(run("nowIdentity_('NOW-OPS-20261209','',sealCheckpoint_(newJob_('NOW-OPS-20261209',NOW_COMMAND,'',t)),next)"),true);assert.equal(run("nowIdentity_('NOW-OPS-20261209','','',next)"),false);assert.throws(()=>run("nowIdentity_('NOW-OPS-20261209','','{}',next)"))});
 test('scheduled next day admission defers pending manual review',()=>{const f=ready();f.grid.Commands.push(request());now=Date.parse('2026-12-10T00:00:00.000Z');run('autoTick_(q,o,Date.now()+240000)');assert.equal(f.grid.Commands.length,3);assert.equal(f.grid.Ops[11][1],'RUN_NOW_ACTIVE')});
}

console.log(JSON.stringify({classification:'autonomous monitor VM fixtures; HTTP and Sheets mocked',total:tests.length,passed:tests.filter(x=>x.passed).length,failed:tests.filter(x=>!x.passed)}));if(tests.some(x=>!x.passed))process.exitCode=1;
