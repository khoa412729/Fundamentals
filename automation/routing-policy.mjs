// Shared pure routing policy. No network, scheduling, or execution authority.
const runner='zenny-ci-pilot';
export function selectCI(data,forceCloud=false){
  if(forceCloud)return {target:'cloud',reason:'explicit_cloud'};
  if(!Array.isArray(data?.runners))return {target:'cloud',reason:'probe_unavailable'};
  const exact=data.runners.filter(r=>r.name===runner);
  if(exact.length!==1)return {target:'cloud',reason:'runner_missing_or_ambiguous'};
  const r=exact[0];
  if(r.status!=='online')return {target:'cloud',reason:'runner_offline'};
  if(r.busy!==false)return {target:'cloud',reason:'runner_busy_or_unknown'};
  if(!Array.isArray(r.labels)||!r.labels.some(l=>l.name===runner))return {target:'cloud',reason:'label_mismatch'};
  return {target:'zenny',reason:'runner_online_idle'};
}
const hold=(reason,target=null)=>({state:'HOLD',target,reason,executionAuthorized:false});
export function planRoute(job,context={}){
  if(!job||typeof job.id!=='string'||!job.id)return hold('invalid_identity');
  // Never switch target once an effect may have occurred.
  if(context.priorEffect && context.priorEffect!=='NONE')return hold('reconcile_existing_effect');
  if(job.kind==='CI'){
    if(job.target && !['cloud','zenny'].includes(job.target))return hold('unsupported_ci_target');
    const choice=selectCI(context.runnerProbe,job.target==='cloud');
    if(job.target==='zenny'&&choice.target!=='zenny')return hold('requested_zenny_unavailable','zenny');
    return {state:'PLAN_ONLY',...choice,executionAuthorized:false};
  }
  if(job.kind==='ANDROID_HEALTH'){
    if(!/^ANDROID-REQ-[a-f0-9]{32}$/.test(job.id)||job.target!=='android'||job.scope!=='ANDROID_PRIVATE_STATE_HEALTH')return hold('android_scope_or_identity');
    if(![['1.1.4',18,'7354e03fcdeb972693bef3f81389d3539b168ed6'],['1.1.10',24,'c0c3a612eea940c5fa3d75e794d798f21b2bf980'],['1.1.11',25,'2845dc058512b9087b35cefe599387630f4ac02c'],['1.1.12',26,'c4a1046d5f0401f5b8336833922142e939973467']].some(([v,n,h])=>context.release?.version===v&&context.release.revision===n&&context.release.sourceBlob===h))return hold('android_release_not_ready','android');
    // A release pin alone never authorizes admission. Existing locked worker and
    // one-job signed relay remain the exclusive execution path.
    return hold('android_live_admission_and_host_transfer_required','android');
  }
  if(job.kind==='ZALO_SELF_SUMMARY'){
    if(job.target!=='zenny'||job.scope!=='SELF_CHAT_AGGREGATE')return hold('zalo_scope_or_target');
    return hold('existing_scoped_zalo_admission_required','zenny');
  }
  return hold('unsupported_kind');
}
