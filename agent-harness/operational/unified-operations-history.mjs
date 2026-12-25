// ACC was retired and deleted on 25 December 2026. One completed job of the 'unified-operations' kind stays in the registry's
// hash chain. This module recognises that job and its receipt, so the chain can still be replayed; it registers and runs nothing new.
// The full capability and the evidence it replayed are in Git history at dcf4aa9, under automation/unified-runtime/.
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
const repo='khoa412729/Fundamentals',ref='761a27e732c57017050e823c3886ea7795a97d3d',root='automation/unified-runtime/';
const jobId='acc-v2-unified-operations-review',receiptDigest='d43c23ec30e427b089a3780abafda221870a3517fd33d5531c6abc688fc91211';
const pins=[
 [root+'v2-live-acc.json','b4112af7459a73b7fb12757cd35374d8b4fbf8a5'],
 [root+'v2-live-github.json','0604051fdb8c15c9f941a0ac423b2265bcfa04cd'],
 [root+'v2-accepted-release.json','ad817dcb21ca67518877ce3ccbe5951a1692966f'],
 [root+'v2-accepted-acceptance.json','91343cd16e64cb1d3436bba26a632705b864f663'],
 ['automation/execution/soak-v1.1.1-endpoint.json','fbf749a45ee88cb03548a98316e636ee4076f133'],
 [root+'github-snapshot.json','125c08c6ffdf6ce554d145b3b51df5b1c096b828']
].map(([path,blob])=>[repo,path,ref,blob]);
const need=(ok,m)=>{if(!ok)throw Error(m)};
export function unifiedOperationsHistory(p=persistentGoalEngine()){
 const hash=x=>p.sha256(p.canonical(x)),same=(x,y)=>p.canonical(x)===p.canonical(y);
 function validateRequest(req,grant){
  need(req?.id===jobId,'unified operations retired with ACC');
  need(same(req,{id:jobId,intent:'unified-operations-review',domain:'unified-operations',mode:'read',pins}),'unified request scope');
  need(same(grant,{authorized:true,origin:'user-turn',mode:'read',repo,domain:'unified-operations',taskId:jobId,pins}),'recorded scoped grant');
 }
 function verifyReceipt(j,x){
  validateRequest(j.request,j.grant);
  need(x&&x.goal===j.id&&x.state===j.state.digest,'unified receipt scope');
  const {digest,...body}=x;need(digest===receiptDigest&&hash(body)===digest,'recorded unified receipt');return true;
 }
 async function run(){throw Error('unified operations retired with ACC');}
 return {validateRequest,verifyReceipt,run};
}
