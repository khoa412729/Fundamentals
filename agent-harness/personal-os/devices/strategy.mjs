function selectTarget(nodes, query) {
 const norm=s=>String(s??"").normalize("NFKC").trim().toLowerCase();
 const q=norm(query); if(!q)return {kind:"missing"};
 const matches=nodes.filter(n=>[n.text,n.label,n.resourceId].some(v=>norm(v)===q));
 const visible=matches.filter(n=>!n.hidden&&!n.offscreen);
 if(visible.length===1)return {kind:"visible",target:visible[0]};
 if(visible.length>1)return {kind:"ambiguous",matches:visible};
 if(matches.some(n=>n.offscreen))return {kind:"scroll"};
 return {kind:matches.length?"hidden":"missing"};
}

function inputPlan({platform,action,capabilities=[],isolated=false,foreground=false}){
 const native=isolated||foreground;
 const windows={type:["uia_value","background_text",...(native?["native_unicode","clipboard"]:[])],tap:["uia_invoke","background_click",...(native?["native_click"]:[])],double_click:["uia_invoke","background_double_click",...(native?["native_double_click"]:[])],context:["uia_context","background_context",...(native?["native_right_click","native_key"]:[])],scroll:["uia_scroll","background_scroll",...(native?["native_scroll"]:[])],key:["background_key",...(native?["native_key"]:[])],drag:["uia_drag","background_drag",...(native?["native_drag"]:[])],gesture:["native_gesture"],zoom:["uia_zoom",...(native?["native_zoom","native_gesture"]:[])]};
 const android={type:["accessibility_text","ime","clipboard","native_keys"],tap:["accessibility_click","touch"],double_click:["touch_double_tap"],context:["accessibility_long_click","touch_long_press"],scroll:["touch_scroll","accessibility_scroll"],key:["native_keys","ime_key"],drag:["touch_drag"],gesture:["touch_gesture"],zoom:["touch_pinch","accessibility_zoom"]};
 return ((platform==="windows"?windows:platform==="android"?android:{})[action]??[]).filter(x=>capabilities.includes(x));
}

function classifyEffect({delivered,verified,changed,committed=false}) {
 if(verified===true)return "verified";
 if(committed)return "reconcile";
 if(delivered===false)return "delivery_failed";
 if(changed===false)return "no_effect";
 return "unverified";
}

function nextScroll({target,seen=[],fingerprint,atEnd=false}) {
 if(target?.kind==="visible")return "act";
 if(target?.kind==="ambiguous"||target?.kind==="hidden")return "inspect";
 if(atEnd||fingerprint!=null&&seen.includes(fingerprint))return "inspect_boundary";
 return "scroll";
}

function batchPlan(actions) {
 const groups=[]; let group=[];
 for(const a of actions){group.push(a);if(a.changesLayout||a.externalEffect||a.needsObservation){groups.push(group);group=[];}}
 if(group.length)groups.push(group);return groups;
}
function adapterActions({adapter,intent,available=[],fixture=false}){
 const catalog={
  "zenny-child":{
   tap:[["app_invoke","semantic"],["app_native_click","pointer"]],
   navigate:[["navigate_uia","semantic"],["navigate","adaptive"]],
   scroll:[["app_scroll","semantic"]],
   type:[["app_set_value","semantic"],["app_native_append","keyboard"]],
  },
  "poco-ui":{
   tap:[["click","semantic"],["tap_xy","touch"]],
   context:[["long_click","semantic"],["long_xy","touch"]],
   scroll:[["scroll_forward","semantic"],["scroll_backward","semantic"],["swipe_xy","touch"]],
   swipe:[["swipe_xy","touch"]],
   type:[["set_text","semantic"]],
  },
  "poco-fixture":{
   tap:[["tap","touch"]],
   context:[["long_press","touch"]],
   scroll:[["scroll","touch"],["swipe","touch"]],
   swipe:[["swipe","touch"]],
   zoom:[["pinch","two_pointer"]]
  }
 };
 return (catalog[adapter]?.[intent]??[]).filter(([op])=>available.includes(op)).map(([op,mechanism])=>({op,mechanism,scope:adapter==="poco-fixture"?"fixture":"current_adapter",fixtureContext:adapter==="poco-fixture"?fixture:undefined}));
}
export {selectTarget,inputPlan,classifyEffect,nextScroll,batchPlan,adapterActions};
