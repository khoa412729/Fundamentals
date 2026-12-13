import * as api from './strategy.mjs';
function runTests(api) {
 const {selectTarget,inputPlan,classifyEffect,nextScroll,batchPlan}=api;
 const cases=[
 ["visible",()=>selectTarget([{text:"OK"}],"ok").kind==="visible"],
 ["unicode",()=>selectTarget([{text:"Tiếng Việt"}],"TIẾNG VIỆT").kind==="visible"],
 ["offscreen",()=>selectTarget([{text:"Yi",offscreen:true}],"Yi").kind==="scroll"],
 ["hidden",()=>selectTarget([{text:"Yi",hidden:true}],"Yi").kind==="hidden"],
 ["ambiguous",()=>selectTarget([{text:"Yi"},{text:"Yi"}],"Yi").kind==="ambiguous"],
 ["missing",()=>selectTarget([],"Yi").kind==="missing"],
 ["windows",()=>inputPlan({platform:"windows",action:"type",capabilities:["native_unicode","background_text"],isolated:true}).join()==="background_text,native_unicode"],
 ["android",()=>inputPlan({platform:"android",action:"type",capabilities:["ime","native_keys"]}).join()==="ime,native_keys"],
 ["desktop background",()=>inputPlan({platform:"windows",action:"tap",capabilities:["native_click","background_click"]}).join()==="background_click"],
 ["capability absence",()=>inputPlan({platform:"android",action:"gesture",capabilities:[]}).length===0],
 ["verified",()=>classifyEffect({verified:true})==="verified"],
 ["uncertain send",()=>classifyEffect({committed:true,delivered:true,verified:false})==="reconcile"],
 ["no effect",()=>classifyEffect({delivered:true,changed:false})==="no_effect"],
 ["failure",()=>classifyEffect({delivered:false})==="delivery_failed"],
 ["unverified",()=>classifyEffect({delivered:true})==="unverified"],
 ["scroll",()=>nextScroll({target:{kind:"scroll"},fingerprint:"a"})==="scroll"],
 ["scroll cycle",()=>nextScroll({seen:["a"],fingerprint:"a"})==="inspect_boundary"],
 ["scroll boundary",()=>nextScroll({atEnd:true})==="inspect_boundary"],
 ["scroll found",()=>nextScroll({target:{kind:"visible"}})==="act"],
 ["batch",()=>batchPlan([{id:1},{id:2,changesLayout:true},{id:3,externalEffect:true},{id:4}]).map(x=>x.length).join()==="2,1,1"]
 ];return cases.map(([name,check])=>({name,pass:check()}));
}
const results=runTests(api); console.log(JSON.stringify(results,null,2)); if(results.some(r=>!r.pass)) process.exitCode=1;
