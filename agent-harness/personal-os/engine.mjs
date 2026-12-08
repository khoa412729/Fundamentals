import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
import {operational} from '../operational/engine.mjs';
import {autonomous} from '../autonomous/engine.mjs';
import {learning} from '../learning/engine.mjs';
import {resourceOptimizer} from '../resource/engine.mjs';
import {domainReviewCore} from './review-core.mjs';
import {catalogV3} from './catalog.mjs';
import {createDocumentCapability} from './document-capability.mjs';
function createOS(catalog=catalogV3()){
 const p=persistentGoalEngine(),o=operational(),a=autonomous(o,p),l=learning(p),r=resourceOptimizer(p);
 if(p.canonical(catalog)!==p.canonical(catalogV3()))throw Error('catalog pin mismatch');
 const os=domainReviewCore({p,operational:o,autonomous:a,learning:l,catalog});
 function bootstrapView(s,source,maxBytes=2048){o.validate(s);if(source.path!=='agent-harness/operational/registry.json')throw Error('registry source required');const required=['version','owner','revision','digest','parentBlob','parentDigest'];const packet=r.context(s,{required,optional:['event'],source,maxBytes});r.verifyContext(s,packet,required,source);return {packet,fullBytes:r.size(s),active:s.jobs.filter(j=>j.status==='ACTIVE').map(j=>({id:j.id,kind:j.kind,status:j.status})),limitations:'preflight only; full validated registry and ancestry required for effects'};}
 const doc=createDocumentCapability(p);
 const accAliases=['observe acc','check acc health','kiểm tra trạng thái acc','kiểm tra sức khỏe acc'];
 function route(text){
  if(typeof text==='string'&&accAliases.includes(text.normalize('NFC').trim().toLowerCase().replace(/[.!?]+$/u,'').replace(/\s+/gu,' ')))return {kind:'ROUTE',id:'observe-acc',domain:'operations',workflow:'observe-acc',engine:'operational+unified',skill:'acc-observation',connector:'google-drive',adapter:'acc'};
  const d=os.route(text);if(d.kind!=='ROUTE')return d;return {...d,workflow:'review-domain-batch',engine:'operational+pge',skill:'source-review',connector:'github',adapter:'github'};
 }
 function register(id,texts,grant,priority=10){
  if(!Array.isArray(texts)||texts.length===0)throw Error('explicit bounded intents required');
  const decisions=texts.map(route);
  if(decisions.some(d=>d.id==='observe-acc')){
   if(texts.length!==1||!grant||Object.keys(grant).sort().join(',')!=='accRead,authorized,goalId,origin,repo,taskId'||grant.origin!=='user-turn'||grant.authorized!==true||grant.accRead!==true||grant.repo!==catalogV3().repo||grant.goalId!==id||grant.taskId!=='observe')throw Error('exact fresh ACC read scope required; use a separate job');
   return {op:'register',id,priority,request:{intent:'observe-acc',goalId:id,mode:'read'},grant};
  }
  return doc.registration(id,texts,grant,priority);
 }
 return {...os,route,register,bootstrapView};
}
export {createOS};
