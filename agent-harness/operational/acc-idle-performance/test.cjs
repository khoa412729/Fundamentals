// OFFLINE candidate only; no deployment. Run in a scratch directory containing exact pinned Code-v1.1.3.gs, Code-v1.1.4.gs, Code-v1.1.5.gs copied from automation/apps-script at the base commit. Node 22+; generates candidate files without changing source pins. Mocked service fixtures are not live GAS performance evidence.
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const pins={'1.1.3':'3eef0dee45dd4b98ec7a44157e8594730fb593f7','1.1.4':'7354e03fcdeb972693bef3f81389d3539b168ed6','1.1.5':'4a338c0597b73b28bc6b3d4a8ed9a84bdcb6094e'};
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
function once(s,a,b){assert.equal(s.split(a).length,2,'anchor mismatch: '+a.slice(0,80));return s.replace(a,b);}
function patch(s){
 s=once(s,"function digest_(s){\n  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,s,Utilities.Charset.UTF_8)\n    .map(b=>('0'+(b&255).toString(16)).slice(-2)).join('');\n}","let tickDigestCache_=null;\nfunction digest_(s){\n  const c=tickDigestCache_;\n  if(c&&typeof s==='string'&&c.map.has(s)){c.hits++;return c.map.get(s);}\n  const d=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,s,Utilities.Charset.UTF_8)\n    .map(b=>('0'+(b&255).toString(16)).slice(-2)).join('');\n  if(c){c.misses++;if(typeof s==='string'&&c.map.size<512&&c.chars+s.length<=1048576){c.map.set(s,d);c.chars+=s.length;}}\n  return d;\n}");
 s=once(s,"  const deadline=Date.now()+WORKER_BUDGET_MS;\n  let ops=null,processed=0,","  const tickStarted=Date.now(),deadline=tickStarted+WORKER_BUDGET_MS;\n  tickDigestCache_={map:new Map(),chars:0,hits:0,misses:0};\n  let ops=null,processed=0,");
 s=once(s,"const range=count?sheet.getRange(2,1,count,7):null,rows=range?range.getValues():[],formulas=range?range.getFormulas():[],seen=new Map();\n    rows.forEach(row=>","const range=count?sheet.getRange(2,1,count,7):null,rows=range?range.getValues():[],hasPending=rows.some(r=>r[2]==='PENDING'),formulas=hasPending?range.getFormulas():[],seen=new Map();\n    if(hasPending)rows.forEach(row=>");
 s=once(s,"    }finally{lock.releaseLock();}\n  }\n}\n\nfunction install()","    }finally{\n      const c=tickDigestCache_;tickDigestCache_=null;\n      try{console.log(JSON.stringify({event:'ACC_TICK_PROFILE',elapsedMs:Date.now()-tickStarted,processed,deferred,status:workerStatus,digestHits:c?c.hits:0,digestMisses:c?c.misses:0}));}finally{lock.releaseLock();}\n    }\n  }\n}\n\nfunction install()");
 s=once(s,"// Recover uncertain reservations without issuing another GET for that attempt.\n  for(let i=0;i<rows.length;i++)if(rows[i][4]==='RESERVED'){","// Recover uncertain reservations without issuing another GET for that attempt.\n  let recovered=false;\n  for(let i=0;i<rows.length;i++)if(rows[i][4]==='RESERVED'){\n   recovered=true;");
 s=once(s,"  state=monValidate_(rows,now,seed);\n  let work=0;","  if(recovered)state=monValidate_(rows,now,seed);\n  let work=0;");
 return s;
}
function context(s){let calls=0;const ctx=vm.createContext({console:{log:()=>{}},Utilities:{DigestAlgorithm:{SHA_256:'sha256'},Charset:{UTF_8:'utf8'},computeDigest:(a,x)=>{calls++;return [...crypto.createHash('sha256').update(x,'utf8').digest()];}}});vm.runInContext(s,ctx);return{ctx,calls:()=>calls,run:x=>vm.runInContext(x,ctx)};}
function testWorker(s,status){
 const c=context(s);
 c.run("var trace=[],formulaReads=0,releases=0;var row=['test','PING','"+status+"','','','',''];var row2=['other','PING','DONE','PONG','2026-12-12T00:00:00.000Z','',''];var book={getSheetByName:()=>({})};var full={getValues:()=>[row.slice(),row2.slice()],getFormulas:()=>{formulaReads++;return [Array(7).fill(''),Array(7).fill('')];}};var target={getValues:()=>[row.slice()],getFormulas:()=>[Array(7).fill('')],setNumberFormat:()=>target,setValues:()=>{trace.push('write');return target;}};var sh={getLastRow:()=>3,getParent:()=>book,getRange:(r,c,n,w)=>n===2?full:target};LockService={getScriptLock:()=>({tryLock:()=>true,releaseLock:()=>{releases++;}})};SpreadsheetApp={flush:()=>{}};queueSheet_=()=>sh;opsMode_=()=> 'RUN';zblBeginLocked_=()=>null;opsTelemetry_=()=>trace.push('telemetry');relArchiveTick_=()=>trace.push('archive');monTick_=()=>trace.push('monitor');autoTick_=()=>trace.push('auto');relHealth_=()=>trace.push('health');executeCommand_=()=>['DONE','PONG',new Date().toISOString()];processCommands();");
 return JSON.parse(c.run("JSON.stringify({trace,formulaReads,releases})"));
}
for(const [v,pin] of Object.entries(pins)){
 const src=fs.readFileSync('Code-v'+v+'.gs','utf8');
 const blob=crypto.createHash('sha1').update('blob '+Buffer.byteLength(src)+'\0').update(src).digest('hex');assert.equal(blob,pin);
 const candidate=patch(src);fs.writeFileSync('candidate-v'+v+'.gs',candidate);
 const b=context(src),c=context(candidate);
 const values=['','abc','abc!','Tiếng Việt','a'.repeat(35000)];
 for(const x of values){assert.equal(c.run('digest_('+JSON.stringify(x)+')'),hash(x));}
 c.run("tickDigestCache_={map:new Map(),chars:0,hits:0,misses:0}");
 const before=c.calls();for(let i=0;i<20;i++)for(const x of values){assert.equal(c.run('digest_('+JSON.stringify(x)+')'),hash(x));}
 assert.equal(c.calls()-before,values.length);assert.equal(c.run('tickDigestCache_.hits'),95);
 c.run("for(let i=0;i<600;i++)digest_('unique-'+i)");assert.equal(c.run('tickDigestCache_.map.size'),512);
 c.run("tickDigestCache_=null");const n=c.calls();c.run("digest_('abc');digest_('abc')");assert.equal(c.calls()-n,2);
 const idleA=testWorker(src,'DONE'),idleB=testWorker(candidate,'DONE'),activeA=testWorker(src,'PENDING'),activeB=testWorker(candidate,'PENDING');
 assert.deepEqual(idleA.trace,idleB.trace);assert.equal(idleA.formulaReads,1);assert.equal(idleB.formulaReads,0);assert.deepEqual(activeA,activeB);assert.equal(idleB.releases,1);
 // Existing selfTest uses Utilities only; retain exact test behavior.
 let self;try{self=c.run('selfTest()');}catch(e){throw Error(v+' selfTest: '+e.message);}
 console.log(JSON.stringify({version:v,sourceBlob:blob,candidateSHA256:hash(candidate),idleFormulaReads:[idleA.formulaReads,idleB.formulaReads],activeEquivalent:true,digestFixtureCalls:[100,5],existingSelfTest:self??'completed',status:'PASS'}));
}
