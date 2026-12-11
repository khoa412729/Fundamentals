'use strict';
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const code=fs.readFileSync('../apps-script/Code-v1.1.2.gs','utf8');
let clock=Date.parse('2026-12-11T00:00:00.000Z'),mode='RUN',data=[],formulaRows=[],flushes=0,locked=false;
class FakeDate extends Date {constructor(...a){super(...(a.length?a:[clock]))}static now(){return clock}}
const headers=['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'];
const range=(r,c,n,m)=>({
 getValues:()=>Array.from({length:n},(_,i)=>Array.from({length:m},(_,j)=>r+i===1?headers[c+j-1]:(data[r+i-2]?.[c+j-1]??''))),
 getFormulas:()=>Array.from({length:n},(_,i)=>Array.from({length:m},(_,j)=>formulaRows[r+i-2]?.[c+j-1]??'')),
 setNumberFormat(){return this},
 setValues(v){for(let i=0;i<n;i++)for(let j=0;j<m;j++)data[r+i-2][c+j-1]=v[i][j];return this}
});
const ops={getRange:(r,c,n,m)=>({getValues:()=>[['Setting','Value'],['Worker mode',mode]],getFormulas:()=>[['',''],['','']],setNumberFormat(){return this},setValues(){return this}})};
const sheet={getLastRow:()=>data.length+1,getRange:range,getParent:()=>book};
const book={getId:()=> '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ',getSheetByName:n=>n==='Commands'?sheet:n==='Ops'?ops:null};
const ctx=vm.createContext({console,Date:FakeDate,Utilities:{DigestAlgorithm:{SHA_256:'sha256'},Charset:{UTF_8:'utf8'},computeDigest:(a,s)=>Array.from(crypto.createHash('sha256').update(s,'utf8').digest())},SpreadsheetApp:{getActiveSpreadsheet:()=>book,flush:()=>flushes++},LockService:{getScriptLock:()=>({tryLock(){assert(!locked);locked=true;return true},releaseLock(){locked=false}})}});
vm.runInContext(code,ctx);
vm.runInContext('relArchiveTick_=()=>{};monTick_=()=>{};autoTick_=()=>{};relHealth_=()=>{};relHealthFallback_=()=>{};',ctx);
const run=()=>{vm.runInContext('processCommands()',ctx);assert(!locked)};
const id='ZALO-REQ-worker20261211',rid='ZALO-REC-worker20261211';
const request=(x=id)=>[x,'JOB_ZALO_READ_SUMMARY','PENDING','','','',''];
let n=0;
function test(name,f){f();n++;console.log('PASS '+name)}
const agg={status:'READ_PASS',scope:'SELF_CHAT_VISIBLE_AGGREGATE',count:4,categories:{TEST:2,OTHER:2,REVIEW_CANDIDATE:0},review_required:0,raw_messages_exported:false,auto_create:false};
let payload;
test('actual processCommands issues ticket',()=>{data=[request(),['PING-LOCAL','PING','PENDING','','','','']];run();assert.equal(data[0][2],'DONE');assert.equal(data[1][3],'PONG');const e=JSON.parse(data[0][3]);payload={requestId:id,ticketDigest:e.digest,localJobId:'1'.repeat(32),localResultDigest:'2'.repeat(64),finishedAt:'2026-12-11T00:00:01.000Z',aggregate:agg}});
test('actual processCommands accepts receipt',()=>{clock+=1000;data.push([rid,'ZALO_READ_RECEIPT','PENDING','','','',JSON.stringify(payload)]);run();assert.equal(data[2][2],'DONE');assert.equal(JSON.parse(data[2][3]).status,'HOST_RECEIPT_ACCEPTED')});
test('replay leaves terminal rows unchanged',()=>{const before=JSON.stringify(data);run();assert.equal(JSON.stringify(data),before)});
test('duplicate row rejected',()=>{data.push([rid,'ZALO_READ_RECEIPT','PENDING','','','',JSON.stringify(payload)]);run();assert.equal(data[3][2],'ERROR')});
test('paused worker leaves request untouched',()=>{mode='PAUSE';data.push(request('ZALO-REQ-paused1234'));run();assert.equal(data[4][2],'PENDING');mode='RUN'});
test('formula-bearing request rejected',()=>{formulaRows[4]=['=bad','','','','','',''];run();assert.equal(data[4][2],'ERROR')});
console.log(JSON.stringify({status:'PASS_WORKER_REHEARSAL',passed:n,scope:'real candidate worker, mocked Sheets and maintenance; not live cloud'}));
