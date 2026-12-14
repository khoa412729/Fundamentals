'use strict';
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const path=require('node:path');
const source=path.join(__dirname,'Code-android-candidate.gs');
const code=fs.readFileSync(source,'utf8');
let clock=Date.parse('2026-12-12T06:09:00.000Z'),mode='RUN',data=[],formulaRows=[],locked=false,registered=true;
const props=new Map(),id='ANDROID-REQ-'+'1'.repeat(32),rid='ANDROID-REC-'+'1'.repeat(32),key='ab'.repeat(32),blob=crypto.createHash('sha1').update('blob '+Buffer.byteLength(code)+'\0').update(code).digest('hex');
class FakeDate extends Date{constructor(...a){super(...(a.length?a:[clock]))}static now(){return clock}}
const headers=['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'];
const range=(r,c,n,m)=>({getValues:()=>Array.from({length:n},(_,i)=>Array.from({length:m},(_,j)=>r+i===1?headers[c+j-1]:(data[r+i-2]?.[c+j-1]??''))),getFormulas:()=>Array.from({length:n},(_,i)=>Array.from({length:m},(_,j)=>formulaRows[r+i-2]?.[c+j-1]??'')),setNumberFormat(){return this},setValues(v){assert(locked);for(let i=0;i<n;i++)for(let j=0;j<m;j++)data[r+i-2][c+j-1]=v[i][j];return this}});
const ops={getRange:()=>({getValues:()=>[['Setting','Value'],['Worker mode',mode]],getFormulas:()=>[['',''],['','']],setNumberFormat(){return this},setValues(){return this}})};
const reg={getLastRow:()=>32,getRange:()=>({getValues:()=>Array.from({length:31},(_,i)=>[i===29&&registered?'JOB_ANDROID_HEALTH':i===30&&registered?'ANDROID_HEALTH_RECEIPT':'OTHER_'+i]),getFormulas:()=>Array.from({length:31},()=>[''])})};
const sheet={getLastRow:()=>data.length+1,getRange:range,getParent:()=>book},book={getId:()=> '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ',getSheetByName:n=>n==='Commands'?sheet:n==='Ops'?ops:n==='Registry'?reg:null};
const ctx=vm.createContext({console,Date:FakeDate,Utilities:{DigestAlgorithm:{SHA_256:'sha256'},Charset:{UTF_8:'utf8'},computeDigest:(a,s)=>Array.from(crypto.createHash('sha256').update(s,'utf8').digest()),computeHmacSha256Signature:(v,k)=>Array.from(crypto.createHmac('sha256',k).update(v).digest())},PropertiesService:{getScriptProperties:()=>({getProperty:k=>props.get(k)||null})},SpreadsheetApp:{openById:id=>{assert.equal(id,book.getId());return book},getActiveSpreadsheet:()=>{throw Error('headless has no active spreadsheet')},flush(){}},LockService:{getScriptLock:()=>({tryLock(){assert(!locked);locked=true;return true},releaseLock(){locked=false}})}});
vm.runInContext(code,ctx);vm.runInContext('selfTest()',ctx);
vm.runInContext('relArchiveTick_=()=>{};monTick_=()=>{};autoTick_=()=>{};relHealth_=()=>{};relHealthFallback_=()=>{};',ctx);
let checks=0;const check=(v)=>{assert.ok(v);checks++};const run=()=>{vm.runInContext('processCommands()',ctx);assert(!locked)};
const req=()=>[id,'JOB_ANDROID_HEALTH','PENDING','','','',''];
data=[req(),['PING-LOCAL','PING','PENDING','','','','']];run();check(data[0][2]==='ERROR');check(data[1][3]==='PONG');
props.set('ANDROID_V02_ENABLED','ON');props.set('ANDROID_V02_APPROVED_ID',id);props.set('ANDROID_V02_KEY',key);props.set('ANDROID_V02_SOURCE_BLOB',blob);
data=[req()];run();check(data[0][2]==='ERROR'); // Legacy grant must not rearm.
props.set('ANDROID_V25_ENABLED','ON');props.set('ANDROID_V25_APPROVED_ID',id);props.set('ANDROID_V25_KEY',key);props.set('ANDROID_V25_SOURCE_BLOB',blob);data=[req()];run();check(data[0][2]==='ERROR');
props.set('ANDROID_V26_ENABLED','ON');props.set('ANDROID_V26_APPROVED_ID',id);props.set('ANDROID_V26_KEY',key);props.set('ANDROID_V26_SOURCE_BLOB',blob);
data=[req()];registered=false;run();check(data[0][2]==='ERROR');registered=true;
data=[req()];mode='PAUSE';run();check(data[0][2]==='PENDING');mode='RUN';
data=[req(),req()];run();check(data.every(r=>r[2]==='ERROR'));
data=[[id,'PING','PENDING','','','','']];run();check(data[0][2]==='ERROR');
data=[req()];formulaRows=[['=bad','','','','','','']];run();check(data[0][2]==='ERROR');formulaRows=[];
data=[req(),['ZALO-REQ-test123456','JOB_ZALO_READ_SUMMARY','PENDING','','','','']];run();check(data[0][2]==='DONE');check(data[1][2]==='DONE');check(JSON.parse(data[1][3]).state.version==='1.1.2');
const parent=JSON.parse(JSON.stringify(data[0])),ticket=JSON.parse(parent[3]),t=JSON.parse(ticket.payload);check(t.target==='ANDROID'&&t.version==='1.1.12'&&t.revision===26&&t.sourceBlob===blob);
fs.writeFileSync('ticket.json',JSON.stringify(ticket));fs.writeFileSync('pin.txt',blob);
clock+=1000;const q={id,target:'ANDROID',scope:t.scope,ticketDigest:crypto.createHash('sha256').update(ticket.payload).digest('hex'),finishedAt:new Date(clock).toISOString(),integrity:true};
function signed(q){const payload=JSON.stringify(q);return JSON.stringify({payload,mac:crypto.createHmac('sha256',key).update('acc-android-v02:receipt:'+payload).digest('hex')})}
function rec(q=q0){return [rid,'ANDROID_HEALTH_RECEIPT','PENDING','','','',signed(q)]}const q0=q;
data=[parent,rec()];formulaRows=[['=bad','','','','','','']];run();check(data[1][2]==='ERROR');formulaRows=[];
for(const patch of [{target:'ZENNY'},{scope:'SHELL'},{ticketDigest:'0'.repeat(64)},{integrity:false}]){data=[parent,rec({...q,...patch})];run();check(data[1][2]==='ERROR')}
data=[parent,rec()];run();check(data[1][2]==='DONE');check(JSON.parse(data[1][3]).status==='ANDROID_RECEIPT_ACCEPTED');const before=JSON.stringify(data);run();check(JSON.stringify(data)===before);
data.push(rec());run();check(data[2][2]==='ERROR');
data=[parent,rec()];clock+=900000;run();check(data[1][2]==='ERROR');
if(process.argv.includes('--cross')){
 clock=Date.parse('2026-12-12T06:09:02.000Z');data=[parent,[rid,'ANDROID_HEALTH_RECEIPT','PENDING','','','',fs.readFileSync('python-receipt.json','utf8')]];run();check(data[1][2]==='DONE');check(JSON.parse(data[1][3]).status==='ANDROID_RECEIPT_ACCEPTED');
}
console.log(JSON.stringify({status:'PASS_WORKER_INTEGRATION_FIXTURES',checks,production_jobs:0,source_blob:blob}));
