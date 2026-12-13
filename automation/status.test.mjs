import {test} from 'node:test';
import assert from 'node:assert/strict';
import {verifyWorker,readStatus,compareReleaseIdentity} from './status.mjs';
import {gitBlobSha} from './development/pilot/report.mjs';
const bytes=Buffer.from("const BRIDGE_VERSION = '1.1.3';\n");
const r={version:'1.1.3',revision:17,source:'Code-v1.1.3.gs',sourceBlob:gitBlobSha(bytes)};
test('verified source',()=>assert.equal(verifyWorker(r,()=>bytes).revision,17));
for(const [name,patch] of [['version',{version:'../x'}],['revision',{revision:0}],['traversal',{source:'../Code-v1.1.3.gs'}],['blob',{sourceBlob:'x'}]])test('reject '+name,()=>assert.throws(()=>verifyWorker({...r,...patch},()=>{throw Error('unexpected read')}),/invalid worker/));
test('reject tampering',()=>assert.throws(()=>verifyWorker(r,()=>Buffer.from('bad')),/blob mismatch/));
test('reject marker mismatch even with matching hash',()=>{const b=Buffer.from('wrong marker');assert.throws(()=>verifyWorker({...r,sourceBlob:gitBlobSha(b)},()=>b),/marker mismatch/);});
test('actual checked-in report separates history and source identity',()=>{const s=readStatus();assert.equal(s.system,'ACC');assert.equal(s.hostAcceptance.version,'2.0.0');assert.equal(s.historicalAcceptedWorker.revision,15);assert.equal(s.liveStatus,'NOT_CHECKED');assert.equal(s.runtimePromotionAuthorized,false);assert.equal(s.executionAuthorized,false);assert.match(s.worker.sourceBlob,/^[a-f0-9]{40}$/);});

test('unified CI host inventory preserves finite grant and evidence limits',()=>{
 const c=readStatus().ciExecution;
 assert.equal(c.capability,'CI_EXECUTION');assert.equal(c.sourceVerified,true);
 assert.equal(c.sourceFiles,8);assert.equal(c.hostEntry,'auto_once_current.py');assert.equal(c.releaseCompatible,true);assert.equal(c.policy.newScheduler,false);
 assert.equal(c.executionAuthorized,false);assert.equal(c.liveStatus,'NOT_CHECKED');
 assert.equal(c.acceptance.newDispatchLive,'NOT_TESTED');assert.equal(c.historicalAcceptance.newDispatchLive,'WAIVED_NOT_TESTED');
 assert.equal(c.acceptance.fallbackLive,'NOT_TESTED');
});

test('CI host release evidence is not active worker compatibility',()=>{const s=readStatus(),c=s.ciExecution;assert.deepEqual(c.releaseCompatibility,compareReleaseIdentity(s.worker,c.release));assert.equal(c.executionAuthorized,false);assert.equal(compareReleaseIdentity(s.worker,s.worker).matches,true);assert.equal(compareReleaseIdentity(s.worker,{...s.worker,sourceBlob:'0'.repeat(40)}).matches,false);});
