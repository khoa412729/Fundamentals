import {createOS} from './engine.mjs';
import {operational} from '../operational/engine.mjs';
import {autonomous} from '../autonomous/engine.mjs';
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
import {catalogV3} from './catalog.mjs';
async function runV30Tests(os,o,a,p,catalog,genesis){
 const out=[],test=async(name,fn)=>{try{out.push({name,passed:!!await fn()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=async fn=>{try{await fn();return false}catch{return true}},same=(x,y)=>p.canonical(x)===p.canonical(y),seal=x=>{const {digest,...b}=x;return {...b,digest:p.sha256(p.canonical(b))}},copy=x=>JSON.parse(JSON.stringify(x)),b="a".repeat(40),id="v30-test-fixture";
 const texts=[...catalog.routes.map(x=>x.aliases[0]),catalog.routes[0].aliases[0]],grant={authorized:true,origin:"user-turn",mode:"read",repo:catalog.repo,taskId:id,domain:"cross-domain",pins:catalog.routes.map(x=>[x.repo,x.path,x.ref,x.blob])};
 const byId={
  "review-lesson":"# Lesson\nLevel: B2 / IELTS Speaking Part 3 practice. Time: 20 minutes.\n## Practice prompts\n"+Array.from({length:6},(_,i)=>`${i+1}. Why?`).join("\n")+"\n## Model answers\n"+Array.from({length:6},(_,i)=>`A${i+1}. Because...`).join("\n")+"\n## Teacher instructions\ncause, mechanism, result, qualification",
  "review-execution-qa":"# QA\n## M13 — Source-to-Obligation / Professional Document\n"+Array.from({length:5},(_,i)=>`${i+1}. Step ${i+1}`).join("\n")+"\nHard checks: verify source",
  "review-methodologies":"# Library\n- 01_REASONING.md: M01, M02, M03\n- 02_IELTS.md: M04, M05\n- 03_EDITORIAL.md: M06\n- 04_ASSESSMENT_ITEMS.md: M07, M08\n- 05_TEACHING_RESEARCH.md: M09, M10\n- 06_EXECUTION_QA.md: M11, M12, M13",
  "audit-release":JSON.stringify({version:"2.3.0",status:"PASS_LIMITED_SCOPE",tests:{total:354,failed:0},registry:{revision:22}}),
  "review-acc-guide":"# ACC\n## Queue protocol\nNever fabricate DONE\n## v0.6.0 — Operational Hardening (accepted)"
 };
 const adapter=async q=>({sha:q.blob,content:byId[catalog.routes.find(x=>x.path===q.path).id]});
 await test("five supported domains",()=>catalog.routes.every(x=>os.route(x.aliases[0]).domain===x.domain));
 await test("Vietnamese aliases",()=>catalog.routes.every(x=>os.route(x.aliases.at(-1)).id===x.id));
 await test("normalize case and punctuation",()=>os.route("  REVIEW LESSON!  ").id==="review-lesson");
 await test("unknown unsupported",()=>os.route("do whatever is needed").kind==="UNSUPPORTED");
 await test("mixed intent not guessed",()=>os.route("review lesson and send email").kind==="UNSUPPORTED");
 await test("resume intent delegates",()=>os.route("tiếp tục").kind==="RESUME_LEGACY");
 await test("explicit fresh grant required",()=>reject(()=>os.register(id,texts,{...grant,authorized:false})));
 await test("external signal cannot register",()=>reject(()=>os.register(id,texts,{...grant,origin:"external-signal"})));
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
 await test("actual code fixture five source reads",()=>receipt.status==="PASS"&&receipt.calls===5&&receipt.result.outputs.length===6);
 await test("domain result gates",()=>receipt.result.outputs[0].result.lesson.promptNumbers.length===6&&receipt.result.outputs[1].result.administration.steps.length===5&&receipt.result.outputs[2].result.knowledge.methodCount===13&&receipt.result.outputs[3].result.release.tests.total===354&&receipt.result.outputs[4].result.operations.liveHealthObserved===false);
 await test("dedup repeated output exact",()=>same(receipt.result.outputs[0],receipt.result.outputs[5]));
 const lookup={kind:"RECEIPT",blob:b,receipt};
 await test("verified receipt finishes without new read",()=>a.next(s2,b,request(s2),lookup).command.op==="finish");
 await test("tampered receipt rejected",()=>a.next(s2,b,request(s2),{...lookup,receipt:{...receipt,calls:0}}).kind==="RECONCILE");
 await test("resealed invalid domain gate rejected",()=>{let r=copy(receipt);r.result.outputs[0].result.lesson.answerNumbers=[1];r.result=seal(r.result);r=seal(r);return a.next(s2,b,request(s2),{...lookup,receipt:r}).kind==="RECONCILE"});
 const finished=o.apply(s2,b,a.next(s2,b,request(s2),lookup).command);
 await test("final evidence readback mandatory",()=>a.next(finished,b,request(finished)).kind==="RECONCILE");
 const done=o.apply(finished,b,a.next(finished,b,request(finished),lookup).command);
 await test("final QA completes same ledger",()=>o.select(done)===null&&done.jobs.at(-1).status==="COMPLETED"&&o.verifyLink(finished,b,done));
 await test("terminal resume NONE",()=>os.resume(done,b,request(done)).kind==="NONE");
 let failed=await o.execute(s2,id,grant,null,null,{github:async()=>{throw Error("fixture interruption")}});
 await test("adapter error blocked not pass",()=>failed.status==="BLOCKED"&&failed.calls===1&&failed.result===null);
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
