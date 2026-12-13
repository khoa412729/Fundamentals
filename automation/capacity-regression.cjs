const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(process.argv[2]||path.join(__dirname,'apps-script/Code-v1.1.8-scope-candidate.gs'),'utf8');
const props=new Map(),U={DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,s)=>Array.from(crypto.createHash('sha256').update(s,'utf8').digest(),b=>b>127?b-256:b)};
const ctx=vm.createContext({console,assert,Utilities:U,PropertiesService:{getScriptProperties:()=>({getProperty:k=>props.get(k)??null})}});
vm.runInContext(src,ctx);
const run=s=>vm.runInContext(s,ctx,{timeout:15000});
let checks=0;function test(n,fn){fn();checks++;console.log('PASS '+n)}
run("selfTest()");
test('existing history count is not an admission cap',()=>{assert.equal(run("queueWithinLimit_(10001)"),true);assert.equal(run("queueWithinLimit_(-1)"),false)});
test('owner queue cap affects new append, not existing work',()=>{props.set('ACC_MAX_QUEUE_ROWS','1000');assert.equal(run("ownerAppendAllowed_('ACC_MAX_QUEUE_ROWS',1001)"),false);assert.equal(run("queueWithinLimit_(1001)"),true);props.delete('ACC_MAX_QUEUE_ROWS');assert.equal(run("ownerAppendAllowed_('ACC_MAX_QUEUE_ROWS',1001)"),true)});
test('monitor and archive independent owner caps',()=>{for(const [k,n] of [['ACC_MAX_MONITOR_ROWS',5001],['ACC_MAX_ARCHIVE_CHUNKS',2001]]){assert.equal(run("ownerAppendAllowed_('"+k+"',"+n+")"),true);props.set(k,String(n));assert.equal(run("ownerAppendAllowed_('"+k+"',"+n+")"),false);props.delete(k)}});
test('grow existing grid by exact missing row, no other mutation',()=>{run("var grid={used:1001,max:1001,added:0,getLastRow(){return this.used},getMaxRows(){return this.max},insertRowsAfter(start,n){assert.equal(start,this.max);this.max+=n;this.added+=n}};ensureAppendRow_(grid,1002);assert.equal(grid.added,1);ensureAppendRow_(grid,1002);assert.equal(grid.added,1);assert.throws(()=>ensureAppendRow_(grid,1003),/Append position changed/)")});
test('historical capacity checkpoints keep original semantics',()=>{run("var oldCap={asOfUtc:'2026-12-13T13:00:00.000Z',queueRows:899,monitorRows:4499,queueSoft:900,monitorSoft:4500};assert.equal(opsCapacityGate_(oldCap,'1.1.6'),true);assert.equal(opsCapacityGate_({...oldCap,queueRows:1001},'1.1.6'),false);assert.equal(opsCapacityGate_({...oldCap,queueRows:1001,capacityPolicy:'OWNER_APPEND_V1'},'1.1.6'),false)")});
test('read-only review can report counts above historical thresholds',()=>{run("assert.equal(opsCapacityGate_({...oldCap,queueRows:1001,monitorRows:5001,capacityPolicy:'OWNER_APPEND_V1'}),true);assert.equal(opsCapacityGate_({...oldCap,queueRows:-1,capacityPolicy:'OWNER_APPEND_V1'}),false);assert.equal(opsCapacityGate_({...oldCap,capacityPolicy:'UNKNOWN'}),false)")});
test('archive header reader accepts >2000 chunks',()=>{run("var archive={getLastRow:()=>2002,getRange:()=>({getValues:()=>[REL_HEADER],getFormulas:()=>[['','','','']]})};assert.equal(relArchive_({getSheetByName:()=>archive}),archive)")});
test('active monitor reader accepts >5000 rows, without skipping validation',()=>{run("var mon={getLastRow:()=>5002,getRange:()=>({getValues:()=>[MON_HEADERS,...Array.from({length:5001},()=>Array(7).fill(''))],getFormulas:()=>Array.from({length:5002},()=>Array(7).fill(''))})};assert.equal(relActive_({getSheetByName:()=>mon}).rows.length,5001)")});
test('capacity report distinguishes advisory threshold from configured cap',()=>{run("var report=executionReviewResult_('2026-12-13T13:00:00.000Z',1001,[],2001,0,{queue:null,monitor:null,archive:null});assert.equal(report.capacities[0].state,'REVIEW');assert.equal(report.capacities[0].limit,null);assert.equal(report.capacities[2].state,'REVIEW');var capped=executionReviewResult_('2026-12-13T13:00:00.000Z',1001,[],2001,0,{queue:1000,monitor:null,archive:2000});assert.equal(capped.capacities[0].state,'AT_LIMIT');assert.equal(capped.capacities[0].remaining,0)")});
test('real worker loop drains a queue beyond 1000 rows and rejects duplicate IDs',()=>{run(`
var stamp='2026-12-13T13:00:00.000Z';
var data=[HEADERS,...Array.from({length:1001},(_,i)=>['H'+i,'PING','DONE','PONG',stamp,'','']),['fresh','PING','PENDING','','','',''],['H0','PING','PENDING','','','','']];
var opData=[['Setting','Value'],['Worker mode','RUN'],['Instruction',''],['Last worker UTC',''],['Last worker status',''],['Processed transitions',''],['Deferred row errors','']];
function sheetMock(rows){return {getLastRow:()=>rows.length,getMaxRows:()=>rows.length,getParent:()=>book,getRange:(r,c,n,w)=>({getValues:()=>Array.from({length:n},(_,i)=>Array.from({length:w},(_,j)=>rows[r-1+i]?.[c-1+j]??'')),getFormulas:()=>Array.from({length:n},()=>Array(w).fill('')),setNumberFormat(){return this},setValues(v){for(let i=0;i<v.length;i++){let row=rows[r-1+i]??(rows[r-1+i]=[]);v[i].forEach((x,j)=>row[c-1+j]=x)}return this}})}}
var book={getId:()=>EXPECTED_ID,getSheetByName:n=>n==='Commands'?sheetMock(data):n==='Ops'?sheetMock(opData):null};
globalThis.SpreadsheetApp={getActiveSpreadsheet:()=>book,flush(){}};
globalThis.LockService={getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})};
zblBeginLocked_=()=>null;relArchiveTick_=()=>{};monTick_=()=>{};autoTick_=()=>{};relHealth_=()=>{};zennyExecutionRelayLocked_=()=>{};
var outcome=processCommands();assert.equal(outcome.processed,2);assert.equal(outcome.status,'OK');assert.equal(data[1002][2],'DONE');assert.equal(data[1002][3],'PONG');assert.equal(data[1003][2],'ERROR');assert.match(data[1003][3],/duplicate/);
`)});
console.log('CAPACITY_REGRESSION '+checks+'/'+checks+' PASS');
