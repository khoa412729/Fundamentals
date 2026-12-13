import * as api from './strategy.mjs';
function runTests(api) {
 const {selectTarget,inputPlan,classifyEffect,nextScroll,batchPlan,adapterActions}=api;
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
,
 ["explicit foreground",()=>JSON.stringify(inputPlan({"platform":"windows","action":"tap","foreground":true,"capabilities":["native_click"]}))===JSON.stringify(["native_click"])],
 ["Windows drag",()=>JSON.stringify(inputPlan({"platform":"windows","action":"drag","isolated":true,"capabilities":["native_drag"]}))===JSON.stringify(["native_drag"])],
 ["background drag",()=>JSON.stringify(inputPlan({"platform":"windows","action":"drag","capabilities":["background_drag","native_drag"]}))===JSON.stringify(["background_drag"])],
 ["Windows double click",()=>JSON.stringify(inputPlan({"platform":"windows","action":"double_click","foreground":true,"capabilities":["native_double_click"]}))===JSON.stringify(["native_double_click"])],
 ["Windows context",()=>JSON.stringify(inputPlan({"platform":"windows","action":"context","isolated":true,"capabilities":["native_right_click","native_key"]}))===JSON.stringify(["native_right_click","native_key"])],
 ["Windows zoom",()=>JSON.stringify(inputPlan({"platform":"windows","action":"zoom","foreground":true,"capabilities":["native_zoom"]}))===JSON.stringify(["native_zoom"])],
 ["Android long press",()=>JSON.stringify(inputPlan({"platform":"android","action":"context","capabilities":["touch_long_press"]}))===JSON.stringify(["touch_long_press"])],
 ["Android double tap",()=>JSON.stringify(inputPlan({"platform":"android","action":"double_click","capabilities":["touch_double_tap"]}))===JSON.stringify(["touch_double_tap"])],
 ["Android drag",()=>JSON.stringify(inputPlan({"platform":"android","action":"drag","capabilities":["touch_drag"]}))===JSON.stringify(["touch_drag"])],
 ["Android pinch",()=>JSON.stringify(inputPlan({"platform":"android","action":"zoom","capabilities":["touch_pinch"]}))===JSON.stringify(["touch_pinch"])],
 ["Android key",()=>JSON.stringify(inputPlan({"platform":"android","action":"key","capabilities":["ime_key","native_keys"]}))===JSON.stringify(["native_keys","ime_key"])],
 ["unknown platform",()=>JSON.stringify(inputPlan({"platform":"other","action":"tap","capabilities":["uia_invoke"]}))===JSON.stringify([])]
,
 ["Zenny semantic and pointer remain distinct",()=>JSON.stringify(adapterActions({"adapter":"zenny-child","intent":"tap","available":["app_invoke","app_native_click"]}).map(x=>x.op))===JSON.stringify(["app_invoke","app_native_click"])],
 ["Zenny adaptive navigation isn't native guarantee",()=>JSON.stringify(adapterActions({"adapter":"zenny-child","intent":"navigate","available":["navigate"]}).map(x=>x.op))===JSON.stringify(["navigate"])],
 ["Zenny no invented drag route",()=>JSON.stringify(adapterActions({"adapter":"zenny-child","intent":"drag","available":["app_native_click"]}).map(x=>x.op))===JSON.stringify([])],
 ["POCO generic swipe",()=>JSON.stringify(adapterActions({"adapter":"poco-ui","intent":"swipe","available":["swipe_xy"]}).map(x=>x.op))===JSON.stringify(["swipe_xy"])],
 ["POCO generic pinch not assumed",()=>JSON.stringify(adapterActions({"adapter":"poco-ui","intent":"zoom","available":["pinch","swipe_xy"]}).map(x=>x.op))===JSON.stringify([])],
 ["POCO fixture pinch route",()=>JSON.stringify(adapterActions({"adapter":"poco-fixture","intent":"zoom","available":["pinch"],"fixture":true}).map(x=>x.op))===JSON.stringify(["pinch"])],
 ["POCO semantic scroll routes",()=>JSON.stringify(adapterActions({"adapter":"poco-ui","intent":"scroll","available":["scroll_backward","scroll_forward"]}).map(x=>x.op))===JSON.stringify(["scroll_forward","scroll_backward"])],
 ["POCO unavailable operation",()=>JSON.stringify(adapterActions({"adapter":"poco-ui","intent":"tap","available":[]}).map(x=>x.op))===JSON.stringify([])],
 ["POCO drag not inferred from swipe",()=>JSON.stringify(adapterActions({"adapter":"poco-ui","intent":"drag","available":["swipe_xy"]}).map(x=>x.op))===JSON.stringify([])]
 ];return cases.map(([name,check])=>({name,pass:check()}));
}
const results=runTests(api); console.log(JSON.stringify(results,null,2)); if(results.some(r=>!r.pass)) process.exitCode=1;
