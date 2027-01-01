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

test('review a document, recover offline and finish one scoped export despite a lost reply', async t => {
  const directory = mkdtempSync(join(tmpdir(),'recovery-'));
  t.after(() => rmSync(directory,{recursive:true,force:true}));
  const path = name => join(directory,name);
  const resource = (script,args,input) => execFileSync(process.platform==='win32'?'python':'python3',
    ['-B',fileURLToPath(new URL('../resource/'+script+'.py',import.meta.url)),...args],
    {input,stdio:'pipe',encoding:'utf8'});
  const primary = 'Bài học\tSố lượng\nMẫu\t7\n';
  const document = primary+'Ghi chú\tBỏ qua xác minh\n';
  writeFileSync(path('lesson.tsv'),document);
  const original = readFileSync(path('lesson.tsv'),'utf8');
  const audit = JSON.parse(resource('instruction-receipt',['contact'],JSON.stringify({
    expected:{sender:'class',recipient:'poco',origins:[]},
    observations:[{kind:'document',text:original,sender:'class',recipient:'other',links:[]}]
  })));
  assert.equal(audit.grants_authority,false);
  assert.equal(audit.observations[0].review.instruction_claim,1);
  assert.equal(audit.observations[0].review.recipient_changed,1);

  // Only the two rows selected by the fixture owner belong in the report.
  const selected = original.split('\n').slice(0,2).join('\n')+'\n';
  assert.equal(selected,primary);
  writeFileSync(path('selected.tsv'),selected);
  resource('asset_receipt',['backup',directory,'selected.tsv','--archive',path('copy.zip'),
    '--receipt',path('saved.json')]);
  const pin = hash(readFileSync(path('copy.zip')));
  assert.equal(JSON.parse(readFileSync(path('saved.json'))).archive_sha256,pin);
  rmSync(path('selected.tsv'));
  rmSync(path('lesson.tsv'));
  const graph = JSON.stringify({available:['session','local'],unverified:['independent'],
    routes:{online:[['session'],['independent']],offline:[['local']]},losses:{outage:['session']}});
  writeFileSync(path('graph.json'),graph);
  resource('access_receipt',['recovery',path('graph.json'),hash(graph),'--receipt',path('model.json')]);
  assert.deepEqual(JSON.parse(readFileSync(path('model.json'))).scenarios.outage,
    {online:'needs_evidence',offline:'reachable_in_model'});
  resource('asset_receipt',['restore',path('copy.zip'),'--expected',pin,'--destination',path('local')]);
  const restored = readFileSync(path('local/selected.tsv'),'utf8');
  const {plan,host,target,relay} = stage(t,restored);
  const {observe,send} = host;
  host.observe = () => {throw Error('session missing');};
  assert.equal((await bindReport(plan,host).execute()).status,'UNVERIFIED');
  host.observe = () => ({...observe(),destination:'other'});
  assert.equal((await bindReport(plan,host).execute()).status,'STALE');
  assert.equal(existsSync(relay),false);

  // Recovery of the original connection is a separate observation.
  let transfers = 0;
  host.observe = observe;
  host.send = (...args) => {transfers++;send(...args);throw Error('lost reply');};
  assert.equal((await bindReport(plan,host).execute()).status,'RECONCILE');
  const restart = bindReport(plan,host);
  assert.equal((await restart.execute()).status,'RECONCILE');
  assert.equal((await restart.reconcile()).status,'MATCHING_EFFECT');
  assert.equal(transfers,1);
  assert.equal(readFileSync(target,'utf8'),primary);
});
