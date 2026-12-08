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
export function validateRelease() {
  const r=JSON.parse(fs.readFileSync(path.join(root,'release.json'),'utf8'));
  assert.match(r.version,/^\d+\.\d+\.\d+$/);
  assert.ok(Number.isSafeInteger(r.revision)&&r.revision>0);
  const target=load(r.source,r.sourceBlob), previous=load(r.previousSource,r.previousBlob);
  assert.ok(target.includes("const BRIDGE_VERSION = '"+r.version+"'"),'version mismatch');
  const logs=[];
  vm.runInNewContext(target+'\nselfTest();',{console:{log:x=>logs.push(String(x))}},{timeout:3000});
  assert.ok(logs.some(x=>/assertions passed/.test(x)),'selfTest did not report pass');
  console.log('Release '+r.version+' validated: '+logs.join('; '));
  return {r,target,previous};
}
if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  validateRelease();
  for(const name of fs.readdirSync(path.join(root,'apps-script')).filter(n=>n.endsWith('.gs'))) {
    const s=fs.readFileSync(path.join(root,'apps-script',name),'utf8');
    new vm.Script(s,{filename:name});
    if(/function selfTest\s*\(/.test(s)) vm.runInNewContext(s+'\nselfTest();',{console:{log:()=>{}}},{timeout:3000});
    console.log('Syntax / available self-test: '+name);
  }
}
