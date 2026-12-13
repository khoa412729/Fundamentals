// Canonical ACC repository inventory. Read only; no network, jobs or deployment.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {buildReport,loadInputs,gitBlobSha} from './development/pilot/report.mjs';
import {verifyCIHost} from './zenny-ci/host-runtime/verify.mjs';
const ROOT=fileURLToPath(new URL('../',import.meta.url));
const need=(ok,message)=>{if(!ok)throw new Error(message);};
export function verifyWorker(manifest,readSource){
  need(manifest && typeof manifest.version==='string' && /^\d+\.\d+\.\d+$/.test(manifest.version),'invalid worker version');
  need(Number.isSafeInteger(manifest.revision)&&manifest.revision>0,'invalid worker revision');
  need(manifest.source==='Code-v'+manifest.version+'.gs','invalid worker source');
  need(typeof manifest.sourceBlob==='string'&&/^[a-f0-9]{40}$/.test(manifest.sourceBlob),'invalid worker blob');
  const bytes=readSource(manifest.source);
  need(Buffer.isBuffer(bytes)&&gitBlobSha(bytes)===manifest.sourceBlob,'worker blob mismatch');
  need(bytes.toString('utf8').includes("const BRIDGE_VERSION = '"+manifest.version+"'"),'worker version marker mismatch');
  return {version:manifest.version,revision:manifest.revision,source:manifest.source,sourceBlob:manifest.sourceBlob,evidence:'repository source verified; live deployment not verified'};
}
export function readStatus(root=ROOT){
  const historical=buildReport(...loadInputs(root));
  const release=JSON.parse(readFileSync(resolve(root,'automation/release.json'),'utf8'));
  const worker=verifyWorker(release,name=>readFileSync(resolve(root,'automation/apps-script',name)));
  return {system:'ACC',worker,ciExecution:verifyCIHost(root),hostAcceptance:historical.host,historicalAcceptedWorker:historical.worker,registrySnapshot:historical.registry,domainBoundary:historical.rift,liveStatus:'NOT_CHECKED',runtimePromotionAuthorized:false,executionAuthorized:false};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  try{console.log(JSON.stringify(readStatus(),null,2));}catch(e){console.error('ACC status rejected: '+e.message);process.exitCode=1;}
}
