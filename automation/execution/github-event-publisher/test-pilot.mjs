import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source=fs.readFileSync(new URL('./Code.gs',import.meta.url),'utf8');
let passed=0;
function test(name,fn){fn();passed++;console.log('PASS '+name);}
function fixture(opts={}){
 const now=Date.parse('2026-12-13T02:30:00Z'),stamp='2026-12-13T01:23:15.734Z';
 const id='CHATGPT-ACC-20261213-01',workbook='fixture_workbook_123456789';
 const token='github_pat_'+'x'.repeat(32);
 const row=[id,'SYSTEM_HEALTH','DONE',JSON.stringify({runtimeVersion:'1.1.6',workerTriggers:1,maxBatch:20,checkedAtUtc:stamp}),stamp];
 if(opts.pending)row[2]='PENDING';
 if(opts.wrong)row[3]=JSON.stringify({runtimeVersion:'1.1.4',workerTriggers:1,maxBatch:20,checkedAtUtc:stamp});
 const p=new Map(Object.entries({GP_ENABLED:'ON',GP_WORKBOOK_ID:workbook,GP_TOKEN:token})),u=new Map(),calls=[],logs=[];
 let triggers=[];
 const prop=m=>({getProperty:k=>m.get(k)??null,setProperty:(k,v)=>m.set(k,v),deleteProperty:k=>m.delete(k)});
 class Clock extends Date{constructor(...args){super(...(args.length?args:[now]));}static now(){return now;}}
 const res=(code,body)=>({getResponseCode:()=>code,getContentText:()=>JSON.stringify(body)});
 const ctx=vm.createContext({Date:Clock,console:{log:m=>logs.push(m)},PropertiesService:{getScriptProperties:()=>prop(p),getUserProperties:()=>prop(u)},LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},ScriptApp:{getOAuthToken:()=> 'MOCK_GOOGLE',getProjectTriggers:()=>triggers,deleteTrigger:t=>{triggers=triggers.filter(x=>x!==t)},newTrigger:name=>({timeBased:()=>({after:ms=>({create(){assert.equal(ms,60000);triggers.push({getHandlerFunction:()=>name});}})})})},UrlFetchApp:{fetch:(url,arg)=>{
 calls.push({url,arg});
 if(url.startsWith('https://sheets.googleapis.com/'))return res(200,{values:[['ID','Command','Status','Result','Processed UTC'],row,...(opts.duplicate?[row]:[])]});
 if(arg.method==='get')return res(200,opts.existing?[{number:1}]:[]);
 if(opts.network)throw Error('network');
 return res(opts.http??201,{number:10,title:'[ACC-EVENT-TEST-02]',draft:true,head:{ref:'acc-github-publisher-pilot'},base:{ref:'main'}});
 }}});
 vm.runInContext(source,ctx);
 return {p,u,calls,logs,arm:()=>vm.runInContext('armAccEventPilot()',ctx),run:()=>vm.runInContext('publishAccEventOnce()',ctx),state:()=>JSON.parse(p.get('GP_STATE')),triggers:()=>triggers.length,posts:()=>calls.filter(c=>c.arg.method==='post')};
}
test('owner arm installs exactly one delayed trigger',()=>{const f=fixture();assert.equal(f.arm(),'ARMED');assert.equal(f.triggers(),1);assert.equal(f.p.has('GP_TOKEN'),false);assert.throws(()=>f.arm());assert.equal(f.posts().length,0);});
test('valid receipt opens exactly one draft PR then cleans up',()=>{const f=fixture();f.arm();assert.equal(f.run(),'SUBMITTED');assert.equal(f.run(),'SUBMITTED');assert.equal(f.posts().length,1);const payload=JSON.parse(f.posts()[0].arg.payload);assert.equal(payload.title,'[ACC-EVENT-TEST-02]');assert.equal(payload.head,'acc-github-publisher-pilot');assert.equal(payload.base,'main');assert.equal(payload.draft,true);assert.equal(f.u.has('GP_TOKEN'),false);assert.equal(f.triggers(),0);assert.equal(f.p.get('GP_ENABLED'),'OFF');assert.ok(!f.logs.join(' ').includes('github_pat_'));});
test('pending task does not arm',()=>{const f=fixture({pending:true});assert.throws(()=>f.arm());assert.equal(f.triggers(),0);});
test('incorrect runtime does not arm',()=>{const f=fixture({wrong:true});assert.throws(()=>f.arm());});
test('duplicate task blocks arm',()=>{const f=fixture({duplicate:true});assert.throws(()=>f.arm());});
test('existing PR blocks POST',()=>{const f=fixture({existing:true});f.arm();assert.equal(f.run(),'HOLD');assert.equal(f.posts().length,0);});
test('expired pilot blocks POST',()=>{const f=fixture();f.arm();const s=f.state();s.expires=0;f.p.set('GP_STATE',JSON.stringify(s));assert.equal(f.run(),'HOLD');assert.equal(f.posts().length,0);});
test('disabled pilot blocks POST',()=>{const f=fixture();f.arm();f.p.set('GP_ENABLED','OFF');assert.equal(f.run(),'HOLD');assert.equal(f.posts().length,0);});
test('uncertain HTTP outcome is not retried',()=>{const f=fixture({network:true});f.arm();assert.equal(f.run(),'HOLD');assert.equal(f.run(),'HOLD');assert.equal(f.posts().length,1);});
test('GitHub 403 is not retried',()=>{const f=fixture({http:403});f.arm();assert.equal(f.run(),'HOLD');assert.equal(f.run(),'HOLD');assert.equal(f.posts().length,1);});
test('durable SENDING state blocks replay',()=>{const f=fixture();f.arm();const s=f.state();s.phase='SENDING';f.p.set('GP_STATE',JSON.stringify(s));assert.equal(f.run(),'HOLD');assert.equal(f.posts().length,0);});
console.log(JSON.stringify({passed,classification:'offline mocked tests only'}));
