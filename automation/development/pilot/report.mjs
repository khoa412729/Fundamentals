import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
export function buildReport(a,l,r){
 const need=(ok,msg)=>{if(!ok)throw new Error(msg)};
 need(a?.version==="2.0.0"&&a.status==="PASS_ACCEPTED_TECHNICAL_SCOPE","technical acceptance missing");
 need(typeof l?.version==="string"&&Number.isSafeInteger(l.revision)&&l.revision>0&&/^[a-f0-9]{40}$/.test(l.sourceBlob),"invalid release");
 need(a.production?.version===l.version&&a.production.revision===l.revision&&a.baseline?.version===l.version&&a.baseline.revision===l.revision&&a.baseline.sourceBlob===l.sourceBlob,"worker mismatch");
 need(Number.isSafeInteger(r?.revision)&&r.revision===a.job?.registryRevision&&r.revision===a.scopeReplay?.registryRevision&&a.scopeReplay.conclusion==="success","registry mismatch");
 need(a.job.id==="acc-v2-unified-operations-review"&&a.job.status==="COMPLETED"&&Array.isArray(r.jobs),"review missing");
 const matches=r.jobs.filter(j=>j?.id===a.job.id);
 need(matches.length===1&&matches[0].status==="COMPLETED"&&matches[0].receipt?.status==="PASS"&&/^[a-f0-9]{40}$/.test(a.job.receiptBlob)&&/^[a-f0-9]{64}$/.test(a.job.receiptDigest)&&matches[0].receipt.blob===a.job.receiptBlob&&matches[0].receipt.digest===a.job.receiptDigest,"review receipt mismatch");
 need(a.ownerScope?.riftClientExperimentsRequired===false&&a.ownerScope.riftProductReleaseRequired===false&&a.ownerScope.riftInternalBlockersBlockAcc===false&&a.ownerScope.riftProductReleaseAuthorized===false&&a.domain?.blocksAcc===false&&a.domain.releaseAuthorized===false,"Rift scope mismatch");
 return {host:{version:a.version,status:a.status},worker:{version:l.version,revision:l.revision,evidence:"accepted snapshot, not live telemetry"},registry:{revision:r.revision,reviewId:a.job.id,status:matches[0].status},rift:{empiricalValidationRequired:false,productReleaseAuthorized:false}};
}
// Narrow compatibility review for the existing rev15 -> rev16 release transition.
// Historical technical acceptance never proves current worker telemetry.
export function buildUnifiedReport(a, accepted, r, current, observedBlob){
 const historical=buildReport(a,accepted,r);
 const need=(ok,msg)=>{if(!ok)throw new Error(msg)};
 need(current?.version==="1.1.2"&&current.revision===16&&
      current.source==="Code-v1.1.2.gs"&&current.sourceBlob==="de513b4301c2652f9eba53a80267b6e25dcc15e4"&&
      observedBlob===current.sourceBlob&&current.revision===accepted.revision+1&&
      current.previousVersion===accepted.version&&current.previousBlob===accepted.sourceBlob&&
      current.previousSource===accepted.source&&current.intent==="promote","manifest transition not verified");
 return {host:historical.host,acceptedWorker:historical.worker,
         currentRelease:{version:current.version,revision:current.revision,evidence:"repository manifest and source blob verified; not live telemetry"},
         registry:historical.registry,rift:historical.rift,
         integration:"LIVE_REV16_RECEIPT_NOT_VERIFIED",runtimePromotionAuthorized:false};
}
const ROOT=fileURLToPath(new URL('../../../',import.meta.url));
export function loadInputs(root=ROOT){
 return ['automation/unified-runtime/acceptance.json','automation/unified-runtime/v2-accepted-release.json','agent-harness/operational/registry.json'].map(p=>JSON.parse(readFileSync(resolve(root,p),'utf8')));
}
export function gitBlobSha(bytes){
 return createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
}
export function loadUnifiedInputs(root=ROOT){
 const historical=loadInputs(root);
 const current=JSON.parse(readFileSync(resolve(root,'automation/release.json'),'utf8'));
 // Never follow a caller-controlled path outside the reviewed source.
 if(current?.source!=="Code-v1.1.2.gs")throw new Error("unreviewed release source");
 const bytes=readFileSync(resolve(root,'automation/apps-script/Code-v1.1.2.gs'));
 return [...historical,current,gitBlobSha(bytes)];
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{console.log(JSON.stringify(buildUnifiedReport(...loadUnifiedInputs()),null,2));}catch(e){console.error('Report rejected: '+e.message);process.exitCode=1;}
}
