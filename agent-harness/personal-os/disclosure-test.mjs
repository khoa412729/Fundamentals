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
