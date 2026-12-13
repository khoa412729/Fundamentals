// Repository-only integrity check; no host import, network, dispatch or authorization.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
const expected=Object.freeze({
  'router.py':'27fb902b04d532614892995c635e282d16a10786e94c3694982a5a8f686e2670',
  'acc_adapter.py':'7e7cccb96ccb7751b1c0cdb4698b065a364326b61c2fd1a04d54db504b2ee894',
  'auto_once.py':'d15d5010335015c0467c05398d0a2b9fba6b79683ea5aa2c627f2aaeb510cabc'
});
const need=(ok,m)=>{if(!ok)throw Error(m);};
export function verifyCIHost(root,read=readFileSync){
  const dir=resolve(root,'automation/zenny-ci/host-runtime');
  const m=JSON.parse(read(resolve(dir,'manifest.json'),'utf8'));
  need(m.schema==='ACC-CI-HOST-1'&&m.capability==='CI_EXECUTION'&&m.entry==='auto_once.py','CI host identity');
  need(m.authority==='FINITE_EXISTING_HOST_GRANT_ONLY'&&m.expiresUtc==='2026-12-20T04:00:00+00:00'&&m.maxReservations===3,'CI host grant');
  need(Object.keys(m.sha256).sort().join(',')===Object.keys(expected).sort().join(','),'CI host inventory');
  for(const [name,hash] of Object.entries(expected)){
    need(m.sha256[name]===hash&&createHash('sha256').update(read(resolve(dir,name))).digest('hex')===hash,'CI host pin mismatch: '+name);
  }
  need(m.policy.preferred==='zenny'&&m.policy.fallback==='cloud'&&m.policy.busy==='WAIT'&&m.policy.unknown==='HOLD'&&m.policy.cloudRequiresReachableHost===true&&m.policy.legacyRecurring==='cloud'&&m.policy.newScheduler===false,'CI host route policy');
  need(m.policy.ownerPushEvidence==='PINNED_MAIN_PUSH_WORKFLOW_SUCCESS'&&m.policy.ownerPushWorkflowId===445008838&&m.policy.ownerPushWorkflowBlob==='fa875d4b50392626452801d3c6c6c5cb4f3a41b3','owner push proof policy');
  need(m.release.version==='1.1.6'&&m.release.revision===20&&m.release.sourceBlob==='935105b2281f70a78f95c92e52a5a77f54e4fac8','CI host release pin');
  need(m.acceptance.classification==='OPERATIONAL_ACCEPTANCE_LIMITED_SCOPE'&&m.acceptance.newDispatchLive==='WAIVED_NOT_TESTED'&&m.acceptance.fallbackLive==='WAIVED_NOT_TESTED','CI host evidence classification');
  return {capability:m.capability,sourceVerified:true,sourceFiles:3,hostEntry:m.entry,authority:m.authority,expiresUtc:m.expiresUtc,policy:m.policy,acceptance:m.acceptance,liveStatus:'NOT_CHECKED',executionAuthorized:false};
}
