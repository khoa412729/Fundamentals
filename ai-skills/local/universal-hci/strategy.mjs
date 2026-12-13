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

function inputPlan({platform,action,capabilities=[],isolated=false}) {
 const order=platform==="android"?
 ({type:["accessibility_text","ime","clipboard","native_keys"],tap:["accessibility_click","touch"],scroll:["touch_scroll","accessibility_scroll"],gesture:["touch_gesture"]}[action]??[]):
 ({type:["uia_value","background_text",...(isolated?["native_unicode","clipboard"]:[])],tap:["uia_invoke","background_click",...(isolated?["native_click"]:[])],scroll:["uia_scroll","background_scroll",...(isolated?["native_scroll"]:[])],key:["background_key",...(isolated?["native_key"]:[])],gesture:["native_gesture"]}[action]??[]);
 return order.filter(x=>capabilities.includes(x));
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
export {selectTarget,inputPlan,classifyEffect,nextScroll,batchPlan};
