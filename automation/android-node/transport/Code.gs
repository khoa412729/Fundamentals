// Isolated one-shot Android transport pilot. Deploy in a NEW standalone Apps Script project.
const PREFIX='android-pilot-v1:';
function pilotHex_(bytes){return bytes.map(x=>((x+256)%256).toString(16).padStart(2,'0')).join('');}
function pilotMac_(key,kind,payload){return pilotHex_(Utilities.computeHmacSha256Signature(PREFIX+kind+':'+payload,key,Utilities.Charset.UTF_8));}
function pilotEqual_(a,b){if(typeof a!=='string'||typeof b!=='string'||a.length!==b.length)return false;let n=0;for(let i=0;i<a.length;i++)n|=a.charCodeAt(i)^b.charCodeAt(i);return n===0;}
function pilotKeys_(o,k){return o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===k.slice().sort().join('|');}
function pilotJson_(obj){return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);}
function pilotSigned_(key,obj){const payload=JSON.stringify(obj);return pilotJson_({payload,mac:pilotMac_(key,'res',payload)});}
function pilotKey_(p){const k=p.getProperty('PILOT_KEY');if(!/^[0-9a-f]{64}$/.test(k||''))throw new Error('PILOT_KEY missing or invalid');return k;}
function initializePilot(){
 const lock=LockService.getScriptLock();lock.waitLock(5000);
 try{
  const p=PropertiesService.getScriptProperties();pilotKey_(p);
  if(p.getProperty('PILOT_STATE'))throw new Error('Pilot already initialized; do not reset');
  const now=Math.floor(Date.now()/1000);
  p.setProperty('PILOT_STATE',JSON.stringify({id:Utilities.getUuid(),expires:now+1800,receipt:null}));
  return 'PILOT_READY_30_MINUTES';
 }finally{lock.releaseLock();}
}
function doPost(e){
 const denied=()=>pilotJson_({status:'DENIED'});
 try{
  const raw=e&&e.postData&&e.postData.contents;
  if(typeof raw!=='string'||raw.length>4096)return denied();
  const env=JSON.parse(raw);
  if(!pilotKeys_(env,['payload','mac'])||typeof env.payload!=='string'||env.payload.length>2048||typeof env.mac!=='string'||!(/^[0-9a-f]{64}$/).test(env.mac))return denied();
  const p=PropertiesService.getScriptProperties(),key=pilotKey_(p);
  if(!pilotEqual_(env.mac,pilotMac_(key,'req',env.payload)))return denied();
  const q=JSON.parse(env.payload);
  const now=Math.floor(Date.now()/1000);
  if(!q||!Number.isInteger(q.ts)||Math.abs(q.ts-now)>120||!(/^[0-9a-f]{32}$/).test(q.nonce||''))return denied();
  const lock=LockService.getScriptLock();if(!lock.tryLock(5000))return denied();
  try{
   const state=JSON.parse(p.getProperty('PILOT_STATE')||'null');
   if(!state||now>state.expires)return denied();
   const respond=(status,extra)=>pilotSigned_(key,{status,nonce:q.nonce,...extra});
   if(q.action==='poll'&&pilotKeys_(q,['action','ts','nonce'])){
    return respond(state.receipt?'COMPLETE':'PROBE_ONLY',{id:state.id,expires:state.expires});
   }
   if(q.action!=='ack'||!pilotKeys_(q,['action','ts','nonce','id','result'])||q.id!==state.id)return denied();
   const result=q.result;
   if(!pilotKeys_(result,['node_version','integrity','termux_environment'])||result.node_version!=='0.1'||result.integrity!==true||result.termux_environment!==true)return denied();
   const resultDigest=pilotHex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,JSON.stringify(result),Utilities.Charset.UTF_8));
   if(state.receipt){
    if(state.receipt.digest!==resultDigest)return denied();
    return respond('ALREADY_RECORDED',{id:state.id,digest:resultDigest});
   }
   state.receipt={digest:resultDigest,recordedUtc:new Date().toISOString()};
   p.setProperty('PILOT_STATE',JSON.stringify(state));
   return respond('RECORDED',{id:state.id,digest:resultDigest});
  }finally{lock.releaseLock();}
 }catch(err){return denied();}
}
function pilotStatus(){
 const p=PropertiesService.getScriptProperties(),s=JSON.parse(p.getProperty('PILOT_STATE')||'null');
 console.log(JSON.stringify(s?{id:s.id,expires:s.expires,receipt:s.receipt}:{status:'NOT_INITIALIZED'}));
}
