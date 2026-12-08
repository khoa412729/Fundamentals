import {learning} from './engine.mjs';
function runLearningTests(l,inputs,corpus,proposal,evidence,genesis,blob,registry){
 const out=[],test=(name,fn)=>{try{out.push({name,passed:!!fn()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=fn=>{try{fn();return false}catch{return true}},copy=x=>JSON.parse(JSON.stringify(x)),query={authorized:true,kind:'immutable-runtime-load',readOnly:true,exactPins:true};
 test('five provenance-separated observations',()=>l.extract(inputs).observations.length===5&&l.extract(inputs).digest===corpus.digest);
 test('source content tampering denied even with original blob',()=>{const x=copy(inputs);x.lesson.content+=' ';return reject(()=>l.extract(x));});
 test('wrong source ref denied',()=>{const x=copy(inputs);x.audit.ref='a'.repeat(40);return reject(()=>l.extract(x));});
 test('missing source denied',()=>{const x=copy(inputs);delete x.acc;return reject(()=>l.extract(x));});
 test('unapproved proposal denied',()=>reject(()=>l.select({...proposal,status:'ACTIVE'},corpus,inputs,query)));
 test('unauthorized retrieval blocked',()=>l.select(proposal,corpus,inputs,{...query,authorized:false}).status==='BLOCKED');
 test('unknown workload misses',()=>l.select(proposal,corpus,inputs,{...query,kind:'other'}).status==='MISS');
 test('mutable workload misses',()=>l.select(proposal,corpus,inputs,{...query,exactPins:false}).status==='MISS');
 test('write workload misses',()=>l.select(proposal,corpus,inputs,{...query,readOnly:false}).status==='MISS');
 test('staged retrieval not adoption',()=>{const x=l.select(proposal,corpus,inputs,query);return x.status==='HIT_STAGED'&&!x.productionAdopted&&x.requiresFreshVerification;});
 test('actual tradeoff forces review',()=>{const x=l.gate(proposal,corpus,inputs,evidence,null);return x.status==='REVIEW_REQUIRED'&&x.callReduction===6&&x.additionalBytes===21940&&!x.policyChanged;});
 test('forged self-sealed evidence denied',()=>{const {digest,...b}=evidence;return reject(()=>l.gate(proposal,corpus,inputs,l.seal({...b,candidateContentBytes:1}),null));});
 test('modified evidence digest denied',()=>reject(()=>l.gate(proposal,corpus,inputs,{...evidence,digest:'a'.repeat(64)},null)));
 test('approval assertion does not override tradeoff',()=>l.gate(proposal,corpus,inputs,evidence,{explicit:true,actor:'khoa412729',proposalDigest:proposal.digest,evidenceDigest:evidence.digest}).status==='REVIEW_REQUIRED');
 test('actual learning registry link verified',()=>l.verifyRegistry(registry,genesis,blob,corpus,inputs,proposal,evidence));
 test('wrong ancestor denied',()=>reject(()=>l.verifyRegistry(registry,genesis,'a'.repeat(40),corpus,inputs,proposal,evidence)));
 test('resealed adoption denied',()=>{const {digest,...b}=registry;const x=copy(b);x.entries[0].status='ACTIVE';return reject(()=>l.verifyRegistry(l.seal(x),genesis,blob,corpus,inputs,proposal,evidence));});
 test('verified registry advice stays advisory',()=>{const x=l.advice(registry,genesis,blob,corpus,inputs,proposal,evidence,query);return x.review==='REVIEW_REQUIRED'&&x.productionAdopted===false;});
 return out;
}
export {runLearningTests};
