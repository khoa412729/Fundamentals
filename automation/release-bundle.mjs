import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {gitBlobSha} from './development/pilot/report.mjs';
import {readStatus} from './status.mjs';
const ROOT=fileURLToPath(new URL('../',import.meta.url));
const manifestPath='automation/release-bundle.json';
const need=(ok,message)=>{if(!ok)throw Error(message)};
export function selectRelease(bundle,worker){
 const choices=[['BASELINE',bundle.baseline],['CANDIDATE',bundle.candidate],['FORWARD_RECOVERY',bundle.forwardRecovery],... (bundle.executionCandidate?[['EXECUTION_CANDIDATE',bundle.executionCandidate]]:[]),... (bundle.executionRecovery?[['EXECUTION_RECOVERY',bundle.executionRecovery]]:[]),... (bundle.schedulerCandidate?[['SCHEDULER_CANDIDATE',bundle.schedulerCandidate]]:[]),...(bundle.performanceCandidate?[['PERFORMANCE_CANDIDATE',bundle.performanceCandidate]]:[]),...(bundle.androidCandidate?[['ANDROID_CANDIDATE',bundle.androidCandidate]]:[]),...(bundle.headlessCandidate?[['HEADLESS_CANDIDATE',bundle.headlessCandidate]]:[]),...(bundle.remediationCandidate?[['REMEDIATION_CANDIDATE',bundle.remediationCandidate]]:[])];
 const matched=choices.filter(([,p])=>p.version===worker.version&&p.revision===worker.revision&&p.sourceBlob===worker.sourceBlob);
 need(matched.length===1,'release outside reviewed bundle');
 return matched[0][0];
}
export function verifyBundle(root=ROOT){
 const b=JSON.parse(readFileSync(resolve(root,manifestPath),'utf8'));
 need(b.system==='ACC'&&b.status==='RELEASE_INVENTORY','bundle scope');
 const status=readStatus(root),w=status.worker;
 const historicalInventoryProfile=selectRelease(b,w);
 need(b.candidate.revision===b.baseline.revision+1&&b.forwardRecovery.revision===b.candidate.revision+1,'revision sequence');
 need(b.hostAcceptance===status.hostAcceptance.version&&b.zaloWire==='1.1.2','component contract');
 need(Object.keys(b.pins).length===17&&b.remediationCandidate?.revision===b.headlessCandidate.revision+1&&b.headlessCandidate?.revision===b.androidCandidate.revision+1&&b.androidCandidate?.revision===b.performanceCandidate.revision+1&&b.performanceCandidate?.revision===b.schedulerCandidate.revision+1&&b.schedulerCandidate?.revision===b.executionRecovery.revision+1&&b.executionCandidate?.revision===b.forwardRecovery.revision+1&&b.executionRecovery?.revision===b.executionCandidate.revision+1,'pin count');
 for(const [p,h] of Object.entries(b.pins)){
   need(/^automation\/[a-zA-Z0-9_./-]+$/.test(p)&&!p.split('/').includes('..')&&/^[a-f0-9]{40}$/.test(h),'invalid pin');
   need(gitBlobSha(readFileSync(resolve(root,p)))===h,'pin mismatch: '+p);
 }
 for(const item of [b.baseline,b.candidate,b.forwardRecovery,b.executionCandidate,b.executionRecovery,b.schedulerCandidate,b.performanceCandidate,b.androidCandidate,b.headlessCandidate,b.remediationCandidate]){
   const p='automation/apps-script/Code-v'+item.version+'.gs';
   need(b.pins[p]===item.sourceBlob,'worker pin');
 }
 return {system:'ACC',activeRelease:w.revision,activeVersion:w.version,activeProfile:'CURRENT_RELEASE_SOURCE',historicalInventoryProfile,candidateRelease:b.candidate.revision,forwardRecoveryRelease:b.forwardRecovery.revision,executionCandidateRelease:b.executionCandidate.revision,executionRecoveryRelease:b.executionRecovery.revision,verifiedPins:Object.keys(b.pins).length,openGates:b.openGates,productionPromotionAuthorized:false,liveStatus:'NOT_CHECKED'};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{console.log(JSON.stringify(verifyBundle(),null,2));}catch(e){console.error(e.message);process.exitCode=1;}
}
