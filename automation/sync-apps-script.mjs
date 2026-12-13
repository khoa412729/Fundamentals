import {verifyZennyManifest,requiresZennyManifest} from './verify-zenny-manifest.mjs';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {validateRelease,scriptId,canonical,assertGuardFresh} from './validate-release.mjs';

const mode=process.argv[2];
assert.ok(['verify','promote','inspect'].includes(mode),'invalid mode');
const {r,target,previous}=validateRelease();
const work=fs.mkdtempSync(path.join(os.tmpdir(),'acc-clasp-'));
const auth=path.join(work,'auth.json');
const secret=process.env.APPS_SCRIPT_CLASPRC;
assert.ok(secret,'Missing APPS_SCRIPT_CLASPRC secret');
JSON.parse(secret);
fs.writeFileSync(auth,secret,{mode:0o600});
const env={...process.env};
delete env.APPS_SCRIPT_CLASPRC;
function clasp(cwd,...args) {
  const p=spawnSync('clasp',['--auth',auth,...args],{cwd,env,encoding:'utf8',timeout:120000});
  // Do not print raw command output: it could include credential-related data.
  if(p.error||p.status!==0) throw new Error('clasp '+args[0]+' failed; inspect auth/API/project access locally');
}
function snapshot(label) {
  const dir=path.join(work,label);
  fs.mkdirSync(dir);
  clasp(dir,'clone-script',scriptId);
  const config=JSON.parse(fs.readFileSync(path.join(dir,'.clasp.json'),'utf8'));
  assert.equal(config.scriptId,scriptId);
  const contentDir=path.resolve(dir,config.rootDir||'.');
  assert.equal(contentDir,dir,'unexpected clone root');
  const files=fs.readdirSync(dir).filter(n=>!n.startsWith('.'));
  const scripts=files.filter(n=>/\.(js|gs)$/.test(n));
  assert.equal(scripts.length,1,'unexpected script files; refusing full project overwrite');
  assert.deepEqual(files.sort(),['appsscript.json',scripts[0]].sort(),'unexpected extra files');
  const sourcePath=path.join(dir,scripts[0]);
  const manifest=JSON.parse(fs.readFileSync(path.join(dir,'appsscript.json'),'utf8'));
  return {dir,sourcePath,name:scripts[0],source:fs.readFileSync(sourcePath,'utf8'),manifest};
}
try {
  const remote=snapshot('remote');
  // Explicit owner-requested one-field migration. Never changes the source, library or deployment.
  const migrate=r.version==='1.1.9' && r.revision===23 && r.manifestProfile==='headless-spreadsheet';
  if(migrate){
    assert.equal(canonical(remote.source),canonical(target),'Remote source drift: manifest unchanged');
    const legacy='https://www.googleapis.com/auth/spreadsheets.currentonly';
    const expanded='https://www.googleapis.com/auth/spreadsheets';
    if(remote.manifest.oauthScopes?.includes(legacy)){
      verifyZennyManifest(remote.manifest,r);
      assert.equal(mode,'promote','Manifest migration requires promote mode');
      const recheck=snapshot('manifest-recheck');
      assert.equal(canonical(recheck.source),canonical(remote.source));
      assert.deepEqual(recheck.manifest,remote.manifest);
      assert.equal(recheck.name,remote.name);
      const expected={...remote.manifest,oauthScopes:remote.manifest.oauthScopes.map(x=>x===legacy?expanded:x)};
      verifyZennyManifest(expected,{version:'1.1.11'});
      fs.writeFileSync(path.join(remote.dir,'appsscript.json'),JSON.stringify(expected,null,2)+'\n');
      clasp(remote.dir,'push','--force');
      const post=snapshot('manifest-post');
      assert.equal(canonical(post.source),canonical(remote.source),'Source changed unexpectedly');
      assert.deepEqual(post.manifest,expected,'Manifest readback mismatch');
      assert.equal(post.name,remote.name);
      console.log('MANIFEST_SCOPE_MIGRATED: spreadsheets.currentonly -> spreadsheets; source and library preserved.');
    } else {
      verifyZennyManifest(remote.manifest,{version:'1.1.11'});
      console.log('MANIFEST_SCOPE_ALREADY_MIGRATED; no write needed.');
    }
  } else if(requiresZennyManifest(r)){verifyZennyManifest(remote.manifest,r);console.log('Owner-enrolled library manifest pin verified; scopes unchanged by CD.');}
  const scopeMode=Array.isArray(remote.manifest.oauthScopes)?'explicit':Object.hasOwn(remote.manifest,'oauthScopes')?'invalid':'inferred';
  const externalScope=scopeMode==='explicit'&&remote.manifest.oauthScopes.includes('https://www.googleapis.com/auth/script.external_request');
  const scopeReady=scopeMode==='inferred'||externalScope;
  if(mode==='inspect'){
    assert.equal(canonical(remote.source),canonical(target),'Remote drift: inspection found unexpected source');
    console.log(JSON.stringify({inspection:'READ_ONLY',version:r.version,sourceMatches:true,scopeMode,externalScope,scopeReady}));
  } else if(canonical(remote.source)===canonical(target)) {
    console.log('Verified target '+r.version+'; no write needed.');
  } else {
    assert.equal(canonical(remote.source),canonical(previous),'Remote drift: no deployment performed');
    assert.equal(mode,'promote','Verification found previous version, not target; no write');
    if(['0.7.0','0.8.0','0.8.1','0.9.0','1.0.0','1.1.0','1.1.1','1.1.2'].includes(r.version))assert.ok(scopeReady,'Explicit manifest lacks external request scope; owner authorization required; no write');
    assertGuardFresh(r);
    const recheck=snapshot('recheck');
    assert.equal(canonical(recheck.source),canonical(remote.source),'Remote changed during preflight');
    assert.deepEqual(recheck.manifest,remote.manifest,'Manifest changed during preflight');
    assert.equal(recheck.name,remote.name);
    assertGuardFresh(r);
    fs.writeFileSync(remote.sourcePath,target);
    clasp(remote.dir,'push','--force');
    const post=snapshot('post');
    assert.equal(canonical(post.source),canonical(target),'Post-push source mismatch');
    assert.deepEqual(post.manifest,remote.manifest,'Post-push manifest mismatch');
    assert.equal(post.name,remote.name);
    console.log('HEAD source synchronized and read back: '+r.version);
  }
  console.log('Source verification only; run queue smoke tests separately.');
} finally {
  fs.rmSync(work,{recursive:true,force:true});
}
