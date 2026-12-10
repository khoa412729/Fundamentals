import { readFileSync } from 'node:fs';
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
export function loadInputs(root=fileURLToPath(new URL('../../../',import.meta.url))){
 return ['automation/unified-runtime/acceptance.json','automation/release.json','agent-harness/operational/registry.json'].map(p=>JSON.parse(readFileSync(resolve(root,p),'utf8')));
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{console.log(JSON.stringify(buildReport(...loadInputs()),null,2));}catch(e){console.error('Report rejected: '+e.message);process.exitCode=1;}
}
