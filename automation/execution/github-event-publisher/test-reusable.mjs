import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const code=fs.readFileSync(new URL('./Code-reusable.gs',import.meta.url),'utf8');
const A='CHATGPT-ACC-CHAIN-20261213-A', B='CHATGPT-ACC-CHAIN-20261213-B';
let pass=0;
function test(name,fn){fn();pass++;console.log('PASS '+name);}
function fixture(){
 let time=Date.parse('2026-12-13T03:00:00Z'),rows=[],triggers=[],fail=false;
 const token='github_pat_'+'x'.repeat(40),p=new Map([['RP_ENABLED','ON'],['RP_TOKEN',token]]),u=new Map(),calls=[];
 const pr={number:10,title:'[ACC-EVENT-TEST-02]',draft:true,merged:false,head:{ref:'acc-github-publisher-pilot'},base:{ref:'main'},state:'open',body:'pilot'};
 const props=m=>({getProperty:k=>m.get(k)??null,setProperty:(k,v)=>m.set(k,v),deleteProperty:k=>m.delete(k)});
 class Clock extends Date{constructor(...a){super(...(a.length?a:[time]));}static now(){return time;}}
 const response=(status,data)=>({getResponseCode:()=>status,getContentText:()=>JSON.stringify(data)});
 const ctx=vm.createContext({Date:Clock,console:{log(){}},PropertiesService:{getScriptProperties:()=>props(p),getUserProperties:()=>props(u)},LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},ScriptApp:{getOAuthToken:()=> 'MOCK',getProjectTriggers:()=>triggers,deleteTrigger:t=>{triggers=triggers.filter(x=>x!==t)},newTrigger:n=>({timeBased:()=>({everyMinutes:m=>({create(){assert.equal(m,5);triggers.push({getHandlerFunction:()=>n})}})})})},UrlFetchApp:{fetch:(url,opt)=>{
 if(url.startsWith('https://sheets.googleapis.com/'))return response(200,{values:[['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'],...rows]});
 assert.equal(url,'https://api.github.com/repos/khoa412729/Fundamentals/pulls/10');
 if(opt.method==='patch'){const v=JSON.parse(opt.payload);calls.push(v);if(fail&&v.state==='open')throw Error('uncertain');Object.assign(pr,v);}
 return response(200,pr);
 }}});
 vm.runInContext(code,ctx);
 const stamp=()=>new Date(time).toISOString();
 return {p,u,pr,calls,rows,advance:ms=>time+=ms,fail:()=>fail=true,arm:()=>vm.runInContext('armReusablePublisher()',ctx),tick:()=>vm.runInContext('reusablePublisherTick()',ctx),state:()=>JSON.parse(p.get('RP_STATE')),triggers:()=>triggers.length,addA:()=>{const t=stamp();rows.push([A,'SYSTEM_HEALTH','DONE',JSON.stringify({runtimeVersion:'1.1.6',workerTriggers:1,maxBatch:20,checkedAtUtc:t}),t]);},addB:()=>rows.push([B,'PING','DONE','PONG',stamp()])};
}
test('arm once and wait without external mutations',()=>{const f=fixture();assert.equal(f.arm(),'ARMED');assert.equal(f.triggers(),1);assert.equal(f.p.has('RP_TOKEN'),false);assert.equal(f.tick(),'WAITING');assert.equal(f.calls.length,0);assert.throws(()=>f.arm());});
test('two ordered events use one fixed PR and clean up',()=>{const f=fixture();f.arm();f.advance(1000);f.addA();assert.equal(f.tick(),'EVENT_SENT');assert.equal(f.calls.length,3);assert.match(f.calls[0].body,/STAGE=1/);assert.deepEqual(f.calls.slice(1),[{state:'closed'},{state:'open'}]);assert.equal(f.tick(),'WAITING');f.advance(1000);f.addB();assert.equal(f.tick(),'SUBMITTED');assert.equal(f.calls.length,6);assert.match(f.calls[3].body,/STAGE=2/);assert.equal(f.triggers(),0);assert.equal(f.u.has('RP_TOKEN'),false);assert.equal(f.p.get('RP_ENABLED'),'OFF');assert.equal(f.tick(),'SUBMITTED');assert.equal(f.calls.length,6);});
test('old IDs rejected before arm',()=>{const f=fixture();f.addA();assert.throws(()=>f.arm());assert.equal(f.triggers(),0)});
test('pending receipt does not publish',()=>{const f=fixture();f.arm();f.rows.push([A,'SYSTEM_HEALTH','PENDING']);assert.equal(f.tick(),'WAITING');assert.equal(f.calls.length,0)});
test('duplicate ID holds',()=>{const f=fixture();f.arm();f.addA();f.addA();assert.equal(f.tick(),'HOLD');assert.equal(f.calls.length,0)});
test('invalid health result holds',()=>{const f=fixture();f.arm();f.addA();f.rows[0][3]='{}';assert.equal(f.tick(),'HOLD');assert.equal(f.calls.length,0)});
test('wrong PR identity blocks enrollment',()=>{const f=fixture();f.pr.draft=false;assert.throws(()=>f.arm())});
test('expiry prevents publication',()=>{const f=fixture();f.arm();f.advance(7200001);f.addA();assert.equal(f.tick(),'HOLD');assert.equal(f.calls.length,0)});
test('disable prevents publication',()=>{const f=fixture();f.arm();f.addA();f.p.set('RP_ENABLED','OFF');assert.equal(f.tick(),'HOLD');assert.equal(f.calls.length,0)});
test('uncertain reopen stops and does not retry',()=>{const f=fixture();f.arm();f.addA();f.fail();assert.equal(f.tick(),'HOLD');assert.equal(f.calls.length,3);assert.equal(f.tick(),'HOLD');assert.equal(f.calls.length,3);assert.equal(f.u.has('RP_TOKEN'),false)});
test('persisted SENDING never replays',()=>{const f=fixture();f.arm();const s=f.state();s.phase='SENDING';f.p.set('RP_STATE',JSON.stringify(s));assert.equal(f.tick(),'HOLD');assert.equal(f.calls.length,0)});
console.log(JSON.stringify({passed:pass,classification:'offline mock tests only'}));
