import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,writeFileSync,rmSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {bindReport} from './report-disclosure.mjs';

const hash = data => createHash('sha256').update(data).digest('hex');
const cli = fileURLToPath(new URL('devices/zenny/portable_handoff.py',import.meta.url));
const python = (...args) => JSON.parse(execFileSync(process.platform === 'win32' ? 'python' : 'python3',
  ['-IBS',cli,...args], {stdio:'pipe'}));
function stage(t, data='Lớp\tSố\nMẫu\t-5\n') {
  const directory = mkdtempSync(join(tmpdir(),'report-'));
  t.after(() => rmSync(directory,{recursive:true,force:true}));
  const source = join(directory,'report.tsv'), path = join(directory,'packet.json');
  const dest = join(directory,'inbox'), relay = join(directory,'relay.json');
  const scope = {route:'portable-report',taskId:'demo',account:'profile',recipient:'poco',
    destination:'inbox',classification:'public'};
  writeFileSync(source,data);
  const prepared = python('prepare',source,hash(data),'poco',path);
  const plan = {scope,packet:readFileSync(path,'utf8'),packetSha256:prepared.packetSha256,
    sourceSha256:hash(data)};
  const host = {directory, active:()=>true, observe:()=>scope,
    send(bound,raw,pin) {
      writeFileSync(relay,raw,{flag:'wx'});
      return python('import',relay,pin,bound.recipient,dest);
    },
    verify(bound,pin,expected) {
      const actual = python('verify',relay,pin,bound.recipient,dest);
      return actual.sha256===expected && actual.packetSha256===pin && actual.status==='VERIFIED';
    }};
  return {plan,host,relay,source,target:join(dest,'report.tsv')};
}

test('selection is immutable, competing and restarted senders cannot repeat a transfer', async t => {
  const {plan,host,target} = stage(t);
  const a = bindReport(plan,host), b = bindReport(plan,host);
  const expected = plan.packet;
  plan.packet = 'substitute after binding';
  const outcomes = await Promise.all([a.execute(),b.execute()]);
  assert.deepEqual(outcomes.map(x=>x.status).sort(),['RECONCILE','VERIFIED']);
  assert.equal(hash(readFileSync(target)), plan.sourceSha256);
  plan.packet = expected;
  const fresh = bindReport(plan,host);
  assert.equal((await fresh.execute()).status,'RECONCILE');
  assert.equal((await fresh.reconcile()).status,'MATCHING_EFFECT');
  writeFileSync(target,'keep this edit');
  assert.equal((await fresh.reconcile()).status,'RECONCILE');
  assert.equal(readFileSync(target,'utf8'),'keep this edit');
});

test('dropped result triggers readback only, changed destination does not inherit proof', async t => {
  const {plan,host,target} = stage(t);
  const send = host.send;
  let sends = 0;
  host.send = (...args) => { sends++; send(...args); throw Error('connection lost'); };
  assert.equal((await bindReport(plan,host).execute()).status,'RECONCILE');
  const fresh = bindReport(plan,host);
  assert.equal((await fresh.reconcile()).status,'MATCHING_EFFECT');
  plan.scope.destination = 'other';
  assert.equal((await bindReport(plan,host).reconcile()).status,'RECONCILE');
  assert.equal((await bindReport(plan,host).execute()).status,'RECONCILE');
  rmSync(target);
  assert.equal((await fresh.reconcile()).status,'RECONCILE');
  assert.equal(existsSync(target),false);
  assert.equal(sends,1);
});

test('changed peer, spoofed sender, revoked authority and revoked task stay local', async t => {
  const {plan,host,relay} = stage(t);
  for (const key of ['recipient','destination','account','taskId']) {
    host.observe = () => ({...plan.scope,[key]:'other'});
    assert.equal((await bindReport(plan,host).execute()).status,'STALE');
  }
  host.observe = () => plan.scope;
  host.active = () => false;
  assert.equal((await bindReport(plan,host).execute()).status,'STALE');
  host.active = () => true;
  assert.equal(bindReport(plan,host).cancel().status,'CANCELLED');
  assert.equal((await bindReport(plan,host).execute()).status,'RECONCILE');
  assert.equal(existsSync(relay),false);
});

test('reject changed attachment, false public label, opaque metadata and active table cells', t => {
  const {plan,host} = stage(t);
  const packet = JSON.stringify({...JSON.parse(plan.packet),extra:'hidden'});
  for (const changes of [{packet,packetSha256:hash(packet)},{sourceSha256:'f'.repeat(64)},
        {packetSha256:'a'.repeat(64)},{scope:{...plan.scope,recipient:'zenny'}}])
    assert.throws(()=>bindReport({...plan,...changes},host));
  for (const sample of ['Classification: private\n','Bearer '+'X'.repeat(25),
      'Dữ liệu\t=1+1','Test\t"=1+1"','Test\t＠SUM(1)','CCCD: 012345678901']) {
    const blocked = stage(t,sample);
    assert.throws(()=>bindReport(blocked.plan,blocked.host));
    assert.equal(existsSync(blocked.relay),false);
  }
});

test('a valid old file cannot confirm a changed live connection, including during readback', async t => {
  const {plan,host} = stage(t);
  let current = {...plan.scope}, reads = 0, driftDuringRead = true;
  const verify = host.verify;
  host.observe = () => current;
  host.verify = (...args) => {
    reads++;
    const result = verify(...args);
    if (driftDuringRead) current = {...current,account:'changed'};
    return result;
  };
  const bound = bindReport(plan,host);
  assert.equal((await bound.execute()).status,'RECONCILE');
  driftDuringRead = false;
  for (const key of ['recipient','destination','account','taskId','classification']) {
    current = {...plan.scope,[key]:key==='classification'?'internal':'changed'};
    assert.equal((await bound.reconcile()).status,'RECONCILE');
    assert.equal(reads,1);
  }
  current = {...plan.scope};
  assert.equal((await bound.reconcile()).status,'MATCHING_EFFECT');
  assert.equal(reads,2);
});
