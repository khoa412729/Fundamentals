'use strict';
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const code=fs.readFileSync('../apps-script/Code-v1.1.2.gs','utf8');
const ctx=vm.createContext({console,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(a,s,c)=>{assert.equal(a,'SHA_256');assert.equal(c,'UTF_8');return Array.from(crypto.createHash('sha256').update(s,'utf8').digest(),b=>b>127?b-256:b)}}});
vm.runInContext(code,ctx);
vm.runInContext('selfTest()',ctx,{timeout:3000});
const rows=JSON.parse(fs.readFileSync('../execution/scheduled-live.json','utf8')).dailyRows;
for(const row of rows){ctx.row=row;assert.equal(vm.runInContext('autoTerminal_(row)',ctx),'COMPLETED');console.log('PASS historical '+row[0]+' '+JSON.parse(row[3]).runtimeVersion);}
const b=Buffer.from(code,'utf8');
console.log(JSON.stringify({status:'PASS_COMPATIBILITY',historical:rows.length,sourceBlob:crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')}));
