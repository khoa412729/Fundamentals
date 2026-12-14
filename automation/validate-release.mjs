import {testZennyManifest} from './verify-zenny-manifest.mjs';
import fs from 'node:fs';
import crypto from 'node:crypto';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const root = path.dirname(fileURLToPath(import.meta.url));
export const scriptId = '1AIV9mrDS4aVcRz1PmyAqjVz6S-WI6pqSmwii9X_8v9zmMwDjAoIE5Hfs';
const sheetId = '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
export const canonical = s => s.replace(/\r\n/g,'\n').trimEnd();
export function gitBlob(s) {
  const b=Buffer.from(s,'utf8');
  return crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
}
function load(name, hash) {
  assert.match(name,/^Code(?:-v\d+\.\d+(?:\.\d+)?)?\.gs$/);
  assert.match(hash,/^[a-f0-9]{40}$/);
  const s=fs.readFileSync(path.join(root,'apps-script',name),'utf8');
  assert.equal(gitBlob(s),hash,'source blob mismatch');
  assert.ok(s.includes("const EXPECTED_ID = '"+sheetId+"'"),'unexpected sheet target');
  return s;
}
const testUtilities={DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(alg,s,charset)=>{
  assert.equal(alg,'SHA_256');assert.equal(charset,'UTF_8');
  return Array.from(crypto.createHash('sha256').update(s,'utf8').digest(),b=>b>127?b-256:b);
}};
function versionCmp(a,b){const aa=a.split('.').map(Number),bb=b.split('.').map(Number);for(let i=0;i<3;i++){if(aa[i]!==bb[i])return aa[i]-bb[i];}return 0;}
export function validateGuard(r,previous) {
  if(r.revision<6)return;
  assert.match(r.previousVersion,/^\d+\.\d+\.\d+$/);
  assert.ok(previous.includes("const BRIDGE_VERSION = '"+r.previousVersion+"'"),'previous version mismatch');
  assert.ok(['promote','rollback'].includes(r.intent),'missing release intent');
  assert.ok(r.intent==='rollback'?versionCmp(r.version,r.previousVersion)<0:versionCmp(r.version,r.previousVersion)>0,'release direction mismatch');
  const g=r.preflight;
  assert.ok(g&&g.workbookId===sheetId&&g.pending===0&&g.other===0&&g.maintenanceMode==='PAUSE','missing drained-queue attestation');
  assert.ok(Number.isSafeInteger(g.queueRows)&&g.queueRows>=0,'invalid queue size attestation');
  assert.ok(typeof g.observedAtUtc==='string'&&Number.isFinite(Date.parse(g.observedAtUtc))&&new Date(g.observedAtUtc).toISOString()===g.observedAtUtc,'invalid preflight timestamp');
}
export function assertGuardFresh(r,now=Date.now()){
  if(r.revision<6)return;
  const age=now-Date.parse(r.preflight.observedAtUtc);
  assert.ok(age>=-60000&&age<=900000,'Queue preflight expired; refresh before deploying');
}
function testGuard(){
  const prev="const BRIDGE_VERSION = '0.5.0';",t='2026-12-08T00:00:00.000Z';
  const r={revision:6,version:'0.6.0',previousVersion:'0.5.0',intent:'promote',preflight:{workbookId:sheetId,pending:0,other:0,maintenanceMode:'PAUSE',queueRows:46,observedAtUtc:t}};
  validateGuard({...r,preflight:{...r.preflight,queueRows:1501}},prev);validateGuard(r,prev);assertGuardFresh(r,Date.parse(t)+899999);
  assert.throws(()=>validateGuard({...r,preflight:{...r.preflight,pending:1}},prev));
  assert.throws(()=>validateGuard({...r,intent:'rollback'},prev));
  assert.throws(()=>validateGuard({...r,previousVersion:'0.4.0'},prev));
  assert.throws(()=>assertGuardFresh(r,Date.parse(t)+900001));
  validateGuard({...r,version:'0.4.0',intent:'rollback'},prev);
  console.log('Deployment guard: 7 checks passed (attestation, direction, baseline, expiry, rollback)');
}
export function validateRelease() {
  const r=JSON.parse(fs.readFileSync(path.join(root,'release.json'),'utf8'));
  assert.match(r.version,/^\d+\.\d+\.\d+$/);
  assert.ok(Number.isSafeInteger(r.revision)&&r.revision>0);
  const target=load(r.source,r.sourceBlob), previous=load(r.previousSource,r.previousBlob);
  assert.ok(target.includes("const BRIDGE_VERSION = '"+r.version+"'"),'version mismatch');
  validateGuard(r,previous);
  const logs=[];
  vm.runInNewContext(target+'\nselfTest();',{console:{log:x=>logs.push(String(x))},Utilities:testUtilities},{timeout:3000});
  assert.ok(logs.some(x=>/assertions passed/.test(x)),'selfTest did not report pass');
  console.log('Release '+r.version+' validated: '+logs.join('; '));
  return {r,target,previous};
}
if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  validateRelease();testGuard();testZennyManifest();
  await import('./scheduler/continuous.test.mjs');
  await import('./scheduler/performance.test.mjs');
  const {spawnSync}=await import('node:child_process');
  const current=spawnSync(process.execPath,[path.join(root,'zenny-ci','acc-observe-current.mjs'),'--self-test'],{stdio:'inherit'});assert.equal(current.status,0,'current observer fixtures');
  // Execute the existing signed Android cross-language test in a disposable directory.
  const {tmpdir}=await import('node:os');
  const dir=fs.mkdtempSync(path.join(tmpdir(),'acc-android-'));
  try {
    const src=path.join(root,'android-node','v02','rev24');
    for(const name of ['Code-android-candidate.gs','admission.py','test_worker.cjs','test_cross.py'])fs.copyFileSync(path.join(src,name),path.join(dir,name));
    assert.equal(gitBlob(fs.readFileSync(path.join(dir,'Code-android-candidate.gs'),'utf8')),gitBlob(fs.readFileSync(path.join(root,'apps-script','Code-v1.1.10.gs'),'utf8')),'review candidate drift');
    for(const [exe,args] of [[process.execPath,['test_worker.cjs']],['python3',['-B','admission.py']],['python3',['-B','test_cross.py']],[process.execPath,['test_worker.cjs','--cross']]]) {
      const run=spawnSync(exe,args,{cwd:dir,stdio:'inherit'});assert.equal(run.status,0,'Android signed cross-language regression');
    }
  } finally {fs.rmSync(dir,{recursive:true,force:true});}
  // Headless revision runs the same signed bridge fixtures with no active spreadsheet context.
  const headlessDir=fs.mkdtempSync(path.join(tmpdir(),'acc-headless-'));
  try {
    const src=path.join(root,'android-node','v02','rev25');
    for(const name of ['admission.py','test_worker.cjs','test_cross.py'])fs.copyFileSync(path.join(src,name),path.join(headlessDir,name));
    const source=fs.readFileSync(path.join(root,'apps-script','Code-v1.1.11.gs'),'utf8');
    assert.equal(gitBlob(source),'2845dc058512b9087b35cefe599387630f4ac02c');
    fs.writeFileSync(path.join(headlessDir,'Code-android-candidate.gs'),source);
    for(const [exe,args] of [[process.execPath,['test_worker.cjs']],['python3',['-B','admission.py']],['python3',['-B','test_cross.py']],[process.execPath,['test_worker.cjs','--cross']]]) {
      const run=spawnSync(exe,args,{cwd:headlessDir,stdio:'inherit'});assert.equal(run.status,0,'headless signed bridge regression');
    }
  } finally {fs.rmSync(headlessDir,{recursive:true,force:true});}

  // Rev26 regression is independent of the active release pointer; keep all historical fixtures.
  const rev26Source=path.join(root,'apps-script','Code-v1.1.12.gs');
  assert.equal(gitBlob(fs.readFileSync(rev26Source,'utf8')),'c4a1046d5f0401f5b8336833922142e939973467');
  for(const [test,args] of [
    ['scheduler/continuous.test.mjs',[rev26Source]],
    ['scheduler/performance.test.mjs',[path.join(root,'apps-script','Code-v1.1.8.gs'),rev26Source]],
    ['data-scope-regression.cjs',[rev26Source]],
    ['capacity-regression.cjs',[rev26Source]],
    ['constraints-recovery.test.cjs',[rev26Source]]
  ]){const run=spawnSync(process.execPath,[path.join(root,test),...args],{stdio:'inherit'});assert.equal(run.status,0,'rev26 '+test);}
  const rev26Dir=fs.mkdtempSync(path.join(tmpdir(),'acc-rev26-'));
  try {
    const src=path.join(root,'android-node','v02','rev26');
    for(const name of ['admission.py','test_worker.cjs','test_cross.py'])fs.copyFileSync(path.join(src,name),path.join(rev26Dir,name));
    fs.copyFileSync(rev26Source,path.join(rev26Dir,'Code-android-candidate.gs'));
    for(const [exe,args] of [[process.execPath,['test_worker.cjs']],['python3',['-B','admission.py']],['python3',['-B','test_cross.py']],[process.execPath,['test_worker.cjs','--cross']]]) {
      const run=spawnSync(exe,args,{cwd:rev26Dir,stdio:'inherit'});assert.equal(run.status,0,'rev26 signed bridge regression');
    }
  } finally {fs.rmSync(rev26Dir,{recursive:true,force:true});}
  for(const name of fs.readdirSync(path.join(root,'apps-script')).filter(n=>n.endsWith('.gs'))) {
    const s=fs.readFileSync(path.join(root,'apps-script',name),'utf8');
    new vm.Script(s,{filename:name});
    if(/function selfTest\s*\(/.test(s)) vm.runInNewContext(s+'\nselfTest();',{console:{log:()=>{}},Utilities:testUtilities},{timeout:3000});
    console.log('Syntax / available self-test: '+name);
  }
}
