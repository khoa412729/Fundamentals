// Fixed first use case: audit actual immutable cross-system captures, not fresh telemetry or domain execution.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {createUnifiedRuntime} from './observe.mjs';
import {persistentGoalEngine} from '../../agent-harness/persistent-goals/engine.mjs';
const repo='khoa412729/Fundamentals',ref='761a27e732c57017050e823c3886ea7795a97d3d',root='automation/unified-runtime/';
const pins=[
 [root+'v2-live-acc.json','b4112af7459a73b7fb12757cd35374d8b4fbf8a5'],
 [root+'v2-live-github.json','0604051fdb8c15c9f941a0ac423b2265bcfa04cd'],
 [root+'v2-accepted-release.json','ad817dcb21ca67518877ce3ccbe5951a1692966f'],
 [root+'v2-accepted-acceptance.json','91343cd16e64cb1d3436bba26a632705b864f663'],
 ['automation/execution/soak-v1.1.1-endpoint.json','fbf749a45ee88cb03548a98316e636ee4076f133'],
 [root+'github-snapshot.json','125c08c6ffdf6ce554d145b3b51df5b1c096b828']
];
const expectedPins=()=>pins.map(([path,blob])=>[repo,path,ref,blob]);
const need=(ok,m)=>{if(!ok)throw Error(m)};
export const blobOf=x=>createHash('sha1').update('blob '+Buffer.byteLength(x)+'\0').update(x).digest('hex');
export function unifiedGrant(id){return {authorized:true,origin:'user-turn',mode:'read',repo,domain:'unified-operations',taskId:id,pins:expectedPins()};}
export function createUnifiedCapability(p=persistentGoalEngine()){
 const hash=x=>p.sha256(p.canonical(x)),same=(x,y)=>p.canonical(x)===p.canonical(y),seal=x=>({...x,digest:hash(x)});
 function registration(id,grant,priority=10){
  const request={id,intent:'unified-operations-review',domain:'unified-operations',mode:'read',pins:expectedPins()};
  validateRequest(request,grant);return {op:'register',id,priority,request,grant};
 }
 function validateRequest(req,grant){
  need(req&&typeof req.id==='string'&&/^[a-z0-9][a-z0-9-]{0,63}$/.test(req.id)&&same(req,{id:req.id,intent:'unified-operations-review',domain:'unified-operations',mode:'read',pins:expectedPins()}),'unified request scope');
  need(same(grant,unifiedGrant(req.id)),'exact current scoped grant');
 }
 function project(contents){
  need(contents.length===pins.length&&contents.every((t,i)=>typeof t==='string'&&blobOf(t)===pins[i][1]),'source pin mismatch');
  const [s,e,releaseText,acceptanceText,endpointText,priorGithubText]=contents;
  const release=JSON.parse(releaseText),snapshot=JSON.parse(s);
  const r=createUnifiedRuntime(release).unifiedReview(snapshot,JSON.parse(e),{authorized:true,origin:'user-turn',mode:'read-only-unified-review',repository:repo,workbookId:snapshot.workbookId,riftRepository:'khoa412729/Rift-suite'},{releaseText,acceptanceText,endpointText,priorGithubText});
  need(r.decision==='OPERATIONAL_REVIEW_VERIFIED_DOMAIN_RELEASE_BLOCKED'&&r.rift.releaseAuthorized===false&&!r.domainExecution&&!r.productionPromotion,'bounded review gate');
  return {observedUtc:r.observedUtc,runtime:r.runtime,decision:r.decision,observations:r.observations,ledger:r.ledger,rift:r.rift,soak:r.soak,domainExecution:false,productionPromotion:false,additionalWorkerGets:0,scope:'immutable evidence review; not current telemetry'};
 }
 function verifyReceipt(j,x){
  validateRequest(j.request,j.grant);
  need(x&&x.goal===j.id&&x.state===j.state.digest&&['PASS','BLOCKED'].includes(x.status),'unified receipt scope');
  const {digest,...body}=x;need(hash(body)===digest&&same(x.pins,expectedPins())&&Number.isInteger(x.calls)&&x.calls>=0&&x.calls<=pins.length,'unified receipt digest/budget');
  if(x.status==='BLOCKED'){need(x.result===null&&x.errorClass==='READ_OR_REVIEW_FAILURE','blocked receipt');return true;}
  need(x.calls===pins.length&&x.errorClass===null,'unified receipt calls');
  // Replay immutable checked-in evidence using exact source pins; no external write or network call.
  const expected=project(pins.map(([path])=>readFileSync(new URL('../../'+path,import.meta.url),'utf8')));
  need(same(x.result,expected),'unified receipt projection');return true;
 }
 async function run(j,freshGrant,read){
  validateRequest(j.request,freshGrant);
  need(same(j.grant,freshGrant)&&typeof read==='function'&&j.state.goals[0].state.tasks.some(t=>t.id==='observe'&&t.status==='RUNNING')&&j.state.goals[0].scope===hash({task:j.request,grant:j.grant}),'held scoped unified intent required');
  let calls=0,result=null;
  try{
   const content=[];
   for(const [repo,path,ref,blob] of expectedPins()){calls++;const x=await read({repo,path,ref,blob,mode:'read'});need(x.sha===blob&&blobOf(x.content)===blob,'readback pin');content.push(x.content);}
   result=project(content);
  }catch{return seal({goal:j.id,state:j.state.digest,status:'BLOCKED',pins:expectedPins(),calls,result:null,errorClass:'READ_OR_REVIEW_FAILURE'});}
  const receipt=seal({goal:j.id,state:j.state.digest,status:'PASS',pins:expectedPins(),calls,result,errorClass:null});verifyReceipt(j,receipt);return receipt;
 }
 return {registration,validateRequest,verifyReceipt,run};
}
