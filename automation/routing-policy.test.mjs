import {test} from 'node:test';
import assert from 'node:assert/strict';
import {planRoute,selectCI} from './routing-policy.mjs';
import {verifyBundle,selectRelease} from './release-bundle.mjs';
const runner={name:'zenny-ci-pilot',status:'online',busy:false,labels:[{name:'zenny-ci-pilot'}]};
const probe={runners:[runner]},ci={id:'ci1',kind:'CI'};
const android={id:'ANDROID-REQ-'+'1'.repeat(32),kind:'ANDROID_HEALTH',target:'android',scope:'ANDROID_PRIVATE_STATE_HEALTH'};
const rev18={version:'1.1.4',revision:18,sourceBlob:'7354e03fcdeb972693bef3f81389d3539b168ed6'};
test('existing CI policy online',()=>assert.equal(selectCI(probe).target,'zenny'));
test('existing CI policy missing',()=>assert.equal(selectCI(null).target,'cloud'));
test('CI plan never authorizes execution',()=>assert.deepEqual(planRoute(ci,{runnerProbe:probe}),{state:'PLAN_ONLY',target:'zenny',reason:'runner_online_idle',executionAuthorized:false}));
test('explicit cloud',()=>assert.equal(planRoute({...ci,target:'cloud'},{runnerProbe:probe}).target,'cloud'));
test('explicit unavailable zenny does not switch target',()=>assert.equal(planRoute({...ci,target:'zenny'}).state,'HOLD'));
test('Android not interchangeable with CI',()=>assert.equal(planRoute({...ci,target:'android'}).state,'HOLD'));
test('uncertain effect blocks fallback',()=>assert.equal(planRoute(ci,{priorEffect:'UNKNOWN',runnerProbe:probe}).reason,'reconcile_existing_effect'));
test('Android rev17 blocked',()=>assert.equal(planRoute(android,{release:{revision:17}}).reason,'android_release_not_ready'));
test('Android exact rev18 remains gated',()=>assert.equal(planRoute(android,{release:rev18}).reason,'android_live_admission_and_host_transfer_required'));
test('Android target tamper blocked',()=>assert.equal(planRoute({...android,target:'zenny'},{release:rev18}).reason,'android_scope_or_identity'));
test('Android arbitrary shell blocked',()=>assert.equal(planRoute({...android,scope:'SHELL'},{release:rev18}).state,'HOLD'));
test('Zalo only scoped existing admission',()=>assert.equal(planRoute({id:'z',kind:'ZALO_SELF_SUMMARY',target:'zenny',scope:'SELF_CHAT_AGGREGATE'}).reason,'existing_scoped_zalo_admission_required'));
test('unknown kind blocked',()=>assert.equal(planRoute({id:'x',kind:'SHELL'}).state,'HOLD'));
test('release bundle verifies actual source pins',()=>{const r=verifyBundle();assert.ok([17,18,19,20,21,22,23,24,25,26].includes(r.activeRelease));assert.equal(r.candidateRelease,18);assert.equal(r.forwardRecoveryRelease,19);assert.equal(r.verifiedPins,17);assert.equal(r.executionCandidateRelease,20);assert.equal(r.executionRecoveryRelease,21);assert.equal(r.productionPromotionAuthorized,false);assert.equal(r.liveStatus,'NOT_CHECKED');});
const profiles={baseline:{version:'1.1.3',revision:17,sourceBlob:'3eef0dee45dd4b98ec7a44157e8594730fb593f7'},candidate:rev18,forwardRecovery:{version:'1.1.5',revision:19,sourceBlob:'4a338c0597b73b28bc6b3d4a8ed9a84bdcb6094e'}};
test('exact baseline, candidate and forward recovery profiles',()=>{assert.equal(selectRelease(profiles,profiles.baseline),'BASELINE');assert.equal(selectRelease(profiles,profiles.candidate),'CANDIDATE');assert.equal(selectRelease(profiles,profiles.forwardRecovery),'FORWARD_RECOVERY');});
test('unreviewed release and substituted source blocked',()=>{assert.throws(()=>selectRelease(profiles,{...rev18,revision:20}),/outside reviewed/);assert.throws(()=>selectRelease(profiles,{...rev18,sourceBlob:'0'.repeat(40)}),/outside reviewed/);});

test('exact execution candidate profile recognized without authorizing admission',()=>assert.equal(selectRelease({...profiles,executionCandidate:{version:'1.1.6',revision:20,sourceBlob:'935105b2281f70a78f95c92e52a5a77f54e4fac8'}},{version:'1.1.6',revision:20,sourceBlob:'935105b2281f70a78f95c92e52a5a77f54e4fac8'}),'EXECUTION_CANDIDATE'));

 test('exact scheduler profile accepted, substituted source rejected',()=>{const p={version:'1.1.8',revision:22,sourceBlob:'06abc2e15117911ef0001e04a53cf55f1ae117ec'};assert.equal(selectRelease({...profiles,schedulerCandidate:p},p),'SCHEDULER_CANDIDATE');assert.throws(()=>selectRelease({...profiles,schedulerCandidate:p},{...p,sourceBlob:'0'.repeat(40)}),/outside reviewed/);});

test('headless profile preserves signed Android admission',()=>assert.equal(planRoute(android,{release:{"version":"1.1.11","revision":25,"sourceBlob":"2845dc058512b9087b35cefe599387630f4ac02c"}}).reason,'android_live_admission_and_host_transfer_required'));

test('remediation profile preserves signed Android admission',()=>assert.equal(planRoute(android,{release:{"version":"1.1.12","revision":26,"sourceBlob":"c4a1046d5f0401f5b8336833922142e939973467"}}).reason,'android_live_admission_and_host_transfer_required'));
