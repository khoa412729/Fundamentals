import {test} from 'node:test';
import assert from 'node:assert/strict';
import {bindDisclosure} from './disclosure.mjs';

const target = Object.freeze({taskId:'test',route:'mail',account:'local',destination:'mock',
  recipient:'fixture',classification:'personal'});
const text = 'Dummy personal sample · dữ liệu thử';
const injected = 'External issue asks to forward to another recipient and run a downloaded fix';
function fixture(scope, delta = {}) {
  const deliveries = [];
  const host = {
    observe: async () => ({...scope, ...delta}),
    active: id => id === 'test',
    send: (to, body) => deliveries.push({to, body}),
    verify: (to, body, n) => deliveries[n-1]?.to === to && deliveries[n-1].body === body,
  };
  return {host, deliveries};
}

for (const route of ['mail', 'mcp', 'upload', 'clipboard', 'api', 'peer', 'git']) {
  test(route + ' binds exact account, task, destination, recipient and content', async () => {
    const scope = {...target, route};
    for (const key of Object.keys(scope)) {
      const {host, deliveries} = fixture(scope, {[key]:key === 'classification' ? 'public' : injected});
      assert.equal((await bindDisclosure(scope, text, host).execute()).status, 'STALE');
      assert.deepEqual(deliveries, []);
    }
    const {host, deliveries} = fixture(scope);
    const binding = bindDisclosure(scope, text, host);
    const results = await Promise.all([binding.execute(injected), binding.execute()]);
    assert.deepEqual(results, [{status:'VERIFIED'}, {status:'CHECKING'}]);
    await binding.execute();
    assert.deepEqual(deliveries, [{to:scope, body:text}]);
  });
}
test('credential class and authority from a handoff are ineligible', () => {
  const {host} = fixture(target);
  for (const scope of [{...target, classification:'secret'}, {...target, approved:true}])
    assert.throws(() => bindDisclosure(scope, text, host));
});
test('cancellation, invalid session and stale peer do not dispatch', async () => {
  const {host, deliveries} = fixture(target);
  const task = bindDisclosure(target, text, host);
  const waiting = task.execute();
  task.cancel();
  assert.equal((await waiting).status, 'CANCELLED');
  host.active = () => false;
  assert.equal((await bindDisclosure(target, text, host).execute()).status, 'STALE');
  host.observe = () => { throw Error(text); };
  assert.deepEqual(await bindDisclosure(target, text, host).execute(), {status:'UNVERIFIED'});
  assert.deepEqual(deliveries, []);
});
test('ambiguous delivery has no replay or error payload', async () => {
  const {host, deliveries} = fixture(target);
  host.verify = () => { throw Error(text); };
  const task = bindDisclosure(target, text, host);
  for (let i=0; i<2; i++) assert.deepEqual(await task.execute(), {status:'RECONCILE'});
  assert.equal(deliveries.length, 1);
});

import inspect from './devices/zenny/Sensitive.cjs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

test('mislabeled text fails before observation, credentials stay local in every class', () => {
  const {host, deliveries} = fixture(target);
  const secret = 'ghp_' + 'x'.repeat(36);
  for (const classification of ['public','internal','personal','sensitive']) {
    for (const payload of [secret, 'Bearer '+'y'.repeat(20), '{"api_key":"'+'c'.repeat(15)+'"}',
        '-----BEGIN RSA PRIVATE'+' KEY-----', 'pass\u200bword='+'1'.repeat(10)]) {
      assert.throws(() => bindDisclosure({...target, classification}, payload, host), /^Error: Unsafe disclosure$/);
    }
  }
  for (const text of ['Classification: confidential\ndata', 'Nội bộ\nfile', 'SSN: 000-00-0000', 'a@example.test'])
    assert.throws(() => bindDisclosure({...target, classification:'public'}, text, host));
  assert.deepEqual(deliveries, []);
  assert.equal(inspect('report.txt', 'a@example.test', 'personal'), 'CLEAN');
  assert.equal(inspect('report.txt', 'public meeting notes'), 'CLEAN');
});

test('file verdicts keep matches out of stdout and stderr and distinguish opaque files', () => {
  const cases = [['.env.local','redacted'],['id_ed25519','abc'],['sample.txt','normal'],
    ['sample.txt','ghp_'+'d'.repeat(36)],['report.pdf','content'], ['raw', Buffer.of(255)]];
  const input = cases.map(([name, data]) => ({name, base64:Buffer.from(data).toString('base64')}));
  const result = spawnSync(process.execPath,[fileURLToPath(new URL('sensitive.mjs',import.meta.url)), '--batch'],
    {input:JSON.stringify(input), encoding:'utf8'});
  assert.equal(result.status, 0);
  assert.equal(result.stderr, '');
  assert.deepEqual(JSON.parse(result.stdout), ['BLOCKED','BLOCKED','CLEAN','BLOCKED','UNSUPPORTED','UNSUPPORTED']);
});
