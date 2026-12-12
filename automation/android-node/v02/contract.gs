// Offline candidate functions. Not installed in ACC. Invoke only under the existing worker lock.
const ANDROID_REQ='JOB_ANDROID_HEALTH',ANDROID_REC='ANDROID_HEALTH_RECEIPT',ANDROID_SCOPE='ANDROID_PRIVATE_STATE_HEALTH';
const ANDROID_BASE=['1.1.3',17,'3eef0dee45dd4b98ec7a44157e8594730fb593f7'];
function androidNeed_(v){if(!v)throw Error('ANDROID_ADMISSION_REJECTED');}
function androidKeys_(o,k){return !!o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===k.slice().sort().join('|');}
function androidHex_(a){return a.map(x=>((x+256)%256).toString(16).padStart(2,'0')).join('');}
function androidMac_(k,kind,p){androidNeed_(/^[a-f0-9]{64}$/.test(k||''));return androidHex_(Utilities.computeHmacSha256Signature('acc-android-v02:'+kind+':'+p,k,Utilities.Charset.UTF_8));}
function androidEq_(a,b){if(typeof a!=='string'||typeof b!=='string'||a.length!==b.length)return false;let n=0;for(let i=0;i<a.length;i++)n|=a.charCodeAt(i)^b.charCodeAt(i);return n===0;}
function androidDigest_(p){return androidHex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,p,Utilities.Charset.UTF_8));}
function androidSign_(k,kind,obj){const payload=JSON.stringify(obj);return {payload,mac:androidMac_(k,kind,payload)};}
function androidDecode_(k,kind,e){androidNeed_(androidKeys_(e,['payload','mac'])&&typeof e.payload==='string'&&e.payload.length<=4096&&androidEq_(e.mac,androidMac_(k,kind,e.payload)));return JSON.parse(e.payload);}
function androidTime_(s){androidNeed_(typeof s==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s);return Date.parse(s);}
function androidGrant_(g){androidNeed_(androidKeys_(g,['id','key'])&&/^ANDROID-REQ-[a-f0-9]{32}$/.test(g.id)&&/^[a-f0-9]{64}$/.test(g.key));}
function androidTicket_(g,e,now){
 androidGrant_(g);const t=androidDecode_(g.key,'ticket',e);
 androidNeed_(androidKeys_(t,['id','target','scope','version','revision','sourceBlob','issuedAt','expiresAt'])&&t.id===g.id&&t.target==='ANDROID'&&t.scope===ANDROID_SCOPE&&JSON.stringify([t.version,t.revision,t.sourceBlob])===JSON.stringify(ANDROID_BASE));
 const a=androidTime_(t.issuedAt),b=androidTime_(t.expiresAt),c=androidTime_(now);androidNeed_(b-a===900000&&a<=c&&c<b);return t;
}
function androidTransition_(row,rows,now,g){
 try{
  androidGrant_(g);androidTime_(now);
  androidNeed_(Array.isArray(row)&&row.length===7&&row[2]==='PENDING'&&row[3]===''&&row[4]===''&&row[5]==='');
  androidNeed_(rows.filter(r=>r[0]===row[0]).length===1);
  if(row[1]===ANDROID_REQ){
   androidNeed_(row[0]===g.id&&row[6]==='');
   const t={id:g.id,target:'ANDROID',scope:ANDROID_SCOPE,version:ANDROID_BASE[0],revision:ANDROID_BASE[1],sourceBlob:ANDROID_BASE[2],issuedAt:now,expiresAt:new Date(Date.parse(now)+900000).toISOString()};
   return ['DONE',JSON.stringify(androidSign_(g.key,'ticket',t)),now];
  }
  androidNeed_(row[1]===ANDROID_REC&&row[0]==='ANDROID-REC-'+g.id.slice(12)&&typeof row[6]==='string'&&row[6].length<=8192);
  const p=rows.filter(r=>r[0]===g.id);androidNeed_(p.length===1&&p[0][1]===ANDROID_REQ&&p[0][2]==='DONE'&&p[0][5]===''&&p[0][6]==='');
  const env=JSON.parse(p[0][3]),t=androidTicket_(g,env,now),q=androidDecode_(g.key,'receipt',JSON.parse(row[6]));
  androidNeed_(p[0][4]===t.issuedAt&&androidKeys_(q,['id','target','scope','ticketDigest','finishedAt','integrity'])&&q.id===g.id&&q.target==='ANDROID'&&q.scope===ANDROID_SCOPE&&q.integrity===true&&q.ticketDigest===androidDigest_(env.payload));
  androidNeed_(androidTime_(q.finishedAt)>=androidTime_(t.issuedAt)&&androidTime_(q.finishedAt)<=androidTime_(now));
  return ['DONE',JSON.stringify({status:'ANDROID_RECEIPT_ACCEPTED',id:g.id,target:'ANDROID',ticketDigest:q.ticketDigest,scope:q.scope}),now];
 }catch(e){return ['ERROR','Android admission rejected; no external action',now];}
}
