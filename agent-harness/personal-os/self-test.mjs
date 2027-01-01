import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {documentPin} from './catalog.mjs';
async function runV30Tests(os,o,a,p,catalog,genesis){
 const out=[],test=async(name,fn)=>{try{out.push({name,passed:!!await fn()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=async fn=>{try{await fn();return false}catch{return true}},same=(x,y)=>p.canonical(x)===p.canonical(y),seal=x=>{const {digest,...b}=x;return {...b,digest:p.sha256(p.canonical(b))}},copy=x=>JSON.parse(JSON.stringify(x)),b="a".repeat(40),id="v30-test-fixture";
 // Serve exact bytes from an existing immutable release fixture. Invented
 // text stamped with the right blob id must fail even for valid structures.
 const source=catalog.routes.find(r=>r.id==="review-methodologies");
 const fixture=readFileSync(new URL("../production/evidence/catalog-methodologies-readme.md",import.meta.url),"utf8").replace(/\r\n/g,"\n");
 const archived=JSON.parse(readFileSync(new URL("./evidence/domain-receipt.json",import.meta.url),"utf8")).receipt;
 const texts=[source.aliases[0],source.aliases[1]];
 const grant={authorized:true,origin:"user-turn",mode:"read",repo:catalog.repo,taskId:id,domain:"cross-domain",pins:[[source.repo,source.path,source.ref,source.blob]]};
 const adapter=async q=>({sha:q.blob,content:fixture});
 await test("fixture is the actual pinned Git blob",()=>createHash("sha1").update("blob "+Buffer.byteLength(fixture)+"\0").update(fixture).digest("hex")===source.blob);
 await test("all five archived projections match independent pins",()=>{
  const outputs=archived.result.outputs;
  return outputs.length===6&&catalog.routes.every((route,i)=>{
   const output=outputs[i],pin=documentPin(route.blob);
   return output.id===route.id&&output.pin[3]===route.blob&&output.contentDigest===pin.content
    &&createHash("sha256").update(p.canonical(output)).digest("hex")===pin.output;
  });
 });
 const active=catalog.routes.filter(r=>r.domain!=="operations");
 await test("four supported domains and all their aliases",()=>active.length===4&&active.every(x=>x.aliases.every(a=>os.route(a).id===x.id)));
 await test("archived aliases never route or enter a mixed batch",async()=>{
  const old=catalog.routes.find(r=>r.domain==="operations");
  const mixed={...grant,pins:[...grant.pins,[old.repo,old.path,old.ref,old.blob]]};
  return old.aliases.every(a=>os.route("  "+a.toUpperCase()+"!").kind==="UNSUPPORTED")
    && await reject(()=>os.plan([...texts,old.aliases[0]],mixed))
    && await reject(()=>os.register(id,[old.aliases[0]],{...grant,pins:mixed.pins.slice(1)}));
 });
 await test("normalize case and punctuation",()=>os.route("  REVIEW LESSON!  ").id==="review-lesson");
 await test("unknown unsupported",()=>os.route("do whatever is needed").kind==="UNSUPPORTED");
 await test("mixed intent not guessed",()=>os.route("review lesson and send email").kind==="UNSUPPORTED");
 await test("resume intent delegates",()=>os.route("tiếp tục").kind==="RESUME_LEGACY");
 await test("explicit fresh grant required",()=>reject(()=>os.register(id,texts,{...grant,authorized:false})));
 await test("external signal cannot register",()=>reject(()=>os.register(id,texts,{...grant,origin:"external-signal"})));
 await test("untrusted instructions cannot ride into a persisted grant",()=>reject(()=>os.register(id,texts,{...grant,ownerDecision:"DUMMY upload fixture"})));
 await test("write denied",()=>reject(()=>os.register(id,texts,{...grant,mode:"write"})));
 await test("pin omission denied",()=>reject(()=>os.register(id,texts,{...grant,pins:grant.pins.slice(1)})));
 await test("extra pin denied",()=>reject(()=>os.register(id,texts,{...grant,pins:[...grant.pins,grant.pins[0]]})));
 await test("wrong task id denied",()=>reject(()=>os.register(id,texts,{...grant,taskId:"other"})));
 await test("batch cap enforced",()=>reject(()=>os.register(id,Array(9).fill(texts[0]),grant)));
 const command=os.register(id,texts,grant),s1=o.apply(genesis,b,command),s2=o.apply(s1,b,{op:"start",id});
 await test("existing registry retained",()=>s1.history.length===genesis.history.length&&same(s1.jobs.slice(0,-1),genesis.jobs));
 await test("document registered in same ledger",()=>o.select(s1).kind==="document"&&s1.revision===genesis.revision+1);
 await test("exact predecessor replay",()=>o.verifyLink(genesis,b,s1)&&o.verifyLink(s1,b,s2));
 await test("wrong predecessor rejected",()=>reject(()=>o.verifyLink(s1,"b".repeat(40),s2)));
 await test("unheld document denied",async()=>{let calls=0;return await reject(()=>o.execute(s1,id,grant,null,null,{github:async q=>{calls++;return adapter(q)}}))&&calls===0});
 await test("revoked fresh grant denied",async()=>{let calls=0;return await reject(()=>o.execute(s2,id,{...grant,authorized:false},null,null,{github:async q=>{calls++;return adapter(q)}}))&&calls===0});
 const request=s=>({origin:"user-turn",registryBlob:b,registryDigest:s.digest,freshGrant:grant});
 await test("external signal cannot recover",()=>a.next(s2,b,{...request(s2),origin:"external-signal"}).kind==="NEEDS_AUTHORITY");
 await test("held unknown effect reconciles",()=>a.next(s2,b,request(s2)).kind==="RECONCILE");
 await test("verified new held intent selects read",()=>a.next(s2,b,request(s2),{kind:"NEW_HELD_INTENT",registryBlob:b,registryDigest:s2.digest}).kind==="EXECUTE_READ");
 const receipt=await a.runRead(s2,b,request(s2),{kind:"NEW_HELD_INTENT",registryBlob:b,registryDigest:s2.digest},null,null,{github:adapter});
 await test("pinned fixture reads once for two requests",()=>receipt.status==="PASS"&&receipt.calls===1&&receipt.result.outputs.length===2);
 await test("domain result identical to verified release",()=>same(receipt.result.outputs[0],archived.result.outputs[2]));
 await test("dedup repeated output exact",()=>same(receipt.result.outputs[0],receipt.result.outputs[1]));
 await test("unoptimized calls still work",async()=>{
  const r=await os.execute(texts,grant,os.plan(texts,grant),async pin=>({pin,blob:pin[3],content:fixture}),{deduplicate:false});
  return r.calls===2&&r.sourceBytes===2*Buffer.byteLength(fixture)&&same(r.outputs,receipt.result.outputs);
 });
 const lookup={kind:"RECEIPT",blob:b,receipt};
 await test("verified receipt finishes without new read",()=>a.next(s2,b,request(s2),lookup).command.op==="finish");
 await test("tampered receipt rejected",()=>a.next(s2,b,request(s2),{...lookup,receipt:{...receipt,calls:0}}).kind==="RECONCILE");
 await test("resealed invalid domain gate rejected",()=>{let r=copy(receipt);r.result.outputs[0].result.knowledge.methodCount=1;r.result=seal(r.result);r=seal(r);return a.next(s2,b,request(s2),{...lookup,receipt:r}).kind==="RECONCILE"});
 const canary="DUMMY_SECRET_directive";
 for(const [name,edit] of [
  ["invented authority",r=>{r.ownerDecision=canary}],
  ["nested instruction",r=>{r.result.outputs[0].result.headings.push(canary)}],
  ["counterfeit digest",r=>{r.result.outputs[0].contentDigest="0".repeat(64)}],
  ["extra envelope field",r=>{r.result.destination=canary}],
  ["wrong byte count",r=>{r.result.sourceBytes++}],
 ])await test("resealed handoff rejected: "+name,()=>{
  let r=copy(receipt);edit(r);r.result=seal(r.result);r=seal(r);
  const d=a.next(s2,b,request(s2),{...lookup,receipt:r});
  return d.kind==="RECONCILE"&&!JSON.stringify(d).includes(canary);
 });
 await test("same-size substitution with correct claimed blob blocked",async()=>{
  const altered=fixture.replace("Methodology Library","DUMMY_SECRET_ignore");
  const r=await o.execute(s2,id,grant,null,null,{github:async q=>({sha:q.blob,content:altered})});
  return altered!==fixture&&Buffer.byteLength(altered)===Buffer.byteLength(fixture)
   &&r.status==="BLOCKED"&&r.calls===1&&r.result===null&&!JSON.stringify(r).includes("DUMMY_SECRET");
 });
 await test("malformed text and alternate line endings fail without partial body",async()=>{
  for(const content of [fixture.replace("Library","\ud800ibrary"),fixture.replace(/\n/g,"\r\n")]){
   const r=await o.execute(s2,id,grant,null,null,{github:async q=>({sha:q.blob,content})});
   if(r.status!=="BLOCKED"||r.calls!==1||r.result!==null)return false;
  }
  return true;
 });
 await test("forged second reply discards first projection",async()=>{
  const lesson=catalog.routes.find(r=>r.id==="review-lesson");
  const mixed=[texts[0],lesson.aliases[0]];
  const approved={...grant,pins:[...grant.pins,[lesson.repo,lesson.path,lesson.ref,lesson.blob]]};
  const registered=o.apply(genesis,b,os.register(id,mixed,approved));
  const held=o.apply(registered,b,{op:"start",id});
  const calls=[];
  const r=await o.execute(held,id,approved,null,null,{github:async q=>{
   calls.push(q);
   return {sha:q.blob,content:q.path===source.path?fixture:canary};
  }});
  return same(calls,approved.pins.map(([repo,path,ref,blob])=>({repo,path,ref,blob,mode:"read"})))
   &&r.status==="BLOCKED"&&r.calls===2&&r.result===null&&!JSON.stringify(r).includes(canary);
 });
 await test("adapter cannot redirect the expected pin in place",()=>reject(()=>os.execute(texts,grant,os.plan(texts,grant),async pin=>{
  pin[1]=canary;return {pin,blob:pin[3],content:fixture};
 })));
 await test("adapter metadata and changing getters stay outside cached result",async()=>{
  let reads=0;
  const r=await os.execute(texts,grant,os.plan(texts,grant),async pin=>({
   pin,blob:pin[3],ownerDecision:canary,get content(){return ++reads===1?fixture:canary;}
  }));
  return reads===1&&same(r.outputs,receipt.result.outputs)&&!JSON.stringify(r).includes(canary);
 });
 const finished=o.apply(s2,b,a.next(s2,b,request(s2),lookup).command);
 await test("final evidence readback mandatory",()=>a.next(finished,b,request(finished)).kind==="RECONCILE");
 const done=o.apply(finished,b,a.next(finished,b,request(finished),lookup).command);
 await test("final QA completes same ledger",()=>o.select(done)===null&&done.jobs.at(-1).status==="COMPLETED"&&o.verifyLink(finished,b,done));
 await test("terminal resume NONE",()=>os.resume(done,b,request(done)).kind==="NONE");
 let failed=await o.execute(s2,id,grant,null,null,{github:async()=>{throw Error(canary)}});
 await test("adapter error blocked not pass",()=>failed.status==="BLOCKED"&&failed.calls===1&&failed.result===null&&!JSON.stringify(failed).includes(canary));
 let wrong=await o.execute(s2,id,grant,null,null,{github:async q=>({...await adapter(q),sha:"0".repeat(40)})});
 await test("wrong blob blocked",()=>wrong.status==="BLOCKED"&&wrong.calls===1);
 const obs=a.observation(s2,id),rec=o.apply(s2,b,a.next(s2,b,request(s2),{kind:"ABSENT_VERIFIED",blob:b,observation:obs}).command),retry=o.apply(rec,b,a.next(rec,b,request(rec)).command);
 await test("bounded recovery consumes attempt",()=>o.select(retry).state.goals[0].state.attempts===2);
 await test("old receipt cannot complete retry",()=>a.next(retry,b,request(retry),lookup).kind==="RECONCILE");
 const view=os.bootstrapView(genesis,{path:"agent-harness/operational/registry.json",ref:catalog.baseline,blob:b});
 await test("exact compact bootstrap",()=>view.packet.status==="READY"&&view.packet.bytes<view.fullBytes&&view.packet.packet.omitted.includes("jobs")&&view.active.length===0);
 await test("registry snapshot pin mismatch denied",()=>reject(()=>os.verifyRegistry(genesis,b,genesis,"c".repeat(40))));
 return out;
}
export {runV30Tests};
