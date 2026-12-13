import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
import {createCompatibleRuntimeOS,runtimeProfile} from '../../agent-harness/runtime/compat.mjs';
import {assess} from '../reliability/soak-window.mjs';
import {createUnifiedCapability} from './lifecycle.mjs';
import {activeRelease} from '../current-release.mjs';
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
const candidateProfile={version:'1.1.2',revision:16,source:'Code-v1.1.2.gs',sourceBlob:'de513b4301c2652f9eba53a80267b6e25dcc15e4',previousVersion:'1.1.1',previousSource:'Code-v1.1.1.gs',previousBlob:'2ea4af7af21802bd538a029eac9ebfda1f9f9121',intent:'promote'};
const isCandidate=r=>r&&Object.entries(candidateProfile).every(([k,v])=>r[k]===v);
// The released source is separate from historical acceptance; never inherit an old soak PASS.
const isCurrent=r=>r&&same(r,activeRelease());
const isNewRelease=r=>isCandidate(r)||isCurrent(r);
function verifyCandidateDeployment(r,d){
 need(isNewRelease(r)&&same(d?.release,r)&&d?.classification==='VERIFIED_DEPLOYMENT_READBACK'&&d.sourceBlob===r.sourceBlob&&d.liveVersion===r.version&&Number.isSafeInteger(d.cdRunId)&&d.cdRunId>0&&d.cdConclusion==='success'&&typeof d.observedUtc==='string'&&Number.isFinite(Date.parse(d.observedUtc))&&new Date(d.observedUtc).toISOString()===d.observedUtc,'candidate deployment not independently verified');
}
function reviewCore(s,ev,r,grant,baseline,accepted=null,deployment=null){
 need(exact(grant,grantShape),'unsupported or missing scoped grant');
 need(s?.classification===(accepted?'LIVE_UNIFIED_RUNTIME_READBACK':'LIVE_READBACK_COUNTER_BASELINE')&&ev?.classification==='LIVE_GITHUB_CONNECTOR_READBACK','evidence class');
 const p=runtimeProfile(r),h=Object.fromEntries(s.health),o=Object.fromEntries(s.ops.filter(x=>x.length));
 need(s.repository===root&&s.workbookId===book,'production target');
 if(accepted){
   if(isNewRelease(r)){verifyCandidateDeployment(r,deployment);need(same(s.release,r)&&s.releaseBlob===blob(deployment.releaseText)&&same(JSON.parse(deployment.releaseText),r)&&Date.parse(deployment.observedUtc)<=Date.parse(h['Worker observed UTC']),'candidate readback pin');}
   else need(p.version==='1.1.1'&&r.revision===15&&same(s.release,r)&&s.releaseBlob===blob(accepted.releaseText),'accepted production profile');
 }
 else need(p.version==='1.0.0'&&r.revision===13&&same(s.release,{version:p.version,revision:r.revision,sourceBlob:p.sourceBlob}),'historical production profile');
 const src=read(accepted?(isNewRelease(r)?'../apps-script/'+r.source:'../apps-script/Code-v1.1.1.gs'):'../apps-script/Code-v1.0.gs');need(blob(src)===p.sourceBlob,'source pin');
 const os=createCompatibleRuntimeOS(r);
 need(os.route('đọc ci rift suite')?.command==='GH_READ_RIFT'&&os.route('chạy ci xuyên repository')?.kind==='DENIED','OS route boundary');
 need(Array.isArray(s.monitor)&&s.monitor.length>=3&&s.monitor.length<=1001&&Array.isArray(s.archive)&&s.archive.length>=1&&s.archive.length<=101,'bounded snapshot');
 // Reuse exact deployed validator, not a second monitor engine. Run only pinned trusted source.
 const ctx=vm.createContext({Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,x)=>Array.from(createHash('sha256').update(x).digest(),b=>b>127?b-256:b)},console});
 vm.runInContext(src,ctx);ctx.s=s;ctx.now=o['Last worker UTC'];
 const ledger=JSON.parse(vm.runInContext('(()=>{monAssert_(JSON.stringify(s.monitor[0])===JSON.stringify(MON_HEADERS)&&JSON.stringify(s.archive[0])===JSON.stringify(REL_HEADER));let seed=relEmpty_(),previous="",all=[];for(const row of s.archive.slice(1)){monAssert_(row[1]===previous);const chunk=relDecode_(row,now);monAssert_(JSON.stringify(chunk.before)===JSON.stringify(seed));seed=chunk.after;previous=row[3];all.push(...chunk.rows)}const active=s.monitor.slice(1),full=monValidate_([...all,...active],now),tail=monValidate_(active,now,seed.total?seed:null);monAssert_(full.reserved===tail.reserved&&JSON.stringify(Array.from(full.last))===JSON.stringify(Array.from(tail.last)));return JSON.stringify({rows:[...all,...active],archived:all.length,active:active.length,chunks:s.archive.length-1,reserved:full.reserved,latest:MON_TARGETS.map(k=>active.filter(row=>row[1]===k).slice(-1)[0])})})()',ctx));
 need(ledger.active===Number(h['Active monitor rows'])&&ledger.chunks===Number(h['Archived chunks'])&&ledger.archived===Number(h['Archived attempts'])&&ledger.reserved===Number(h['Reserved GETs UTC day']),'dashboard/ledger mismatch');
 const soak=accepted?acceptedContinuity(s,ev,r,accepted,ledger,ctx):assess(baseline,s);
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
 return {classification:accepted?'ACCEPTED_BASELINE_UNIFIED_REVIEW':'READ_ONLY_UNIFIED_REVIEW',observedUtc:h['Worker observed UTC'],runtime:p.version,observations,ledger:{active:ledger.active,archived:ledger.archived,reservedGets:ledger.reserved},rift:{head:sc.head,scope:'Yi Lab QA only',scopePinMatch:drift.length===0,drift,domainGate:'BLOCKED',blockers,releaseAuthorized:false},soak,decision:drift.length?'REVIEW_SCOPE_DRIFT':'OBSERVATION_VERIFIED_DOMAIN_RELEASE_BLOCKED',newRuntimeEngine:false,productionPromotion:false};
}

export function reviewUnified(s,ev,r,grant,baseline){return reviewCore(s,ev,r,grant,baseline);}
function acceptedContinuity(s,ev,r,a,ledger,ctx){
 const manifest=JSON.parse(a.releaseText),acceptance=JSON.parse(a.acceptanceText),end=JSON.parse(a.endpointText),prior=JSON.parse(a.priorGithubText);
 need((isNewRelease(r)?manifest.version==='1.1.1'&&manifest.revision===15&&manifest.sourceBlob===candidateProfile.previousBlob:same(manifest,r))&&blob(a.acceptanceText)===s.acceptanceBlob&&acceptance.version==='1.1.1'&&acceptance.revision===15&&acceptance.status==='PASS_ACCEPTED_SCOPE','accepted baseline evidence');
 need(acceptance.scheduledAdmission.status==='PASS_LIVE_AND_REPLAY'&&acceptance.longTerm.status==='PASS_OBSERVED_COUNTER_WINDOW'&&acceptance.finalReplay.conclusion==='success'&&acceptance.finalReplay.run===48549987942&&acceptance.finalReplay.verifiedCommit==='e1f7e8c72f883d79f625d11781a7e9e1bf82f498','acceptance gates');
 need(blob(a.endpointText)===acceptance.longTerm.endpointBlob&&same(end.release,manifest)&&end.repository===root&&end.workbookId===book,'endpoint pin');
 const h=Object.fromEntries(s.health),o=Object.fromEntries(s.ops.filter(x=>x.length)),b=Object.fromEntries(end.health),slot=t=>Math.floor(Date.parse(t)/300000),utc=t=>typeof t==='string'&&Number.isFinite(Date.parse(t))&&new Date(t).toISOString()===t,n=(h,k)=>{need(/^\d+$/.test(h[k])&&Number.isSafeInteger(Number(h[k])),'counter schema');return Number(h[k]);};
 const first=h['Soak first UTC'],last=h['Soak last UTC'],worker=o['Last worker UTC'];
 need(h['Runtime version']===r.version&&utc(first)&&utc(last)&&utc(worker)&&h['Worker observed UTC']===last&&Date.parse(worker)>=Date.parse(last)&&Date.parse(worker)-Date.parse(last)<300000,'observation timestamps');
 need(o['Worker mode']==='RUN'&&o['Last worker status']==='OK'&&o['Deferred row errors']==='0'&&['Monitor mode','Task mode','Reliability mode'].every(k=>o[k]==='ON'),'runtime controls');
 need(h['Exception inbox']==='NONE'&&h['Fundamentals latest']==='SUCCESS'&&h['Rift-suite latest']==='SUCCESS'&&h['Archive status']===o['Reliability status']&&/^ARCHIVE_(READY|VERIFIED_([1-9]|[12]\d|3[0-2]))$/.test(h['Archive status']),'runtime health');
 need(s.queueRows===n(h,'Queue rows')&&s.queueRows<900&&ledger.active<4500&&ledger.chunks<1800&&ledger.reserved<=240,'capacity');
 need(first===b['Soak first UTC']&&Date.parse(last)>=Date.parse(b['Soak last UTC']),'counter reset');
 const cycles=n(h,'Soak observed cycles')-n(b,'Soak observed cycles'),gaps=n(h,'Soak gap count')-n(b,'Soak gap count'),exceptions=n(h,'Soak exception cycles')-n(b,'Soak exception cycles');
 need(cycles>=0&&gaps>=0&&exceptions>=0&&cycles+gaps===slot(last)-slot(b['Soak last UTC'])&&n(h,'Soak observed cycles')+n(h,'Soak gap count')===slot(last)-slot(first)+1,'counter continuity');
 const oldRows=[...end.archive.slice(1).flatMap(x=>JSON.parse(x[2]).rows),...end.monitor.slice(1)];
 need(same(ledger.rows.slice(0,oldRows.length),oldRows)&&same(s.archive.slice(0,end.archive.length),end.archive),'history rewrite');
 need(Array.isArray(s.dailyRows)&&same(s.dailyRows.slice(0,end.dailyRows.length),end.dailyRows)&&same(s.manualRow,end.manualRow),'receipt history rewrite');
 need(new Set(s.dailyRows.map(x=>x[0])).size===s.dailyRows.length,'duplicate scheduled identity');
 need(vm.runInContext('s.dailyRows.every(r=>autoIdentity_(r[0],r[5])&&autoTerminal_(r)==="COMPLETED")',ctx),'scheduled receipt verification');
 need(vm.runInContext('(()=>{const r=s.manualRow,j=openCheckpoint_(r[6]);return r[2]==="DONE"&&j.version==="1.1.1"&&j.cursor===4&&!j.inFlight&&nowIdentity_(r[0],r[5],r[6],now)&&checkpointTraceValid_(j,jobPlan_(j.command,j.version))&&JSON.stringify(jobOutput_(j,r[4]))===JSON.stringify(r.slice(2))})()',ctx),'manual receipt verification');
 const lastDaily=s.dailyRows.at(-1);need(h['Daily task status']===o['Task status']&&o['Task status']===lastDaily[0]+' COMPLETED','daily status');
 const provenance=ev.scopeProvenance;
 need(provenance?.kind==='REUSE_IMMUTABLE_PRIOR_TREE_PINS_AFTER_EXACT_HEAD_RECHECK'&&provenance.priorBlob===blob(a.priorGithubText)&&provenance.currentHead===ev.riftScope.head&&provenance.debtReadbackBlob===ev.riftScope.debtSource.blob&&sha(provenance.currentTree)&&same(ev.riftScope,prior.riftScope),'Rift immutable scope provenance');
 return {status:isNewRelease(r)?'NEW_RELEASE_OBSERVATION_REQUIRED':exceptions===0&&gaps<=12?'ACCEPTED_BASELINE_CONTINUITY':'REVIEW_REQUIRED',acceptedWindow:acceptance.longTerm.status,acceptedElapsedMs:acceptance.longTerm.elapsedMs,acceptedCycles:acceptance.longTerm.cycles,acceptedGaps:acceptance.longTerm.gaps,acceptedExceptions:acceptance.longTerm.exceptionCycles,newCycles:cycles,newGaps:gaps,newExceptionCycles:exceptions,nativeArchiveAudit:h['Archive audit'],scheduledReceipt:lastDaily[0],manualReceipt:s.manualRow[0],scope:'point-in-time full ledger replay; native counters retained'};
}
export function createUnifiedRuntime(release,deployment=null){
 const os=createCompatibleRuntimeOS(release),p=runtimeProfile(release);
 if(isNewRelease(release))verifyCandidateDeployment(release,deployment);else need(p.version==='1.1.1'&&release.revision===15,'accepted runtime required');
 const route=text=>{
  const key=String(text).normalize('NFC').trim().toLowerCase().replace(/[.!?]+$/u,'').replace(/\s+/gu,' ');
  if(['kiểm tra cổng nghiệp vụ rift','check rift domain gate'].includes(key))return {kind:'HOST_NATIVE_READ',id:'rift-yi-strict-gate',domain:'engineering',mode:'read',adapter:'automation/unified-runtime/native_rift_gate.py',repository:'khoa412729/Rift-suite',ref:'61f4dca16caa202c73925f9608a6fe8a0a3ca0e1',requiresFreshGrant:true,requiresPinnedInputs:true,dispatch:false,releaseAuthorized:false};
  if(!['rà soát vận hành hợp nhất','unified operations review'].includes(key))return os.route(text);
  const health=os.route('kiểm tra trạng thái ACC'),riftRead=os.route('đọc ci rift suite');
  need(health?.id==='observe-acc'&&riftRead?.command==='GH_READ_RIFT'&&os.route('chạy ci xuyên repository')?.kind==='DENIED','OS route boundary');
  return {kind:'ROUTE',id:'unified-operations-review',domain:'operations',engine:'existing-os+acc+rift-readback',mode:'read',delegates:[health,riftRead],newTrigger:false,dispatch:false};
 };
 function review(s,ev,grant,accepted){
  need(exact(grant,grantShape),'current scoped grant');
  const result=reviewCore(s,ev,release,grant,null,accepted,deployment);
  const boundary=result.soak.status==='ACCEPTED_BASELINE_CONTINUITY'&&result.rift.scopePinMatch;
  return {...result,route:route('rà soát vận hành hợp nhất'),decision:boundary?'OPERATIONAL_REVIEW_VERIFIED_DOMAIN_RELEASE_BLOCKED':'REVIEW_REQUIRED',domainExecution:false,osRegistryTransition:false,additionalWorkerGets:0,productionPromotion:false};
 }
 return {...os,route,unifiedReview:review,registerUnified:(id,grant,priority=10)=>{need(!isNewRelease(release),'new release requires separate operational acceptance');return createUnifiedCapability().registration(id,grant,priority)}};
}
