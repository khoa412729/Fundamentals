// Release identity is derived from the exact checked-in release manifest and source.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
const blob=s=>createHash('sha1').update('blob '+Buffer.byteLength(s)+'\\0'.replace('\\0','\0')).update(s).digest('hex');
export function activeRelease(){const r=JSON.parse(read('./release.json'));if(!/^\d+\.\d+\.\d+$/.test(r.version)||!Number.isSafeInteger(r.revision)||r.source!=='Code-v'+r.version+'.gs'||blob(read('./apps-script/'+r.source))!==r.sourceBlob)throw Error('active release source mismatch');return r;}
export function currentObservationProfile(acc){const r=activeRelease();if(acc?.runtimeVersion!==r.version||acc.revision!==r.revision||acc.sourceBlob!==r.sourceBlob)return false;const b=JSON.parse(read('./release-bundle.json'));const historical=[b.baseline,b.candidate,b.forwardRecovery,b.executionCandidate,b.executionRecovery,b.schedulerCandidate,b.performanceCandidate,b.androidCandidate,b.headlessCandidate,b.remediationCandidate].filter(Boolean).filter(x=>x.revision<=r.revision).map(x=>x.version);return [...historical,'1.1.1','1.1.2',r.version].includes(acc.receiptVersion);}
