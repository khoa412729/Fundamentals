// On-demand publication of one reviewed commit to a new GitHub branch.
// The host owns the checkout, config, Git executable, transport and claim store.
import {execFileSync} from 'node:child_process';
import {constants} from 'node:buffer';
import {createHash} from 'node:crypto';
import {readFileSync,existsSync} from 'node:fs';
import {join,resolve} from 'node:path';
import inspect from './devices/zenny/Sensitive.cjs';
import {recordAttempt} from './disclosure-claim.mjs';

const hash = data => createHash('sha256').update(data).digest('hex');
const refPart = /^[a-zA-Z0-9][a-zA-Z0-9._-]*$/;
const sha = /^[a-f0-9]{40}$/;
const decode = data => new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(data);
function check(ok) { if (!ok) throw Error('Branch evidence does not match'); }

function review(cwd, p, author) {
  const git = (...args) => execFileSync('git',['--no-replace-objects',...args],
    {cwd,stdio:'pipe',maxBuffer:constants.MAX_LENGTH,env:{...process.env,GIT_NO_LAZY_FETCH:'1'}});
  const clean = (name,value) => check(inspect(name,value,p.visibility==='public'?'public':'internal')==='CLEAN');
  clean('',p.head);
  const raw = decode(git('cat-file','commit',p.source));
  const end = raw.indexOf('\n\n');
  const headers = raw.slice(0,end).split('\n');
  // A diff of two tips alone misses earlier commits and side parents.
  check(end>0 && headers.length===4 && /^tree [0-9a-f]{40}$/.test(headers[0]) &&
        headers[1]==='parent '+p.target);
  for (const [i,kind] of ['author','committer'].entries()) {
    const prefix = kind+' '+author+' ';
    check(headers[i+2].startsWith(prefix) && /^\d+ [+-]\d{4}$/.test(headers[i+2].slice(prefix.length)));
  }
  clean('',raw.slice(end+2));
  const changes = decode(git('diff-tree','-r','--no-renames','--no-ext-diff','--no-textconv',
    '--no-abbrev','--raw','-z',p.target,p.source)).split('\0');
  check(changes.pop()==='' && changes.length>0 && changes.length%2===0);
  for (let i=0;i<changes.length;i+=2) {
    const [,mode,,oid,status] = changes[i].split(' ');
    if (status==='D') continue;
    check(['A','M','T'].includes(status) && ['100644','100755'].includes(mode) && sha.test(oid));
    const name = changes[i+1];
    check(name && !/[\u0000-\u001f\u007f]/.test(name));
    clean(name,git('cat-file','blob',oid));
  }
}

// Publish the exact object, never the mutable current branch. Use the same
// credential as the GitHub readback without putting it in argv or a URL.
function publish({cwd,repository,source,head}, credential) {
  const url = 'https://github.com/'+repository+'.git';
  const ref = 'refs/heads/'+head;
  const opts = {cwd,stdio:'pipe',env:{...process.env,GH_TOKEN:credential,
    GIT_TERMINAL_PROMPT:'0',GIT_NO_LAZY_FETCH:'1'}};
  const git = (...args) => execFileSync('git',['--no-replace-objects',...args],opts);
  check(decode(git('remote','get-url','--push','--all','origin'))===url+'\n');
  // Git rewrites explicit push URLs as well as named remotes.
  check(decode(git('ls-remote','--get-url',url))===url+'\n');
  git('-c','credential.helper=','-c','credential.helper=!gh auth git-credential',
    '-c','http.followRedirects=false','-c','http.extraHeader=',
    'push','--no-follow-tags','--recurse-submodules=no','--force-with-lease='+ref+':',
    'origin',source+':'+ref);
}

export function branchPublication(plan, {checkout,directory,author,credential,active,
                                         request=fetch,send=publish}) {
  const {taskId,account,accountId,repository,repositoryId,visibility,base,head,source,target} = plan;
  check([taskId,account,repository,base,head,source,target,author,credential].every(x =>
    typeof x==='string' && x.trim() && x===x.trim() && !/[\u0000-\u001f\u007f]/.test(x)));
  check(repository.split('/').length===2 && [account,...repository.split('/'),...head.split('/'),...base.split('/')]
    .every(x=>refPart.test(x) && !x.includes('..') && !x.endsWith('.') && !x.endsWith('.lock')));
  check([accountId,repositoryId].every(id=>Number.isSafeInteger(id)&&id>0) &&
    sha.test(source) && sha.test(target) && source!==target && head!==base &&
    ['private','public'].includes(visibility) && typeof active==='function');
  const cwd=resolve(checkout), scope=Object.freeze({cwd,repository,source,head});
  const job=hash(taskId), claim=join(resolve(directory),'branch-'+job);
  const binding={job,digest:hash(JSON.stringify([account,accountId,repository,repositoryId,visibility,
    base,head,source,target,author]))};
  async function get(path, absent=false) {
    const res=await request('https://api.github.com'+path,{redirect:'error',
      headers:{Authorization:'Bearer '+credential,Accept:'application/vnd.github+json'}});
    if (absent && res.status===404) return null;
    check(res.status===200);
    return res.json();
  }
  async function observe(before) {
    const api='/repos/'+repository;
    const branch=before?base:head;
    const [user,repo,ref]=await Promise.all([get('/user'),get(api),get(api+'/git/ref/heads/'+branch)]);
    check(user.login===account && user.id===accountId && repo.id===repositoryId &&
      repo.full_name===repository && repo.visibility===visibility &&
      ref.ref==='refs/heads/'+branch && ref.object.type==='commit' &&
      ref.object.sha===(before?target:source));
    if (before) check(await get(api+'/git/ref/heads/'+head,true)===null);
  }
  async function reconcile() {
    try {
      check(readFileSync(claim,'utf8')===JSON.stringify(binding));
      await observe(false);
      return {status:'MATCHING_EFFECT'};
    } catch {return {status:'RECONCILE'};}
  }
  return Object.freeze({
    async execute() {
      if (existsSync(claim)) return {status:'RECONCILE'};
      try {
        review(cwd,{source,target,head,visibility},author);
        await observe(true);
        if (active(taskId)!==true) return {status:'STALE'};
      } catch {return {status:'UNVERIFIED'};}
      try {
        recordAttempt(claim,binding);
        if (active(taskId)!==true) return {status:'RECONCILE'};
        await send(scope,credential);
        await observe(false);
        return {status:'VERIFIED'};
      } catch {return {status:'RECONCILE'};}
    },
    cancel() {
      try {recordAttempt(claim,{...binding,cancelled:true});return {status:'CANCELLED'};}
      catch {return {status:'RECONCILE'};}
    },
    reconcile
  });
}
