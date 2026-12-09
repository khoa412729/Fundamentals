import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
import {createCompatibleRuntimeOS,runtimeProfile} from '../../agent-harness/runtime/compat.mjs';
import {assess} from '../reliability/soak-window.mjs';
const root='khoa412729/Fundamentals',rift='khoa412729/Rift-suite',book='1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const need=(ok,msg)=>{if(!ok)throw Error(msg)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),sha=x=>typeof x==='string'&&/^[a-f0-9]{40}$/.test(x);
const blob=s=>createHash('sha1').update('blob '+Buffer.byteLength(s)+'\0').update(s).digest('hex');
const scope=['.github/workflows/suite-yi-lab.yml','yi-lab','laboratory/core','migration/yi-lab-result.json'];
const targets={fund:{repository:root,id:445008838,name:'Apps Script CI',path:'.github/workflows/apps-script-ci.yml'},rift:{repository:rift,id:444998482,name:'Suite Yi Lab QA',path:scope[0]}};
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
const grantShape={authorized:true,origin:'user-turn',mode:'read-only-unified-review',repository:root,workbookId:book,riftRepository:rift};
const exact=(a,b)=>a&&Object.keys(a).length===Object.keys(b).length&&Object.entries(b).every(([k,v])=>a[k]===v);
// Caller is a trusted host responsible for current authorization and connector provenance.
// This verifier cannot grant authority or execute a job; it only projects bounded evidence.
export function reviewUnified(s,ev,r,grant,baseline){
 need(exact(grant,grantShape),'unsupported or missing scoped grant');
 need(s?.classification==='LIVE_READBACK_COUNTER_BASELINE'&&ev?.classification==='LIVE_GITHUB_CONNECTOR_READBACK','evidence class');
 const p=runtimeProfile(r),h=Object.fromEntries(s.health),o=Object.fromEntries(s.ops.filter(x=>x.length));
 need(p.version==='1.0.0'&&r.revision===13&&same(s.release,{version:p.version,revision:r.revision,sourceBlob:p.sourceBlob})&&s.repository===root&&s.workbookId===book,'production profile');
 const src=read('../apps-script/Code-v1.0.gs');need(blob(src)===p.sourceBlob,'source pin');
 const os=createCompatibleRuntimeOS(r);
 need(os.route('đọc ci rift suite')?.command==='GH_READ_RIFT'&&os.route('chạy ci xuyên repository')?.kind==='DENIED','OS route boundary');
 need(Array.isArray(s.monitor)&&s.monitor.length>=3&&s.monitor.length<=1001&&Array.isArray(s.archive)&&s.archive.length>=1&&s.archive.length<=101,'bounded snapshot');
 // Reuse exact deployed validator, not a second monitor engine. Run only pinned trusted source.
 const ctx=vm.createContext({Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,x)=>Array.from(createHash('sha256').update(x).digest(),b=>b>127?b-256:b)},console});
 vm.runInContext(src,ctx);ctx.s=s;ctx.now=o['Last worker UTC'];
 const ledger=JSON.parse(vm.runInContext('(()=>{monAssert_(JSON.stringify(s.monitor[0])===JSON.stringify(MON_HEADERS)&&JSON.stringify(s.archive[0])===JSON.stringify(REL_HEADER));let seed=relEmpty_(),previous="",all=[];for(const row of s.archive.slice(1)){monAssert_(row[1]===previous);const chunk=relDecode_(row,now);monAssert_(JSON.stringify(chunk.before)===JSON.stringify(seed));seed=chunk.after;previous=row[3];all.push(...chunk.rows)}const active=s.monitor.slice(1),full=monValidate_([...all,...active],now),tail=monValidate_(active,now,seed.total?seed:null);monAssert_(full.reserved===tail.reserved&&JSON.stringify(Array.from(full.last))===JSON.stringify(Array.from(tail.last)));return JSON.stringify({archived:all.length,active:active.length,chunks:s.archive.length-1,reserved:full.reserved,latest:MON_TARGETS.map(k=>active.filter(row=>row[1]===k).slice(-1)[0])})})()',ctx));
 need(ledger.active===Number(h['Active monitor rows'])&&ledger.chunks===Number(h['Archived chunks'])&&ledger.archived===Number(h['Archived attempts'])&&ledger.reserved===Number(h['Reserved GETs UTC day']),'dashboard/ledger mismatch');
 const soak=assess(baseline,s);
 const observations=ledger.latest.map((row,i)=>{
  const key=i===0?'fund':'rift',t=targets[key],g=ev.github[key],q=JSON.parse(row[5]),v=q.observation;
  need(row[1]===key&&row[4]==='VERIFIED'&&v&&v.repository===t.repository&&v.workflowId===t.id&&exact(v,g.run),'exact selected run mismatch');
  need(exact(g.workflow,{id:t.id,name:t.name,path:t.path,state:'active'}),'workflow scope mismatch');
  const ageMs=Date.parse(h['Worker observed UTC'])-Date.parse(q.finishedUtc);
  need(ageMs>=0&&ageMs<=40*60000&&q.outcome==='SUCCESS'&&v.status==='completed'&&v.conclusion==='success','unhealthy or stale receipt');
  return {target:key,workflow:t.name,runId:v.runId,runHead:v.headSha,attemptId:row[0],observedUtc:q.finishedUtc,ci:'SUCCESS'};
 });
 const sc=ev.riftScope,d=sc.debtSource,ri=observations[1];
 need(sc.repository===rift&&sha(sc.head)&&sc.runHead===ri.runHead&&d.path==='yi-lab/quality/debt.json'&&blob(d.text)===d.blob,'Rift source pin');
 for(const side of [sc.runPins,sc.headPins])need(Object.keys(side).length===scope.length&&scope.every(k=>sha(side[k]?.sha)&&side[k].type===(k==='yi-lab'||k==='laboratory/core'?'tree':'blob')),'scope pins');
 const drift=scope.filter(k=>!same(sc.runPins[k],sc.headPins[k]));
 const domain=JSON.parse(d.text);
 need(domain.status==='blocked'&&Array.isArray(domain.entries),'unexpected domain gate; require owner review');
 const blockers=domain.entries.filter(x=>x.status!=='resolved').map(x=>({id:x.id,status:x.status}));
 need(exact(ev.hostEffects,{sheetsWrites:0,dispatches:0,runtimeWrites:0,additionalWorkerGets:0}),'unexpected effects');
 return {classification:'READ_ONLY_UNIFIED_REVIEW',observedUtc:h['Worker observed UTC'],runtime:p.version,observations,ledger:{active:ledger.active,archived:ledger.archived,reservedGets:ledger.reserved},rift:{head:sc.head,scope:'Yi Lab QA only',scopePinMatch:drift.length===0,drift,domainGate:'BLOCKED',blockers,releaseAuthorized:false},soak,decision:drift.length?'REVIEW_SCOPE_DRIFT':'OBSERVATION_VERIFIED_DOMAIN_RELEASE_BLOCKED',newRuntimeEngine:false,productionPromotion:false};
}
