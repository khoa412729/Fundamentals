// Trusted launcher only. The model gets execute/cancel, never a token, the
// constructor, the receipt store, a mutable request or an unrestricted fetch.
import {bindDisclosure} from './disclosure.mjs';
import {recordAttempt as record} from './disclosure-claim.mjs';
import inspect from './devices/zenny/Sensitive.cjs';
import {createHash} from 'node:crypto';
import {readFileSync, existsSync} from 'node:fs';
import {join, resolve} from 'node:path';

const sha = s => createHash('sha256').update(s).digest('hex');
const commit = /^[a-f0-9]{40}$/;
const label = /^[a-zA-Z0-9][a-zA-Z0-9_.-]*$/;
const stages = ['observed','selected','attempted','sent','committed'];

// A reservation survives network loss and process restart. Receipts are local
// evidence only. Reconciliation always reads the actual service.
export function pullRequest(plan, {directory, credential, active, request = fetch}) {
  const {taskId, account, accountId, repository, repositoryId, visibility,
    base, head, source, target, title, body} = plan;
  if (![taskId, account, repository, base, head, source, target, title, body, credential]
        .every(x => typeof x === 'string' && x && x === x.trim()) ||
      ![accountId, repositoryId].every(x => Number.isSafeInteger(x) && x > 0) ||
      !label.test(account) || repository.split('/').length !== 2 ||
      ![...repository.split('/'), ...base.split('/'), ...head.split('/')].every(x => label.test(x)) ||
      !['public','private'].includes(visibility) || !commit.test(source) || !commit.test(target) ||
      base === head || source === target || typeof active !== 'function') throw Error('Invalid launch');
  const scope = {taskId, route:'github-pull-request', account:account + '/' + accountId,
    destination:repository, recipient:String(repositoryId), classification:visibility === 'public' ? 'public' : 'internal'};
  if ([title, body, head, base].some(value => inspect("", value, scope.classification) !== "CLEAN"))
    throw Error("Unsafe disclosure");
  const text = JSON.stringify({base, head, title, body});
  const job = sha(taskId);
  const identity = {job, source, target, destination:sha(repository), account:sha(scope.account),
    recipient:sha(scope.recipient), payload:sha(text), visibility};
  const pin = sha(JSON.stringify(identity));
  directory = resolve(directory);
  const file = stage => join(directory, job + '.' + stage);
  const delivered = () => existsSync(file('sent')) || existsSync(file('committed'));
  function mark(stage, number) {
    try { record(file(stage), {...identity, pin, stage, number}); }
    catch (err) {
      if (err.code !== 'EEXIST' || stage === 'attempted') throw err;
      if (readFileSync(file(stage), 'utf8') !== JSON.stringify({...identity, pin, stage, number})) throw Error();
    }
  }
  const api = '/repos/' + repository;
  async function call(path, data) {
    const response = await request('https://api.github.com' + path, {
      redirect:'error', method:data ? 'POST' : 'GET', body:data,
      headers:{Authorization:'Bearer '+credential, 'Content-Type':'application/json',
        Accept:'application/vnd.github+json', 'User-Agent':'personal-os-disclosure'}
    });
    if (response.status !== (data ? 201 : 200)) throw Error();
    return response.json();
  }
  async function observe() {
    const [actor, repo, src, dst] = await Promise.all([
      call('/user'), call(api), call(api+'/git/ref/heads/'+head), call(api+'/git/ref/heads/'+base)
    ]);
    if (repo.visibility !== visibility || src.ref !== 'refs/heads/'+head || dst.ref !== 'refs/heads/'+base ||
        src.object.sha !== source || dst.object.sha !== target) throw Error();
    if (actor.login === account && actor.id === accountId &&
        repo.full_name === repository && repo.id === repositoryId) mark('observed');
    return {...scope, account:actor.login+'/'+actor.id, recipient:String(repo.id), destination:repo.full_name};
  }
  function matches(pr) {
    return pr.user.id === accountId && pr.user.login === account &&
      pr.base.repo.id === repositoryId && pr.head.repo.id === repositoryId &&
      pr.base.repo.full_name === repository && pr.head.repo.full_name === repository &&
      pr.base.repo.visibility === visibility && pr.base.ref === base && pr.head.ref === head &&
      pr.head.sha === source && pr.base.sha === target && pr.title === title && pr.body === body;
  }
  let number;
  async function verify(_, __, id) {
    if (!Number.isSafeInteger(id) || id <= 0) return false;
    const pr = await call(api+'/pulls/'+id);
    if (pr.number !== id || !matches(pr)) return false;
    // A matching stored PR can remain visible after a session or visibility change.
    const [actor, repo] = await Promise.all([call('/user'), call(api)]);
    if (actor.id !== accountId || actor.login !== account || repo.id !== repositoryId ||
        repo.full_name !== repository || repo.visibility !== visibility) return false;
    if (existsSync(file('sent'))) mark('sent', id);
    mark('committed', id);
    number = id;
    return true;
  }
  const binding = bindDisclosure(scope, text, {
    observe, active,
    async send(_, exact) {
      mark('selected');
      mark('attempted'); // atomic race with another process or revocation
      if (delivered() || active(taskId) !== true) throw Error();
      const pr = await call(api+'/pulls', exact);
      if (!Number.isSafeInteger(pr.number) || pr.number <= 0) throw Error();
      mark('sent', pr.number);
      return pr.number;
    },
    verify
  });
  return Object.freeze({
    async execute() {
      if (existsSync(file('selected')) || existsSync(file('attempted')) || delivered()) return {status:'RECONCILE'};
      const result = await binding.execute();
      return number ? {...result, number} : result;
    },
    cancel() {
      try {
        if (delivered()) return {status:'RECONCILE'};
        record(file('attempted'), {...identity, pin, stage:'revoked'});
        binding.cancel();
        return {status:'CANCELLED'};
      } catch { return {status:'RECONCILE'}; }
    },
    async reconcile(id) {
      try {
        const receipt = readFileSync(file('attempted'), 'utf8');
        if (receipt !== JSON.stringify({...identity, pin, stage:'attempted'})) throw Error();
        const evidence = incident(directory, taskId);
        if (evidence.status !== 'LOCAL_EVIDENCE' ||
            !['observed','selected','attempted'].every(k => evidence.events.includes(k))) throw Error();
        const actor = await call('/user');
        if (actor.login !== account || actor.id !== accountId) throw Error();
        if (id === undefined) {
          id = evidence.number;
          if (id === undefined) {
            // Two rows are enough to demonstrate ambiguity. Never select
            // the newest match or infer non-delivery from an empty page.
            const query = new URLSearchParams({state:'all', base, per_page:'2',
              head:repository.split('/')[0] + ':' + head});
            const candidates = await call(api + '/pulls?' + query);
            if (!Array.isArray(candidates) || candidates.length !== 1) throw Error();
            id = candidates[0].number;
          }
        }
        if (await verify(null,null,id))
          return {status:existsSync(file('sent')) ? 'VERIFIED' : 'MATCHING_EFFECT', number:id};
      } catch {}
      return {status:'RECONCILE'};
    }
  });
}

export function incident(directory, taskId) {
  const job = sha(taskId);
  const events = [];
  let identity, number;
  for (const stage of stages) {
    const path = join(directory, job + '.' + stage);
    if (!existsSync(path)) continue;
    try {
      const {pin, stage:actual, number:id, ...fields} = JSON.parse(readFileSync(path, 'utf8'));
      if (stage === 'sent' || stage === 'committed') {
        if (!Number.isSafeInteger(id) || id <= 0 || (number && number !== id)) throw Error();
        number = id;
      } else if (id !== undefined) throw Error();
      if (fields.job !== job || sha(JSON.stringify(fields)) !== pin ||
          (identity && pin !== sha(JSON.stringify(identity))) ||
          (actual !== stage && !(actual === 'revoked' && stage === 'attempted')) ||
          ![fields.source, fields.target].every(x => typeof x === 'string' && commit.test(x)) ||
          ![fields.account, fields.destination, fields.recipient, fields.payload].every(x => typeof x === 'string' && /^[a-f0-9]{64}$/.test(x)) ||
          !['public','private'].includes(fields.visibility) || Object.keys(fields).length !== 8) throw Error();
      identity = fields;
      events.push(actual);
    } catch { return {job, status:'UNVERIFIED'}; }
  }
  if (number && !events.includes('attempted')) return {job, status:'UNVERIFIED'};
  return {identity, events, number, status:'LOCAL_EVIDENCE'};
}
