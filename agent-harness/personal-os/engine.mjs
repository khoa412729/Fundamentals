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
 const {storedPlan,...os}=domainReviewCore({p,operational:o,autonomous:a,learning:l,catalog});
 function bootstrapView(s,source,maxBytes=2048){
  o.validate(s);
  if(source.path!=='agent-harness/operational/registry.json')throw Error('registry source required');
  const required=['version','owner','revision','digest','parentBlob','parentDigest'];
  const active=s.jobs.filter(j=>j.status==='ACTIVE' && (
   j.kind==='education'||j.kind==='engineering'||
   (j.kind==='document'&&doc.current(doc.validateRequest(j.request,j.grant)))
  )).map(({id,kind,status})=>({id,kind,status}));
  // A terminal event belongs in the verified ledger, not the next task's prompt.
  const optional=active.some(j=>j.id===s.event?.id)?['event']:[];
  const packet=r.context(s,{required,optional,source,maxBytes});
  r.verifyContext(s,packet,required,source);
  return {packet,fullBytes:r.size(s),active,limitations:'preflight only; full validated registry and ancestry required for effects'};
 }
 const doc=createDocumentCapability(p);
 function route(text){
  const d=os.route(text);if(d.kind!=='ROUTE')return d;return {...d,workflow:'review-domain-batch',engine:'operational+pge',skill:'source-review',connector:'github',adapter:'github'};
 }
 function register(id,texts,grant,priority=10){
  if(!Array.isArray(texts)||texts.length===0)throw Error('explicit bounded intents required');
  return doc.registration(id,texts,grant,priority);
 }
 return {...os,route,register,bootstrapView};
}
export {createOS};
