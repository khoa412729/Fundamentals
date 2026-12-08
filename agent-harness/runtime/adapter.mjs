function runtimeAdapter(){
 const repo="khoa412729/Fundamentals",workbook="1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ",version="0.6.0",releaseBlob="fb97878fe4f2b636df6ac7d908ef2bbd128d36ca";
 const header=["ID","Command","Status","Result","Processed UTC","Not Before UTC","Checkpoint JSON"];
 const commands=["WF_SYSTEM_CHECK","WF_DATA_REVIEW"];
 const need=(x,m)=>{if(!x)throw Error(m)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),blank=x=>x===""||x===null||x===undefined;
 const utc=x=>typeof x==="string"&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString()===x;
 const normalize=r=>Array.from({length:7},(_,i)=>r[i]??"");
 function route(text){const key=String(text).normalize("NFC").trim().toLowerCase();const map={"chạy kiểm tra acc":"WF_SYSTEM_CHECK","chạy rà soát dữ liệu mẫu acc":"WF_DATA_REVIEW","run acc system check":"WF_SYSTEM_CHECK","run acc sample data review":"WF_DATA_REVIEW"};return Object.hasOwn(map,key)?{kind:"RUNTIME",executor:"apps-script",command:map[key],workbook}:null;}
 function validate(intent,grant){
   need(intent&&Object.keys(intent).sort().join(",")==="baseline,commands,goal,releaseBlob,repo,workbook"&&intent.repo===repo&&intent.workbook===workbook&&intent.releaseBlob===releaseBlob&&/^[0-9a-f]{40}$/.test(intent.baseline)&&/^[a-z0-9-]{1,64}$/.test(intent.goal),"intent scope");
   need(Array.isArray(intent.commands)&&intent.commands.length>0&&intent.commands.length<=2&&new Set(intent.commands.map(x=>x.id)).size===intent.commands.length&&intent.commands.every(x=>Object.keys(x).sort().join(",")==="command,id"&&/^V31-[A-Z0-9-]{1,70}$/.test(x.id)&&commands.includes(x.command)),"command scope");
   need(grant&&Object.keys(grant).sort().join(",")==="authorized,goal,mode,origin,repo,workbook"&&grant.authorized===true&&grant.origin==="user-turn"&&grant.mode==="acc-submit-bounded"&&grant.goal===intent.goal&&grant.repo===repo&&grant.workbook===workbook,"fresh scope");
 }
 function scan(rows){need(Array.isArray(rows)&&rows.length>=1&&rows.length<=1000&&same(rows[0],header),"queue schema/cap");need(rows.slice(1).every(r=>Array.isArray(r)&&r.length<=7&&!r.some(x=>typeof x==="string"&&x.startsWith("="))&&["DONE","ERROR","PENDING"].includes(r[2])&&typeof r[0]==="string"&&r[0].length>0),"queue row/schema/formula");return rows.slice(1).map((r,i)=>({row:i+2,values:normalize(r)}));}
 function matches(intent,rows){const all=scan(rows);return intent.commands.map(x=>{const m=all.filter(r=>r.values[0]===x.id);need(m.length<=1,"duplicate intent ID");if(m.length)need(m[0].values[1]===x.command,"command mismatch");return m[0]??null;});}
 function preflight(intent,grant,ctx){
   validate(intent,grant);need(ctx&&ctx.workbook===workbook&&ctx.sheetId===0&&ctx.gridRows===1000&&ctx.releaseBlob===releaseBlob&&ctx.releaseVersion===version,"live target mismatch");
   const found=matches(intent,ctx.rows);
   if(found.some(Boolean)){need(found.every(Boolean),"partial submission; reconcile");return {kind:"OBSERVE",rows:found.map(x=>x.row)};}
   need(ctx.ops?.[1]?.[0]==="Worker mode"&&ctx.ops[1][1]==="RUN"&&ctx.ops?.[3]?.[0]==="Last worker UTC"&&utc(ctx.ops[3][1])&&ctx.ops?.[4]?.[0]==="Last worker status"&&ctx.ops[4][1]==="OK"&&ctx.ops?.[6]?.[0]==="Deferred row errors"&&String(ctx.ops[6][1])==="0","worker not ready");
   need(ctx.rows.slice(1).every(r=>r[2]!=="PENDING"),"queue not drained");
   need(ctx.rows.length+intent.commands.length<=ctx.gridRows,"queue full");
   need(ctx.targetStart===ctx.rows.length+1&&Array.isArray(ctx.target)&&ctx.target.length===intent.commands.length&&ctx.target.every(r=>r.length===7&&r.every(c=>!c.userEnteredValue&&!c.dataValidation&&!c.chipRuns?.length)),"target not empty or constrained");
   const values=intent.commands.map(c=>({values:[c.id,c.command,"PENDING"].map(stringValue=>({userEnteredValue:{stringValue}}))}));
   return {kind:"SUBMIT",startRow:ctx.targetStart,requests:[{updateCells:{range:{sheetId:0,startRowIndex:ctx.targetStart-1,endRowIndex:ctx.targetStart-1+values.length,startColumnIndex:0,endColumnIndex:3},rows:values,fields:"userEnteredValue"}}]};
 }
 function verifyOutput(command,row){
   const [id,actual,status,result,at,schedule,checkpoint]=row;
   need(actual===command&&blank(schedule)&&blank(checkpoint),"unexpected worker fields");
   if(status==="PENDING"){need(blank(result)&&blank(at),"pending has output");return {status:"WAITING_EXTERNAL",id};}
   need(utc(at),"invalid processing timestamp");
   if(status==="ERROR")return {status:"BLOCKED",id,processedUtc:at};
   need(status==="DONE"&&typeof result==="string"&&result.length<=40000,"terminal schema");
   const x=JSON.parse(result);need(x.workflow===command&&x.runtimeVersion===version&&x.outcome==="COMPLETED"&&x.counts?.done===3&&x.counts.blocked===0&&x.counts.error===0&&x.counts.skipped===0&&Array.isArray(x.steps)&&x.steps.length===3&&x.steps.every(s=>s.status==="DONE"),"workflow gate");
   if(command==="WF_SYSTEM_CHECK"){
     need(same(x.steps.map(s=>[s.id,s.command,s.depends,s.gate]),[["version","VERSION",[],"version"],["ping","PING",["version"],"pong"],["health","SYSTEM_HEALTH",["ping"],"healthy"]]),"system steps");
     need(x.steps[0].result===version&&x.steps[1].result==="PONG"&&x.steps[2].result?.runtimeVersion===version&&x.steps[2].result.workerTriggers===1&&x.steps[2].result.maxBatch===20,"system evidence");
   }else{
     need(same(x.steps.map(s=>[s.id,s.command,s.depends]),[["profile","DATA_PROFILE",[]],["validate","DATA_VALIDATE",["profile"]],["summary","DATA_SUMMARY",["validate"]]]),"data steps");
     const [p,v,s]=x.steps.map(t=>t.result);
     need([p,v,s].every(t=>t?.sheet==="Data"&&t.activeRows===4&&t.columns===4)&&v.valid===false&&v.issues?.missingCells===1&&Object.entries(v.issues).every(([k,n])=>k==="missingCells"||n===0),"sample data finding");
     const n=s.numeric?.find(t=>t.column===3);need(n&&n.count===4&&n.min===10&&n.max===40&&n.mean===25,"sample aggregate");
   }
   return {status:"VERIFIED",id,processedUtc:at,result:x};
 }
 function observe(intent,grant,rows){validate(intent,grant);const found=matches(intent,rows);if(!found.every(Boolean))return {status:"RECONCILE",missing:intent.commands.filter((_,i)=>!found[i]).map(x=>x.id)};const receipts=found.map((x,i)=>({row:x.row,...verifyOutput(intent.commands[i].command,x.values)}));return {status:receipts.every(x=>x.status==="VERIFIED")?"VERIFIED":receipts.some(x=>x.status==="BLOCKED")?"BLOCKED":"WAITING_EXTERNAL",receipts};}
 return {route,validate,preflight,observe};
}
export {runtimeAdapter};
