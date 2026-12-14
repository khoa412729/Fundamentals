import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const hash=s=>createHash('sha256').update(s,'utf8').digest('hex');
const pin='f354f2f4feace60d884f019b6b6cda2462c13c54ddc32f9b6d0e275dc4ef147e';
const scopes=['script.scriptapp','script.external_request','spreadsheets.currentonly','script.storage'].map(s=>'https://www.googleapis.com/auth/'+s);
function verify(m,expectedHash,headless=false){
  assert(m&&typeof m==='object'&&!Array.isArray(m));
  const keys=['dependencies','exceptionLogging','oauthScopes','runtimeVersion','timeZone'];
  if(headless && Object.hasOwn(m,'executionApi')){assert.deepEqual(m.executionApi,{access:'MYSELF'});keys.push('executionApi');}
  assert.deepEqual(Object.keys(m).sort(),keys.sort());
  assert.equal(m.timeZone,'Asia/Ho_Chi_Minh');assert.equal(m.exceptionLogging,'STACKDRIVER');assert.equal(m.runtimeVersion,'V8');
  assert(Array.isArray(m.oauthScopes)&&m.oauthScopes.length===scopes.length);
  const expectedScopes=headless?scopes.map(s=>s.endsWith('/spreadsheets.currentonly')?s.replace(/\.currentonly$/,''):s):scopes;
  assert.deepEqual([...m.oauthScopes].sort(),[...expectedScopes].sort());
  assert(m.dependencies&&Object.keys(m.dependencies).length===1&&Array.isArray(m.dependencies.libraries)&&m.dependencies.libraries.length===1);
  const x=m.dependencies.libraries[0];
  assert.deepEqual(Object.keys(x).sort(),['developmentMode','libraryId','userSymbol','version']);
  assert.equal(x.userSymbol,'ZennyBridge');assert.equal(x.version,'2');assert.equal(x.developmentMode,false);
  assert(typeof x.libraryId==='string'&&hash(x.libraryId)===expectedHash,'library pin mismatch');
  return true;
}
// Owner applies manifest via Google UI. CD only verifies and preserves it.
export function verifyZennyManifest(m,r={}){return verify(m,pin,['1.1.11','1.1.12'].includes(r.version));}
// Preserve the same owner-enrolled manifest for all reviewed ACC profiles.
export function requiresZennyManifest(r){
  return ['1.1.3','1.1.4','1.1.5','1.1.6','1.1.7','1.1.8','1.1.9','1.1.10','1.1.11','1.1.12'].includes(r.version) ||
    ['1.1.3','1.1.4','1.1.5','1.1.6','1.1.7','1.1.8','1.1.9','1.1.10','1.1.11','1.1.12'].includes(r.previousVersion);
}
export function testZennyManifest(){
  for(const version of ['1.1.3','1.1.4','1.1.5','1.1.6','1.1.7','1.1.8','1.1.9','1.1.10','1.1.11','1.1.12']) {
    assert.equal(requiresZennyManifest({version}),true);
    assert.equal(requiresZennyManifest({version:'1.1.2',previousVersion:version}),true);
  }
  assert.equal(requiresZennyManifest({version:'1.1.2',previousVersion:'1.1.1'}),false);
  console.log('Zenny manifest profile gate: 21 fixture checks passed');
  const lib={userSymbol:'ZennyBridge',version:'2',libraryId:'synthetic-library-fixture',developmentMode:false};
  const m={timeZone:'Asia/Ho_Chi_Minh',dependencies:{libraries:[lib]},exceptionLogging:'STACKDRIVER',runtimeVersion:'V8',oauthScopes:[...scopes]};
  const check=x=>verify(x,hash(lib.libraryId));
  assert.equal(check(m),true);
  assert.throws(()=>verifyZennyManifest(m));
  assert.throws(()=>check({...m,oauthScopes:scopes.slice(0,3)}));
  assert.throws(()=>check({...m,oauthScopes:[...scopes,'https://www.googleapis.com/auth/drive']}));
  assert.throws(()=>check({...m,dependencies:{libraries:[{...lib,version:'3'}]}}));
  assert.throws(()=>check({...m,dependencies:{libraries:[{...lib,libraryId:'different'}]}}));
  assert.throws(()=>check({...m,dependencies:{libraries:[{...lib,developmentMode:true}]}}));
  assert.throws(()=>check({...m,dependencies:{libraries:[lib,lib]}}));
  assert.throws(()=>check({...m,executionApi:{access:'ANYONE'}}));
  assert.throws(()=>check({...m,webapp:{access:'ANYONE_ANONYMOUS'}}));
  assert.throws(()=>check({...m,timeZone:'UTC'}));
  const h={...m,oauthScopes:scopes.map(s=>s.endsWith('/spreadsheets.currentonly')?s.replace(/\.currentonly$/,''):s)};
  assert.equal(verify(h,hash(lib.libraryId),true),true);
  assert.equal(verify({...h,executionApi:{access:'MYSELF'}},hash(lib.libraryId),true),true);
  assert.throws(()=>verify({...h,executionApi:{access:'ANYONE'}},hash(lib.libraryId),true));
  assert.throws(()=>verify(m,hash(lib.libraryId),true));
  assert.throws(()=>check(h));
  console.log('Zenny manifest guard: 16 fixture checks passed; no live manifest mutation');
}
