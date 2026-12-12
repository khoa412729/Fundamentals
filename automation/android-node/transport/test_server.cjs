const vm=require('node:vm'),fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
let now=1700000000000,props=new Map(),checks=0;
const key='ab'.repeat(32), hex=x=>Buffer.from(x).toString('hex');
const ctx={Date:class extends Date{constructor(...a){super(...(a.length?a:[now]))}static now(){return now}},Utilities:{Charset:{UTF_8:'UTF-8'},DigestAlgorithm:{SHA_256:'SHA-256'},getUuid:()=> '12345678-1234-4234-8234-123456789abc',computeHmacSha256Signature:(v,k)=>[...crypto.createHmac('sha256',k).update(v).digest()],computeDigest:(a,v)=>[...crypto.createHash('sha256').update(v).digest()]},PropertiesService:{getScriptProperties:()=>({getProperty:k=>props.get(k)||null,setProperty:(k,v)=>props.set(k,v)})},LockService:{getScriptLock:()=>({waitLock(){},tryLock(){return true},releaseLock(){}})},ContentService:{MimeType:{JSON:1},createTextOutput:t=>({t,setMimeType(){return this}})},console};
vm.createContext(ctx);vm.runInContext(fs.readFileSync('Code.gs','utf8'),ctx);
function check(v){assert.ok(v);checks++}
const mac=(kind,p)=>crypto.createHmac('sha256',key).update('android-pilot-v1:'+kind+':'+p).digest('hex');
const request=(q,invalid=false)=>{let payload=JSON.stringify({ts:Math.floor(now/1000),nonce:'12'.repeat(16),...q});return JSON.parse(ctx.doPost({postData:{contents:JSON.stringify({payload,mac:invalid?'0'.repeat(64):mac('req',payload)})}}).t)};
const signed=(r)=>{check(r.mac===mac('res',r.payload));return JSON.parse(r.payload)};
check(request({action:'poll'}).status==='DENIED');props.set('PILOT_KEY',key);check(ctx.initializePilot()==='PILOT_READY_30_MINUTES');assert.throws(()=>ctx.initializePilot());checks++;
check(request({action:'poll'},true).status==='DENIED');check(request({action:'poll',ts:0}).status==='DENIED');check(request({action:'shell'}).status==='DENIED');check(request({action:'poll',cmd:'ls'}).status==='DENIED');
let p=signed(request({action:'poll'}));check(p.status==='PROBE_ONLY');
let result={node_version:'0.1',integrity:true,termux_environment:true};
check(request({action:'ack',id:'wrong',result}).status==='DENIED');check(request({action:'ack',id:p.id,result:{...result,integrity:false}}).status==='DENIED');
let a=signed(request({action:'ack',id:p.id,result}));check(a.status==='RECORDED');check(a.digest===crypto.createHash('sha256').update(JSON.stringify(result)).digest('hex'));
let old=props.get('PILOT_STATE');check(signed(request({action:'ack',id:p.id,result})).status==='ALREADY_RECORDED');check(props.get('PILOT_STATE')===old);check(signed(request({action:'poll'})).status==='COMPLETE');now+=1801000;check(request({action:'poll'}).status==='DENIED');console.log(JSON.stringify({status:'PASS_SERVER_FIXTURES',checks,cloud_live:false}));
