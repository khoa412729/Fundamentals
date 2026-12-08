function reconcileReceipt(runtimeAdapter,intent,grant,submission,rows,ops){
 const need=(ok,m)=>{if(!ok)throw Error(m)},utc=x=>typeof x==="string"&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString()===x;
 need(submission&&submission.kind==="SUBMITTED_READBACK"&&submission.intentBlob==="cda5bd0102d6e245e3653ab3fcebcdf648d04021"&&submission.adapterBlob==="cda1900db4c25f5917cb170e08f99c8a0ccbe7a2"&&submission.workbook===intent.workbook&&submission.goal===intent.goal&&utc(submission.submittedUtc)&&Array.isArray(submission.rows)&&submission.rows.length===intent.commands.length,"submission evidence scope");
 for(let i=0;i<intent.commands.length;i++){const x=submission.rows[i],c=intent.commands[i];need(x.id===c.id&&x.command===c.command&&x.status==="PENDING"&&Number.isInteger(x.row)&&x.row>=2,"submission row mismatch")}
 const result=runtimeAdapter().observe(intent,grant,rows);
 if(result.status==="RECONCILE")return result;
 for(let i=0;i<result.receipts.length;i++){const r=result.receipts[i];need(r.row===submission.rows[i].row,"row moved after submission");if(r.processedUtc)need(Date.parse(r.processedUtc)>=Date.parse(submission.submittedUtc),"terminal receipt predates submission");}
 if(result.status!=="VERIFIED")return result;
 need(ops?.[1]?.[1]==="RUN"&&ops?.[3]?.[0]==="Last worker UTC"&&utc(ops[3][1])&&ops?.[4]?.[0]==="Last worker status"&&ops[4][1]==="OK"&&ops?.[6]?.[0]==="Deferred row errors"&&String(ops[6][1])==="0"&&result.receipts.every(r=>Date.parse(ops[3][1])>=Date.parse(r.processedUtc)),"worker observation does not corroborate receipt");
 return {...result,workerUtc:ops[3][1],submittedUtc:submission.submittedUtc,elapsedSeconds:result.receipts.map(r=>(Date.parse(r.processedUtc)-Date.parse(submission.submittedUtc))/1000)};
}
export {reconcileReceipt};
