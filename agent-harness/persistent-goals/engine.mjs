// v0.8.0: pure persistent goal registry. Trusted adapter supplies owner, Git blob and evidence.
// No connectors, network, scheduler or external effects here.
import {controller} from '../controller.mjs';
function persistentGoalEngine(h=controller()){
 const fail=m=>{throw Error(m)}, need=(x,m)=>{if(!x)fail(m)}, copy=x=>JSON.parse(JSON.stringify(x));
 const hex=(x,n)=>typeof x==='string'&&x.length===n&&/^[0-9a-f]+$/.test(x);
 const id=x=>typeof x==='string'&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(x);
 const str=(x,n=1000)=>typeof x==='string'&&x.length>0&&x.length<=n;
 function canonical(x){
  if(x===null||typeof x==='boolean'||typeof x==='string')return JSON.stringify(x);
  if(typeof x==='number'){need(Number.isSafeInteger(x),'unsafe number');return JSON.stringify(x);}
  if(Array.isArray(x)){need(Object.keys(x).length===x.length,'sparse or extended array');return '['+x.map(canonical).join(',')+']';}
  need(x&&typeof x==='object'&&(Object.getPrototypeOf(x)===Object.prototype||Object.getPrototypeOf(x)===null),'not JSON');
  return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}';
 }
 function sha256(s){
  const bytes=[];for(const ch of s){let n=ch.codePointAt(0);need(n<0xd800||n>0xdfff,'invalid Unicode');if(n<128)bytes.push(n);else if(n<2048)bytes.push(192|(n>>>6),128|(n&63));else if(n<65536)bytes.push(224|(n>>>12),128|((n>>>6)&63),128|(n&63));else bytes.push(240|(n>>>18),128|((n>>>12)&63),128|((n>>>6)&63),128|(n&63));}
  const bits=bytes.length*8;need(bits<2**32,'hash input cap');bytes.push(128);while(bytes.length%64!==56)bytes.push(0);bytes.push(0,0,0,0,(bits>>>24)&255,(bits>>>16)&255,(bits>>>8)&255,bits&255);
  const K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
  let H=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];const R=(x,n)=>(x>>>n)|(x<<(32-n));
  for(let off=0;off<bytes.length;off+=64){const w=[];for(let i=0;i<16;i++){const j=off+i*4;w[i]=(bytes[j]<<24)|(bytes[j+1]<<16)|(bytes[j+2]<<8)|bytes[j+3];}for(let i=16;i<64;i++){let a=w[i-15],b=w[i-2];w[i]=(w[i-16]+(R(a,7)^R(a,18)^(a>>>3))+w[i-7]+(R(b,17)^R(b,19)^(b>>>10)))|0;}
   let [a,b,c,d,e,f,g,j]=H;for(let i=0;i<64;i++){let t1=(j+(R(e,6)^R(e,11)^R(e,25))+((e&f)^(~e&g))+K[i]+w[i])|0,t2=((R(a,2)^R(a,13)^R(a,22))+((a&b)^(a&c)^(b&c)))|0;j=g;g=f;f=e;e=(d+t1)|0;d=c;c=b;b=a;a=(t1+t2)|0;}H=H.map((v,i)=>(v+[a,b,c,d,e,f,g,j][i])|0);
  }return H.map(x=>(x>>>0).toString(16).padStart(8,'0')).join('');
 }
 function record(r,owner){
  need(r&&r.owner===owner&&str(r.authority)&&str(r.scope)&&str(r.provenance)&&Array.isArray(r.decisions)&&r.decisions.length<=64&&r.decisions.every(x=>str(x)),'invalid ownership/scope/decisions');
  h.validate(r.state);need(r.state.goalId===r.id,'goal identity mismatch');
  if(r.state.status==='COMPLETED'){const q=r.state.finalQA;need(Array.isArray(q.criteria)&&q.criteria.length===r.state.criteria.length&&q.criteria.every((x,i)=>x.passed===true&&x.criterion===r.state.criteria[i]),'invalid final criteria');}
 }
 function seal(body){const data=canonical(body);need(data.length<=240000,'registry capacity');return {...copy(body),digest:sha256(data)};}
 function validate(r){
  need(r&&r.schema===1&&r.version==='0.8.0'&&id(r.owner)&&Number.isSafeInteger(r.revision)&&r.revision>=0&&r.revision<=10000&&Array.isArray(r.goals)&&r.goals.length<=16,'invalid registry');
  need(r.revision===0?(r.parentDigest===null&&r.parentBlob===null&&r.operation===null&&r.goals.length===0):(hex(r.parentDigest,64)&&hex(r.parentBlob,40)&&r.operation&&r.operation.actor===r.owner),'invalid chain metadata');
  need(new Set(r.goals.map(g=>g.id)).size===r.goals.length,'duplicate goal');r.goals.forEach(g=>record(g,r.owner));
  const {digest,...body}=r;need(hex(digest,64)&&seal(body).digest===digest,'digest mismatch');return true;
 }
 function init(owner){need(id(owner),'invalid owner');return seal({schema:1,version:'0.8.0',owner,revision:0,parentDigest:null,parentBlob:null,operation:null,goals:[]});}
 function select(r,actor,goalId){validate(r);need(actor===r.owner,'owner mismatch');const candidates=r.goals.filter(g=>g.state.status==='ACTIVE');if(goalId!==undefined){const g=r.goals.find(g=>g.id===goalId);need(g,'unknown goal');return {kind:g.state.status==='ACTIVE'?'GOAL':'STOP',goal:copy(g),next:h.next(g.state)};}if(candidates.length!==1)return {kind:candidates.length?'AMBIGUOUS':'NONE',ids:candidates.map(g=>g.id)};return select(r,actor,candidates[0].id);}
 function apply(r,{actor,expectedDigest,parentBlob,command}){
  validate(r);need(actor===r.owner,'owner mismatch');need(expectedDigest===r.digest&&hex(parentBlob,40),'stale checkpoint or missing blob');need(command&&str(command.op,30),'invalid operation');canonical(command);
  const goals=copy(r.goals),g=goals.find(x=>x.id===command.id);
  if(command.op==='register'){
   need(!g&&id(command.id)&&goals.length<16,'duplicate/capacity');const rec=copy(command.record);record(rec,r.owner);need(rec.id===command.id&&rec.state.status==='ACTIVE','invalid new goal');
   // Only genesis or explicitly documented, externally verified v0.7 migration.
   need(rec.state.attempts===0||str(command.migrationRef),'migration proof required');
   goals.push(rec);
  }else{
   need(g&&g.state.status==='ACTIVE','unknown or terminal goal');
   const a=command.args;
   switch(command.op){
    case 'decision':need(str(a)&&g.decisions.length<64,'invalid decision');g.decisions.push(a);break;
    case 'add':g.state=h.add(g.state,a.task,a.options);break;
    case 'start':g.state=h.start(g.state,a.id);break;
    case 'finish':g.state=h.finish(g.state,a.id,a.result);break;
    case 'recover':g.state=h.recover(g.state,a.id,a.result);break;
    case 'stop':g.state=h.stop(g.state,a.status,a.reason);break;
    case 'complete':g.state=h.complete(g.state,a);break;
    default:fail('unknown operation');
   }
  }
  const n=seal({schema:1,version:'0.8.0',owner:r.owner,revision:r.revision+1,parentDigest:r.digest,parentBlob,operation:{actor,command:copy(command)},goals});validate(n);return n;
 }
 function verifyLink(prev,prevBlob,next){validate(prev);validate(next);need(next.parentBlob===prevBlob&&next.parentDigest===prev.digest&&next.revision===prev.revision+1,'broken parent link');const r=apply(prev,{actor:next.operation.actor,expectedDigest:prev.digest,parentBlob:prevBlob,command:next.operation.command});need(canonical(r)===canonical(next),'transition replay mismatch');return true;}
 function compact(r,actor,goalId){const s=select(r,actor,goalId);if(!s.goal)return s;return {kind:s.kind,registryRevision:r.revision,digest:r.digest,id:s.goal.id,owner:s.goal.owner,authority:s.goal.authority,scope:s.goal.scope,provenance:s.goal.provenance,decisions:copy(s.goal.decisions),context:h.compact(s.goal.state)};}
 return {canonical,sha256,init,validate,select,apply,verifyLink,compact};
}
export {persistentGoalEngine};
