import {documentPin} from './catalog.mjs';
function domainReviewCore({p,operational,autonomous,learning,catalog}) {
 const need=(x,m)=>{if(!x)throw Error(m)}, canon=x=>p.canonical(x), hash=x=>p.sha256(canon(x)), seal=x=>({...x,digest:hash(x)}), same=(a,b)=>canon(a)===canon(b), hex=(s,n)=>typeof s==="string"&&s.length===n&&/^[a-f0-9]+$/.test(s), norm=s=>s.normalize("NFC").trim().toLowerCase().replace(/[.!?]+$/u,"").replace(/\s+/gu," ");
 const utf8Bytes=s=>{let n=0;for(const ch of s){const c=ch.codePointAt(0);if(c>=0xd800&&c<=0xdfff)throw Error("invalid UTF-16");n+=c<128?1:c<2048?2:c<65536?3:4;}return n;};
 const allowed=["education","administration","knowledge","engineering","operations"];
 need(catalog.version==="3.0.0"&&catalog.routes.length===5&&new Set(catalog.routes.map(x=>x.id)).size===5&&new Set(catalog.routes.map(x=>x.domain)).size===5,"catalog schema");
 const aliases=new Set();
 for(const x of catalog.routes){need(allowed.includes(x.domain)&&x.mode==="read"&&x.adapter==="github"&&x.skill==="source-review"&&x.repo===catalog.repo&&x.ref===catalog.baseline&&hex(x.blob,40)&&typeof x.path==="string"&&!x.path.includes("..")&&Array.isArray(x.aliases)&&x.aliases.length>0,"invalid route");for(const a of x.aliases){need(a===norm(a)&&!aliases.has(a),"alias collision");aliases.add(a);}}
 const routes=JSON.parse(JSON.stringify(catalog.routes));
 function route(text){need(typeof text==="string"&&text.length>0&&text.length<=500,"invalid intent");const n=norm(text);if(n==="resume"||n==="tiếp tục"||n==="personal ai os resume")return {kind:"RESUME_LEGACY"};const matches=routes.filter(r=>r.aliases.includes(n));return matches.length===1?{kind:"ROUTE",id:matches[0].id,domain:matches[0].domain}:{kind:"UNSUPPORTED",reason:"host must map a clearly scoped read request; never infer permission"};}
 function pin(x){return [x.repo,x.path,x.ref,x.blob];}
 function plan(texts,grant){need(Array.isArray(texts)&&texts.length>0&&texts.length<=8,"bounded request");need(grant?.authorized===true&&grant.origin==="user-turn"&&grant.mode==="read"&&grant.repo===catalog.repo&&Array.isArray(grant.pins),"fresh authority required");const decisions=texts.map(route);need(decisions.every(d=>d.kind==="ROUTE"),"unsupported or ambiguous request");const items=decisions.map(d=>routes.find(r=>r.id===d.id));need(items.every(x=>grant.pins.some(y=>same(y,pin(x)))),"source not authorized");const keys=new Map();for(const x of items)keys.set(canon(pin(x)),pin(x));return seal({version:"3.0.0",mode:"read",items:items.map(x=>({id:x.id,domain:x.domain,pin:pin(x),skill:x.skill,adapter:x.adapter})),uniquePins:[...keys.values()],grantDigest:hash(grant)});}
 function project(item,content){
  need(typeof content==="string"&&content.length>0&&content.length<=200000,"invalid source text");
  const headings=content.split(/\r?\n/).filter(l=>/^#{1,6}\s+\S/.test(l));
  const result={headings:headings.slice(0,30),headingCount:headings.length,lineCount:content.split(/\r?\n/).length};
  if(item.id==="audit-release"){
   const j=JSON.parse(content);need(j.version==="2.3.0"&&j.status==="PASS_LIMITED_SCOPE"&&j.tests.total===354&&j.tests.failed===0&&j.registry.revision===22,"release gate");
   result.release={version:j.version,status:j.status,tests:j.tests,registry:j.registry.revision};result.reviewScope="pinned historical acceptance; not fresh regression";
  }else{
   need(headings.length>0,"no heading evidence");
   if(item.id==="review-lesson"){
    const prompts=[...content.matchAll(/^(\d+)\.\s+(.+)$/gm)].map(m=>({number:+m[1],text:m[2]}));
    const answers=[...content.matchAll(/^A(\d+)\.\s+(.+)$/gm)].map(m=>({number:+m[1],text:m[2]}));
    need(same(prompts.map(x=>x.number),[1,2,3,4,5,6])&&same(answers.map(x=>x.number),[1,2,3,4,5,6])&&content.includes("cause, mechanism, result, qualification")&&content.includes("Level: B2 / IELTS Speaking Part 3 practice. Time: 20 minutes."),"lesson inventory gate");
    result.lesson={promptNumbers:prompts.map(x=>x.number),answerNumbers:answers.map(x=>x.number),criteria:["cause","mechanism","result","qualification"],level:"B2 / IELTS Speaking Part 3",minutes:20};
    result.reviewScope="structural check, not semantic scoring or student pilot";
   }else if(item.id==="review-execution-qa"){
    const section=content.split("## M13 — Source-to-Obligation / Professional Document")[1];need(section,"M13 missing");
    const steps=[...section.matchAll(/^(\d+)\.\s+(.+)$/gm)].map(m=>({number:+m[1],text:m[2]}));
    const hard=section.match(/^Hard checks:\s*(.+)$/m);need(same(steps.map(x=>x.number),[1,2,3,4,5])&&hard,"administrative runbook gate");
    result.administration={method:"M13",steps,hardChecks:hard[1],requiresActualSource:true,draftOnly:true};result.reviewScope="process inventory; no actual school directive or legal compliance determination";
   }else if(item.id==="review-methodologies"){
    const modules=[...content.matchAll(/^- ([0-9]{2}_[A-Z_]+\.md): (.+)$/gm)].map(m=>({file:m[1],methods:[...m[2].matchAll(/M\d{2}/g)].map(x=>x[0]),description:m[2]}));
    const ids=modules.flatMap(x=>x.methods);need(modules.length===6&&same(ids,Array.from({length:13},(_,i)=>"M"+String(i+1).padStart(2,"0"))),"method index gate");
    result.knowledge={modules,methodCount:ids.length};result.reviewScope="index inventory; linked module content not read by this task";
   }else if(item.id==="review-acc-guide"){
    const release=headings.find(x=>x.includes("v0.6.0"));need(release&&headings.includes("## Queue protocol")&&content.includes("Never fabricate DONE"),"ACC guide gate");
    result.operations={acceptedReleaseHeading:release,queueProtocolPresent:true,liveHealthObserved:false};result.reviewScope="operating guide inventory; not live worker health";
   }else throw Error("unknown domain review");
  }return result;
 }
 async function execute(texts,grant,checkpoint,adapter,{deduplicate=true}={}) {
  const expected=plan(texts,grant);
  need(same(expected,checkpoint),"checkpoint mismatch");
  need(typeof adapter==="function","adapter unavailable");
  const cache=new Map(),outputs=[];
  let calls=0,sourceBytes=0;
  for(const item of expected.items){
   const key=canon(item.pin);
   let file=deduplicate?cache.get(key):null;
   if(!file){
    // A callback may mutate its argument or reuse a response object. Retain
    // only verified primitive values. Nothing from the reply selects a route.
    const pin=documentPin(item.pin[3]);
    calls++;
    const response=await adapter(item.pin.slice());
    const {pin:reported,blob,content}=response??{};
    need(Array.isArray(reported)&&same(reported,item.pin)&&blob===item.pin[3],"source identity mismatch");
    need(typeof content==="string"&&content.length<=pin.bytes&&utf8Bytes(content)===pin.bytes,"source size mismatch");
    const contentDigest=p.sha256(content);
    need(contentDigest===pin.content,"source content mismatch");
    file={content,contentDigest};
    sourceBytes+=pin.bytes;
    cache.set(key,file);
   }
   outputs.push({id:item.id,domain:item.domain,pin:item.pin,contentDigest:file.contentDigest,result:project(item,file.content)});
  }
  return seal({planDigest:expected.digest,outputs,calls,sourceBytes,providerTokens:null,policyChanged:false});
 }
 function resume(s,blob,request,lookup){operational.validate(s);return autonomous.next(s,blob,request,lookup);}
 function advice(...args){return learning.advice(...args);}
 function verifyRegistry(s,blob,snapshot,snapshotBlob){operational.validate(s);need(hex(blob,40)&&blob===snapshotBlob&&same(s,snapshot),"registry snapshot mismatch");return {revision:s.revision,digest:s.digest,blob,active:s.jobs.filter(j=>j.status==="ACTIVE").length};}
 return {route,plan,execute,resume,advice,verifyRegistry};
}
export {domainReviewCore};
