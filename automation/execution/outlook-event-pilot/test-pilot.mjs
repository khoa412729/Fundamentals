import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source=fs.readFileSync(new URL('./Code.gs',import.meta.url),'utf8');
const m=JSON.parse(fs.readFileSync(new URL('./appsscript.json',import.meta.url),'utf8'));
assert.deepEqual(m.oauthScopes.sort(),['https://www.googleapis.com/auth/spreadsheets.readonly','https://www.googleapis.com/auth/script.external_request','https://www.googleapis.com/auth/script.scriptapp'].sort());
let count=0;
function test(name,fn){fn();count++;console.log('PASS '+name);}
function fixture(opts={}){
 const id='CHATGPT-ACC-20261213-01',stamp='2026-12-13T01:23:15.734Z',now=Date.parse('2026-12-13T02:00:00Z');
 const cfg={clientId:'00000000-0000-4000-8000-000000000001',workbook:'example_workbook_id_123456',recipient:'fixture@gmail.com',task:id};
 const p=new Map(Object.entries({EP_CLIENT_ID:cfg.clientId,EP_WORKBOOK_ID:cfg.workbook,EP_RECIPIENT:cfg.recipient,EP_TASK_ID:id,EP_ENABLED:'ON',EP_STATE:JSON.stringify({phase:'READY',config:cfg,expires:now+600000})}));
 const u=new Map([['EP_TOKEN','MOCK-NOT-A-REAL-TOKEN']]);let triggers=[{getHandlerFunction:()=> 'publishOutlookPilot'}];const calls=[];const logs=[];
 const row=[id,'SYSTEM_HEALTH','DONE',JSON.stringify({runtimeVersion:'1.1.6',workerTriggers:1,maxBatch:20,checkedAtUtc:stamp}),stamp,'',''];
 const values=opts.rows||[row];
 const prop=x=>({getProperty:k=>x.get(k)??null,setProperty:(k,v)=>x.set(k,v),deleteProperty:k=>x.delete(k)});
 const response={sheets:[{properties:{title:'Commands',gridProperties:{rowCount:1000}},data:[{rowData:[['ID','Command','Status','Result','Processed UTC','Not Before UTC','Checkpoint JSON'],...values].map(r=>({values:r.map(x=>({effectiveValue:{stringValue:x},userEnteredValue:{stringValue:x}}))}))}]}]};
 if(opts.formula)response.sheets[0].data[0].rowData[1].values[2].userEnteredValue={formulaValue:'=A1'};
 class Clock extends Date{constructor(...args){super(...(args.length?args:[now]));}static now(){return now;}}
 const ctx=vm.createContext({Date:Clock,PropertiesService:{getScriptProperties:()=>prop(p),getUserProperties:()=>prop(u)},LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},ScriptApp:{getProjectTriggers:()=>triggers,deleteTrigger:t=>{triggers=triggers.filter(x=>x!==t)}},Sheets:{Spreadsheets:{get:()=>response}},UrlFetchApp:{fetch:(url,arg)=>{calls.push({url,arg});if(opts.networkError)throw Error('network');return {getResponseCode:()=>opts.http??202};}},console:{log:s=>logs.push(s)}});
 vm.runInContext(source,ctx);
 return {p,u,calls,logs,row,cfg,ctx,run:()=>vm.runInContext('publishOutlookPilot()',ctx),state:()=>JSON.parse(p.get('EP_STATE')),triggers:()=>triggers.length};
}
test('least privilege manifest',()=>assert.equal(m.dependencies.enabledAdvancedServices[0].serviceId,'sheets'));
test('DONE sends one exact email and cleans token/trigger',()=>{const f=fixture();assert.equal(f.run(),'SUBMITTED');assert.equal(f.calls.length,1);assert.equal(f.calls[0].url,'https://graph.microsoft.com/v1.0/me/sendMail');const b=JSON.parse(f.calls[0].arg.payload);assert.equal(b.message.subject,'[ACC-EVENT-TEST-01]');assert.equal(b.message.toRecipients[0].emailAddress.address,f.cfg.recipient);assert.equal(b.message.toRecipients.length,1);assert.equal(f.u.has('EP_TOKEN'),false);assert.equal(f.triggers(),0);assert.equal(f.run(),'SUBMITTED');assert.equal(f.calls.length,1);assert.ok(!f.logs.join(' ').includes('MOCK-NOT-A-REAL-TOKEN'));});
test('pending waits, sends nothing',()=>{const r=fixture().row;r[2]='PENDING';r[3]='';r[4]='';const f=fixture({rows:[r]});assert.equal(f.run(),'WAITING');assert.equal(f.calls.length,0);});
test('disabled holds',()=>{const f=fixture();f.p.set('EP_ENABLED','OFF');assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
test('expired holds',()=>{const f=fixture();const s=f.state();s.expires=0;f.p.set('EP_STATE',JSON.stringify(s));assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
test('duplicate task blocked',()=>{const r=fixture().row;const f=fixture({rows:[r,r]});assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
test('formula blocked',()=>{const f=fixture({formula:true});assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
test('wrong runtime blocked',()=>{const r=fixture().row;const o=JSON.parse(r[3]);o.runtimeVersion='1.1.4';r[3]=JSON.stringify(o);const f=fixture({rows:[r]});assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
test('changed recipient blocked',()=>{const f=fixture();f.p.set('EP_RECIPIENT','other@gmail.com');assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
test('non-202 holds and never retries',()=>{const f=fixture({http:429});assert.equal(f.run(),'HOLD');assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,1);assert.equal(f.u.has('EP_TOKEN'),false);});
test('ambiguous network failure holds, never retries',()=>{const f=fixture({networkError:true});assert.equal(f.run(),'HOLD');assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,1);});
test('persisted SENDING recovery blocks duplicate',()=>{const f=fixture();const s=f.state();s.phase='SENDING';f.p.set('EP_STATE',JSON.stringify(s));assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
test('missing token blocks send',()=>{const f=fixture();f.u.delete('EP_TOKEN');assert.equal(f.run(),'HOLD');assert.equal(f.calls.length,0);});
console.log(JSON.stringify({passed:count,classification:'offline mocked pilot; no Microsoft or Google OAuth/live delivery'}));
