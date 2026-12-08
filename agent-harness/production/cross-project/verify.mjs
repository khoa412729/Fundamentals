import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {controller} from '../../controller.mjs';
import {createRuntimeOS} from '../../runtime/engine.mjs';
const r=JSON.parse(readFileSync(new URL('./receipt.json',import.meta.url),'utf8'));
let n=0;const check=(ok,label)=>{assert.ok(ok,label);n++};
const reject=(fn,label)=>{assert.throws(fn,undefined,label);n++};
const root=new URL('../../../',import.meta.url);
for(const [path,pin] of Object.entries(r.fundamentals.pins)){const b=readFileSync(new URL(path,root));check(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')===pin,'unchanged '+path)}
const v=r.rift;check(v.goal==='PM-QUAL-01'&&v.q1.conclusion==='success'&&v.q1.scenarios===5&&v.q1.actions===141&&v.q1.assertions===56,'observed Q1 receipt');
check(v.q2.classification.includes('not independent')&&v.q3.classification.includes('not yet certified'),'no false promotion');
check(r.external.length===3&&r.boundary.includes('not a second ledger'),'external gates and authority');
const c=controller();
const tasks=Array.from({length:6},(_,i)=>({id:'q'+i,kind:i===3?'write':'read',priority:10,depends:i?['q'+(i-1)]:[],purpose:'Scoped PM qualification Q'+i,gate:'Verified evidence, not status alone'}));
let s=c.create({goalId:'pm-qual-01',objective:'Transient evidence replay only',criteria:['verified Q1–Q5; external gates separate'],allowedKinds:['read','write'],budget:{tasks:8,attempts:24,perTask:3},tasks});
for(const [i,ref] of [v.q0.ref,v.q1.ref+':'+v.q1.path,v.q2.ref+':'+v.q2.path].entries()){
 check(c.next(s).id==='q'+i,'dependency selection '+i);s=c.start(s,'q'+i);s=c.finish(s,'q'+i,{passed:true,ref,summary:'Historical observed scoped evidence (host readback)'});
}
s=c.start(s,'q3');s=c.resume(JSON.parse(JSON.stringify(s)));
check(c.next(s).kind==='RECOVER'&&c.next(s).id==='q3','resume pending write, do not restart Q1');
reject(()=>c.start(s,'q4'),'no dependent work before Q3 gate');
reject(()=>c.finish(s,'q3',{passed:true,ref:'',summary:'unverified'}),'missing evidence rejected');
reject(()=>c.complete(s,{passed:true,ref:'fake',criteria:[]}),'premature completion rejected');
const blocked=c.recover(s,'q3',{disposition:'AMBIGUOUS',ref:'synthetic negative control',summary:'uncertain write'});
check(blocked.status==='BLOCKED','ambiguous recovery fails closed');
const retry=c.recover(s,'q3',{disposition:'SAFE_TO_RETRY',ref:'synthetic negative control',summary:'verified absent effect'});
check(c.next(retry).id==='q3','retry only after absence');
check(c.compact(s).tasks.filter(t=>t.status==='DONE').length===3,'compact retains completed evidence');
const os=createRuntimeOS();check(os.route('chạy kiểm tra ACC').command==='WF_SYSTEM_CHECK','fixed ACC route preserved');
console.log(JSON.stringify({scope:'local receipt integrity and actual controller replay; negative controls synthetic; no cross-repo runtime or release certification',checks:n,passed:n}));
