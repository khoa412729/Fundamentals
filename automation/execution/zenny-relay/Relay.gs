// Finite Zenny mailbox, isolated Apps Script project. No Sheets/Drive/trigger access.
// Independent cloud and host keys. Disabled unless owner enrolls one daily ID and expiry.
const ZX_SCOPE='workspace_verify+knowledge_stats';
const ZX_PIN='7354e03fcdeb972693bef3f81389d3539b168ed6';
function zxNeed_(v){if(!v)throw Error('REJECTED');}
function zxKeys_(v,k){return !!v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).sort().join('|')===k.split('|').sort().join('|');}
function zxHex_(v){return v.map(x=>('0'+(x&255).toString(16)).slice(-2)).join('');}
function zxHash_(v){return zxHex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,v,Utilities.Charset.UTF_8));}
function zxMac_(k,kind,p){return zxHex_(Utilities.computeHmacSha256Signature('acc-zenny-relay-v1:'+kind+':'+p,k,Utilities.Charset.UTF_8));}
function zxEq_(a,b){if(typeof a!=='string'||typeof b!=='string'||a.length!==64||b.length!==64)return false;let d=0;for(let i=0;i<64;i++)d|=a.charCodeAt(i)^b.charCodeAt(i);return d===0;}
function zxUtc_(s){zxNeed_(typeof s==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s);return Date.parse(s);}
function zxSign_(k,kind,o){const payload=JSON.stringify(o);return {payload,mac:zxMac_(k,kind,payload)};}
function zxDecode_(k,kind,e){zxNeed_(zxKeys_(e,'payload|mac')&&typeof e.payload==='string'&&e.payload.length<=16000&&zxEq_(e.mac,zxMac_(k,kind,e.payload)));return JSON.parse(e.payload);}
function zxConfig_(p,now){const id=p.getProperty('ZX_ID'),cloud=p.getProperty('ZX_CLOUD_KEY'),host=p.getProperty('ZX_HOST_KEY'),end=zxUtc_(p.getProperty('ZX_EXPIRES'));
 zxNeed_(p.getProperty('ZX_ENABLED')==='ON'&&/^AUTO-V09-\d{8}$/.test(id||'')&&/^[a-f0-9]{64}$/.test(cloud||'')&&/^[a-f0-9]{64}$/.test(host||'')&&cloud!==host&&now<end);
 return {id,cloud,host,end};}
function zxTicket_(c,t,now){zxNeed_(zxKeys_(t,'id|scope|sourceBlob|receiptDigest|finishedUtc|compressedRow')&&t.id===c.id&&t.scope===ZX_SCOPE&&t.sourceBlob===ZX_PIN&&/^[a-f0-9]{64}$/.test(t.receiptDigest)&&zxUtc_(t.finishedUtc)<=now&&now-zxUtc_(t.finishedUtc)<=36*3600000&&typeof t.compressedRow==='string'&&t.compressedRow.length<=5500&&/^[A-Za-z0-9+\/=]+$/.test(t.compressedRow));}
function zxReceipt_(c,r,t,now){zxNeed_(zxKeys_(r,'id|receiptDigest|ticketDigest|jobs|finishedUtc')&&r.id===c.id&&r.receiptDigest===t.receiptDigest&&r.ticketDigest===zxHash_(JSON.stringify(t))&&zxUtc_(r.finishedUtc)>=zxUtc_(t.finishedUtc)&&zxUtc_(r.finishedUtc)<=now&&Array.isArray(r.jobs)&&r.jobs.length===2&&r.jobs.every((j,i)=>zxKeys_(j,'task|jobId|sha256')&&j.task===['workspace_verify','knowledge_stats'][i]&&/^[a-f0-9]{32}$/.test(j.jobId)&&/^[a-f0-9]{64}$/.test(j.sha256))&&r.jobs[0].jobId!==r.jobs[1].jobId);}
function zxState_(p,c){const raw=p.getProperty('ZX_STATE');if(!raw)return {id:c.id,ticket:null,receipt:null,accepted:false,publishedUtc:null};const s=JSON.parse(raw);zxNeed_(zxKeys_(s,'id|ticket|receipt|accepted|publishedUtc')&&s.id===c.id&&typeof s.accepted==='boolean'&&(!s.accepted||s.receipt));return s;}
function zxStore_(p,s){const raw=JSON.stringify(s);zxNeed_(Utilities.newBlob(raw).getBytes().length<=8000);p.setProperty('ZX_STATE',raw);zxNeed_(p.getProperty('ZX_STATE')===raw);}
function zxHandle_(p,role,e,now){
 const c=zxConfig_(p,now);zxNeed_(['cloud','host'].includes(role));const key=c[role],q=zxDecode_(key,role+'-req',e);
 zxNeed_(q.id===c.id&&Number.isSafeInteger(q.ts)&&Math.abs(q.ts-Math.floor(now/1000))<=120&&/^[a-f0-9]{32}$/.test(q.nonce||''));
 const s=zxState_(p,c),reply=(status,extra={})=>zxSign_(key,role+'-res',{id:c.id,nonce:q.nonce,status,...extra});
 if(s.ticket)zxTicket_(c,s.ticket,now);if(s.receipt)zxReceipt_(c,s.receipt,s.ticket,now);
 if(role==='cloud'&&q.action==='publish'&&zxKeys_(q,'id|ts|nonce|action|ticket')){
  zxTicket_(c,q.ticket,now);
  if(s.ticket)zxNeed_(JSON.stringify(s.ticket)===JSON.stringify(q.ticket));else{s.ticket=q.ticket;}s.publishedUtc=new Date(now).toISOString();zxStore_(p,s);
  return reply('PUBLISHED',{receipt:s.receipt,accepted:s.accepted});
 }
 if(role==='host'&&q.action==='poll'&&zxKeys_(q,'id|ts|nonce|action')){
  if(!s.ticket||(!s.receipt&&now-zxUtc_(s.publishedUtc)>360000))return reply('WAITING');
  return reply(s.accepted?'ACCEPTED':s.receipt?'RECORDED':'READY',{ticket:s.ticket,receipt:s.receipt,publishedUtc:s.publishedUtc});
 }
 if(role==='host'&&q.action==='ack'&&zxKeys_(q,'id|ts|nonce|action|receipt')){
  zxNeed_(s.ticket);zxReceipt_(c,q.receipt,s.ticket,now);
  if(s.receipt)zxNeed_(JSON.stringify(s.receipt)===JSON.stringify(q.receipt));else{s.receipt=q.receipt;zxStore_(p,s);}
  return reply(s.accepted?'ACCEPTED':'RECORDED',{receiptDigest:zxHash_(JSON.stringify(s.receipt))});
 }
 if(role==='cloud'&&q.action==='accept'&&zxKeys_(q,'id|ts|nonce|action|receiptDigest')){
  zxNeed_(s.receipt&&q.receiptDigest===zxHash_(JSON.stringify(s.receipt)));if(!s.accepted){s.accepted=true;zxStore_(p,s);}return reply('ACCEPTED',{receiptDigest:q.receiptDigest});
 }
 throw Error('REJECTED');
}
function doPost(e){const out=x=>ContentService.createTextOutput(JSON.stringify(x)).setMimeType(ContentService.MimeType.JSON);
 try{const raw=e&&e.postData&&e.postData.contents;zxNeed_(typeof raw==='string'&&raw.length<=18000);const q=JSON.parse(raw);zxNeed_(zxKeys_(q,'role|envelope'));const l=LockService.getScriptLock();if(!l.tryLock(1000))return out({status:'BUSY'});try{return out(zxHandle_(PropertiesService.getScriptProperties(),q.role,q.envelope,Date.now()));}finally{l.releaseLock();}}catch{return out({status:'DENIED'});}
}
