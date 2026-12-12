// One-job mailbox candidate. No SpreadsheetApp, triggers, or production project access.
const RELAY_PIN='7354e03fcdeb972693bef3f81389d3539b168ed6';
const RELAY_SCOPE='ANDROID_PRIVATE_STATE_HEALTH';
function need_(ok){if(!ok)throw Error('RELAY_REJECTED');}
function keys_(o,k){return !!o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===k.slice().sort().join('|');}
function hex_(a){return a.map(x=>((x+256)%256).toString(16).padStart(2,'0')).join('');}
function sha_(v){return hex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,v,Utilities.Charset.UTF_8));}
function mac_(k,kind,p){return hex_(Utilities.computeHmacSha256Signature('acc-android-v02:'+kind+':'+p,k,Utilities.Charset.UTF_8));}
function eq_(a,b){if(typeof a!=='string'||typeof b!=='string'||a.length!==b.length)return false;let n=0;for(let i=0;i<a.length;i++)n|=a.charCodeAt(i)^b.charCodeAt(i);return n===0;}
function decode_(k,kind,e){need_(keys_(e,['payload','mac'])&&typeof e.payload==='string'&&e.payload.length<=4096&&eq_(e.mac,mac_(k,kind,e.payload)));return JSON.parse(e.payload);}
function signed_(k,kind,o){const payload=JSON.stringify(o);return {payload,mac:mac_(k,kind,payload)};}
function time_(s){need_(typeof s==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s);return Date.parse(s);}
function config_(p){const key=p.getProperty('V02_RELAY_KEY'),id=p.getProperty('V02_RELAY_ID');need_(/^[a-f0-9]{64}$/.test(key||'')&&/^ANDROID-REQ-[a-f0-9]{32}$/.test(id||''));return {key,id};}
function ticket_(c,e){const t=decode_(c.key,'ticket',e);need_(keys_(t,['id','target','scope','version','revision','sourceBlob','issuedAt','expiresAt'])&&t.id===c.id&&t.target==='ANDROID'&&t.scope===RELAY_SCOPE&&t.version==='1.1.4'&&t.revision===18&&t.sourceBlob===RELAY_PIN&&time_(t.expiresAt)-time_(t.issuedAt)===900000);return t;}
function receipt_(c,e,ticket,now){const t=ticket_(c,ticket),q=decode_(c.key,'receipt',e);need_(keys_(q,['id','target','scope','ticketDigest','finishedAt','integrity'])&&q.id===c.id&&q.target==='ANDROID'&&q.scope===RELAY_SCOPE&&q.ticketDigest===sha_(ticket.payload)&&q.integrity===true&&time_(q.finishedAt)>=time_(t.issuedAt)&&time_(q.finishedAt)<time_(t.expiresAt)&&time_(q.finishedAt)<=now);return sha_(e.payload);}
function armAndroidRelay(){
 const l=LockService.getScriptLock();l.waitLock(5000);
 try{const p=PropertiesService.getScriptProperties(),c=config_(p);need_(!p.getProperty('V02_RELAY_STATE'));const ticket=JSON.parse(p.getProperty('V02_RELAY_TICKET')||'null'),t=ticket_(c,ticket),now=Date.now();need_(time_(t.issuedAt)<=now&&now+60000<time_(t.expiresAt));p.setProperty('V02_RELAY_STATE',JSON.stringify({ticket,receipt:null,storedAt:null}));return 'ARMED_ONE_JOB';}finally{l.releaseLock();}
}
function json_(o){return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);}
function doPost(e){
 const denied=()=>json_({status:'DENIED'});
 try{
  const raw=e&&e.postData&&e.postData.contents;need_(typeof raw==='string'&&raw.length<=8192);
  const p=PropertiesService.getScriptProperties(),c=config_(p),q=decode_(c.key,'relay-req',JSON.parse(raw)),received=Date.now();
  need_(q&&q.id===c.id&&Number.isSafeInteger(q.ts)&&Math.abs(q.ts-Math.floor(received/1000))<=120&&/^[a-f0-9]{32}$/.test(q.nonce||''));
  const l=LockService.getScriptLock();if(!l.tryLock(5000))return denied();
  try{
   const now=Date.now();need_(Math.abs(q.ts-Math.floor(now/1000))<=120);
   const s=JSON.parse(p.getProperty('V02_RELAY_STATE')||'null');need_(keys_(s,['ticket','receipt','storedAt']));
   const t=ticket_(c,s.ticket),end=time_(t.expiresAt);need_(now>=time_(t.issuedAt)&&now<end+86400000);
   const answer=(status,x)=>json_(signed_(c.key,'relay-res',{id:c.id,nonce:q.nonce,status,...x}));
   const bind=sha_(s.ticket.payload);
   if(s.receipt){need_(time_(s.storedAt)<end&&time_(s.storedAt)<=now);receipt_(c,s.receipt,s.ticket,time_(s.storedAt));}
   else need_(s.storedAt===null);
   if(q.action==='poll'&&keys_(q,['action','id','ts','nonce'])){
    if(s.receipt)return answer('RELAY_RECORDED',{ticketDigest:bind,receiptDigest:sha_(s.receipt.payload)});
    return now<end?answer('READY',{ticket:s.ticket}):answer('EXPIRED_HOLD',{ticketDigest:bind});
   }
   need_(q.action==='ack'&&keys_(q,['action','id','ts','nonce','receipt']));
   const digest=receipt_(c,q.receipt,s.ticket,now);
   if(s.receipt){need_(s.receipt.payload===q.receipt.payload&&s.receipt.mac===q.receipt.mac);return answer('RELAY_RECORDED',{ticketDigest:bind,receiptDigest:digest});}
   if(now>=end)return answer('EXPIRED_HOLD',{ticketDigest:bind});
   s.receipt=q.receipt;s.storedAt=new Date(now).toISOString();
   p.setProperty('V02_RELAY_STATE',JSON.stringify(s));
   return answer('RELAY_RECORDED',{ticketDigest:bind,receiptDigest:digest});
  }finally{l.releaseLock();}
 }catch(err){return denied();}
}
function androidRelayStatus(){
 const p=PropertiesService.getScriptProperties(),c=config_(p),s=JSON.parse(p.getProperty('V02_RELAY_STATE')||'null');
 if(!s){console.log('NOT_ARMED');return;}
 const t=ticket_(c,s.ticket);if(s.receipt)receipt_(c,s.receipt,s.ticket,time_(s.storedAt));
 // Only fixed diagnostic receipt; never log key, full state or request body.
 console.log(JSON.stringify({id:c.id,expiresAt:t.expiresAt,storedAt:s.storedAt,receipt:s.receipt,accAccepted:false}));
}
