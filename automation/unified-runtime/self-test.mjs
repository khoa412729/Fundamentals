import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {reviewUnified,createUnifiedRuntime} from './observe.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8')),s=read('./acc-snapshot.json'),ev=read('./github-snapshot.json'),baseline=read('../reliability/soak-baseline.json'),release=read('../reliability/release-v1.0-revision13.json');
// Test grant is a fixture, not user authorization. No function in this test performs writes.
const grant={authorized:true,origin:'user-turn',mode:'read-only-unified-review',repository:'khoa412729/Fundamentals',workbookId:s.workbookId,riftRepository:'khoa412729/Rift-suite'};
let n=0;const test=(name,f)=>{f();n++;console.log('PASS '+name)},run=(x=s,e=ev,g=grant,r=release)=>reviewUnified(x,e,r,g,baseline);
const change=(x,f)=>{const v=structuredClone(x);f(v);return v};
test('actual cross-system observation replay',()=>{const r=run();assert.equal(r.observations.length,2);assert.equal(r.rift.scopePinMatch,true);assert.equal(r.rift.scope,'Yi Lab QA only');assert.equal(r.rift.domainGate,'BLOCKED');assert.equal(r.rift.releaseAuthorized,false);assert.equal(r.productionPromotion,false);console.log(JSON.stringify(r))});
test('missing or widened grant denied',()=>{assert.throws(()=>run(s,ev,{}));assert.throws(()=>run(s,ev,{...grant,dispatch:true}))});
test('candidate not deployed',()=>assert.throws(()=>run(s,ev,grant,{...release,version:'1.1.0'})));
test('monitor tamper denied',()=>assert.throws(()=>run(change(s,e=>e.monitor.at(-1)[5]+=' '))));
test('archive tamper denied',()=>assert.throws(()=>run(change(s,e=>e.archive[1][2]+=' '))));
test('wrong workflow denied',()=>assert.throws(()=>run(s,change(ev,e=>e.github.rift.workflow.path='.github/workflows/suite-core.yml'))));
test('wrong exact run denied',()=>assert.throws(()=>run(s,change(ev,e=>e.github.rift.run.runId++))));
test('scope drift requires review not release',()=>{const r=run(s,change(ev,e=>e.riftScope.headPins['yi-lab'].sha='a'.repeat(40)));assert.equal(r.decision,'REVIEW_SCOPE_DRIFT');assert.equal(r.rift.releaseAuthorized,false)});
test('domain evidence tamper denied',()=>assert.throws(()=>run(s,change(ev,e=>e.riftScope.debtSource.text+=' '))));
test('runtime mutation not in scope',()=>assert.throws(()=>run(s,change(ev,e=>e.hostEffects.dispatches=1))));
test('ledger/dashboard mismatch denied',()=>assert.throws(()=>run(change(s,e=>e.health.find(r=>r[0]==='Reserved GETs UTC day')[1]='0'))));
console.log('Unified read-only candidate: '+n+'/'+n+' checks passed (actual connector readback replay and synthetic negative fixtures)');


const v2s=read('./v2-live-acc.json'),v2ev=read('./v2-live-github.json'),raw=p=>readFileSync(new URL(p,import.meta.url),'utf8'),v2release=v2s.release;
// The v1.1.1 accepted inputs are pinned by the captured Git blob hashes.
// For future releases retain the historical text rather than switching these fixtures to a later manifest.
const accepted={releaseText:raw('./v2-accepted-release.json'),acceptanceText:raw('./v2-accepted-acceptance.json'),endpointText:raw('../execution/soak-v1.1.1-endpoint.json'),priorGithubText:raw('./github-snapshot.json')};
const v2=createUnifiedRuntime(v2release),vg={...grant},vr=(a=v2s,b=v2ev,g=vg,c=accepted)=>v2.unifiedReview(a,b,g,c);
let v2count=0;const v2test=(name,fn)=>{fn();v2count++;console.log('PASS '+name)};
v2test('actual accepted baseline and exact cross-system readback',()=>{const r=vr();assert.equal(r.decision,'OPERATIONAL_REVIEW_VERIFIED_DOMAIN_RELEASE_BLOCKED');assert.equal(r.runtime,'1.1.1');assert.equal(r.observations.length,2);assert.equal(r.rift.scopePinMatch,true);assert.deepEqual(r.rift.blockers.map(x=>x.id),['B01','B02','B03','B04']);assert.equal(r.rift.releaseAuthorized,false);assert.equal(r.soak.status,'ACCEPTED_BASELINE_CONTINUITY');assert.equal(r.soak.newCycles,2);assert.equal(r.soak.newExceptionCycles,0);assert.equal(r.additionalWorkerGets,0);assert.equal(r.osRegistryTransition,false);assert.equal(r.domainExecution,false);console.log('UNIFIED_V2_LIVE_READBACK '+JSON.stringify(r))});
v2test('existing OS delegation and dispatch boundary',()=>{const r=v2.route('rà soát vận hành hợp nhất');assert.equal(r.delegates[0].id,'observe-acc');assert.equal(r.delegates[1].command,'GH_READ_RIFT');assert.equal(v2.route('chạy ci xuyên repository').kind,'DENIED');assert.equal(r.newTrigger,false);assert.equal(r.dispatch,false)});
v2test('unsupported release rejected',()=>assert.throws(()=>createUnifiedRuntime({...v2release,revision:16})));
v2test('scope expansion denied',()=>assert.throws(()=>vr(v2s,v2ev,{...vg,dispatch:true})));
v2test('missing fresh grant denied',()=>assert.throws(()=>vr(v2s,v2ev,{})));
v2test('acceptance tamper denied',()=>assert.throws(()=>vr(v2s,v2ev,vg,{...accepted,acceptanceText:accepted.acceptanceText+' '})));
v2test('endpoint tamper denied',()=>assert.throws(()=>vr(v2s,v2ev,vg,{...accepted,endpointText:accepted.endpointText+' '})));
v2test('monitor tamper denied',()=>assert.throws(()=>vr(change(v2s,x=>x.monitor.at(-1)[5]+=' '))));
v2test('archive tamper denied',()=>assert.throws(()=>vr(change(v2s,x=>x.archive[1][2]+=' '))));
v2test('receipt history cannot be rewritten',()=>assert.throws(()=>vr(change(v2s,x=>x.dailyRows[1][6]+=' '))));
v2test('duplicate daily identity rejected',()=>assert.throws(()=>vr(change(v2s,x=>x.dailyRows.push(x.dailyRows[1])))));
v2test('manual receipt cannot be substituted',()=>assert.throws(()=>vr(change(v2s,x=>x.manualRow[3]+=' '))));
v2test('counter reset rejected',()=>assert.throws(()=>vr(change(v2s,x=>x.health.find(r=>r[0]==='Soak observed cycles')[1]='1'))));
v2test('exception forces review, cannot authorize release',()=>{const r=vr(change(v2s,x=>x.health.find(r=>r[0]==='Soak exception cycles')[1]='4'));assert.equal(r.decision,'REVIEW_REQUIRED');assert.equal(r.rift.releaseAuthorized,false)});
v2test('wrong selected run rejected',()=>assert.throws(()=>vr(v2s,change(v2ev,x=>x.github.rift.run.runId++))));
v2test('Rift head drift requires new capture',()=>assert.throws(()=>vr(v2s,change(v2ev,x=>x.riftScope.head='a'.repeat(40)))));
v2test('domain source tamper denied',()=>assert.throws(()=>vr(v2s,change(v2ev,x=>x.riftScope.debtSource.text+=' '))));
v2test('unauthorized effect denied',()=>assert.throws(()=>vr(v2s,change(v2ev,x=>x.hostEffects.dispatches=1))));
v2test('stale observation denied',()=>assert.throws(()=>vr(change(v2s,x=>{const a=x.health.find(r=>r[0]==='Worker observed UTC');a[1]='2026-12-11T12:58:11.223Z'}))));
console.log('Unified v2 accepted-baseline adapter: '+v2count+'/'+v2count+' checks passed; one actual connector readback replay, other cases fixtures.');

 // Candidate migration rehearsal: altered historical fixture is never a live deployment claim.
 const next={...v2release,version:'1.1.2',revision:16,source:'Code-v1.1.2.gs',sourceBlob:'de513b4301c2652f9eba53a80267b6e25dcc15e4',previousVersion:'1.1.1',previousSource:'Code-v1.1.1.gs',previousBlob:v2release.sourceBlob};
 const nextText=JSON.stringify(next),nextBlob=(await import('node:crypto')).createHash('sha1').update('blob '+Buffer.byteLength(nextText)+'\0').update(nextText).digest('hex');
 const dep={classification:'VERIFIED_DEPLOYMENT_READBACK',release:next,releaseText:nextText,sourceBlob:next.sourceBlob,liveVersion:next.version,cdRunId:1,cdConclusion:'success',observedUtc:Object.fromEntries(v2s.health)['Worker observed UTC']};
 assert.throws(()=>createUnifiedRuntime(next));
 assert.throws(()=>createUnifiedRuntime(next,{...dep,liveVersion:'1.1.1'}));
 assert.throws(()=>createUnifiedRuntime(next,{...dep,sourceBlob:'0'.repeat(40)}));
 // Independent connector JSON reads must not depend on shared object identity.
 const candidate=createUnifiedRuntime(JSON.parse(JSON.stringify(next)),JSON.parse(JSON.stringify(dep)));
 assert.throws(()=>createUnifiedRuntime(next,{...dep,release:{...next,preflight:{...next.preflight,pending:1}}}));
 assert.equal(candidate.route('chạy ci xuyên repository').kind,'DENIED');
 assert.throws(()=>candidate.registerUnified('fixture',vg));
 const xs=structuredClone(v2s);xs.release=next;xs.releaseBlob=nextBlob;xs.health.find(r=>r[0]==='Runtime version')[1]=next.version;
 const out=candidate.unifiedReview(xs,v2ev,vg,accepted);
 assert.equal(out.runtime,'1.1.2');assert.equal(out.soak.status,'NEW_RELEASE_OBSERVATION_REQUIRED');assert.equal(out.decision,'REVIEW_REQUIRED');assert.equal(out.productionPromotion,false);
 assert.throws(()=>candidate.unifiedReview(v2s,v2ev,vg,accepted));
 console.log('Candidate unified migration PASS (synthetic deployment/readback fixtures; old soak not inherited).');

 // Current release migration fixture. Source is real; modified snapshot and deployment are test-only.
 const currentText=raw('../release.json'),current=JSON.parse(currentText);
 const currentBlob=(await import('node:crypto')).createHash('sha1').update('blob '+Buffer.byteLength(currentText)+'\0').update(currentText).digest('hex');
 const currentDep={classification:'VERIFIED_DEPLOYMENT_READBACK',release:current,releaseText:currentText,sourceBlob:current.sourceBlob,liveVersion:current.version,cdRunId:1,cdConclusion:'success',observedUtc:Object.fromEntries(v2s.health)['Worker observed UTC']};
 const currentOS=createUnifiedRuntime(current,currentDep);
 assert.throws(()=>createUnifiedRuntime(current));assert.throws(()=>createUnifiedRuntime(current,{...currentDep,sourceBlob:'0'.repeat(40)}));
 assert.equal(currentOS.route('rà soát vận hành hợp nhất').dispatch,false);
 const currentSnap=structuredClone(v2s);currentSnap.release=current;currentSnap.releaseBlob=currentBlob;currentSnap.health.find(r=>r[0]==='Runtime version')[1]=current.version;
 const currentReview=currentOS.unifiedReview(currentSnap,v2ev,vg,accepted);
 assert.equal(currentReview.runtime,current.version);assert.equal(currentReview.soak.status,'NEW_RELEASE_OBSERVATION_REQUIRED');assert.equal(currentReview.productionPromotion,false);
 console.log('Current release unified observer migration PASS; fixture only, not live acceptance.');
