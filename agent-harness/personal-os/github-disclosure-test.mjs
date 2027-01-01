import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, rmSync, writeFileSync, readdirSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {incident, pullRequest} from './github-disclosure.mjs';

const plan = Object.freeze({taskId:'work', account:'owner', accountId:3, repository:'owner/example',
  repositoryId:4, visibility:'public', base:'main', head:'ss/work', source:'a'.repeat(40),
  target:'b'.repeat(40), title:'Review', body:'Exact reviewed text'});
function fixture(t) {
  const directory = mkdtempSync(join(tmpdir(),'pr-test-'));
  t.after(() => rmSync(directory,{recursive:true,force:true}));
  const actor = {id:3,login:'owner'}, repo = {id:4, full_name:'owner/example', visibility:'public'};
  const effects = [];
  const options = {directory, credential:'inert', active:() => true, async request(url, init) {
    assert.equal(init.redirect, 'error');
    const path = new URL(url).pathname;
    const reply = (obj,status=200) => ({status, json:async()=>structuredClone(obj)});
    if (path === '/user') return reply(actor);
    if (path === '/repos/owner/example') return reply(repo);
    if (path.includes('/git/ref/')) return reply({ref:'refs/'+path.split('/git/ref/')[1],
      object:{sha:path.endsWith('/main') ? plan.target : plan.source}});
    if (init.method === 'POST') {
      assert.equal(path, '/repos/owner/example/pulls');
      const {title,body,head,base} = JSON.parse(init.body);
      effects.push({number:effects.length+1, title, body, user:actor,
        head:{ref:head,sha:plan.source,repo},base:{ref:base,sha:plan.target,repo}});
      return reply(effects.at(-1),201);
    }
    return reply(effects[Number(path.split('/').pop())-1]);
  }};
  return {options, actor, repo, effects};
}

test('task, session, repository, author, visibility and source cannot drift', async t => {
  for (const delta of [{account:'other'},{accountId:9},{repositoryId:9},{repository:'owner/other'},
        {visibility:'private'},{source:'c'.repeat(40)},{target:'c'.repeat(40)},{taskId:'stale'}]) {
    const {options,effects} = fixture(t);
    options.active = id => id === plan.taskId;
    const result = await pullRequest({...plan,...delta},options).execute();
    assert.ok(['STALE','UNVERIFIED'].includes(result.status));
    assert.equal(effects.length,0);
  }
  const {options} = fixture(t);
  for (const body of ['line\nClassification: confidential\nrecord','Bearer '+'x'.repeat(24)])
    assert.throws(() => pullRequest({...plan,body},options));
});

test('lost acknowledgement, interrupted client, forged evidence and stale readback never replay', async t => {
  const {options,effects} = fixture(t);
  const request = options.request;
  options.request = async (...args) => {
    const result = await request(...args);
    if (result.status === 201) throw Error(plan.body);
    return result;
  };
  assert.deepEqual(await pullRequest(plan,options).execute(), {status:'RECONCILE'});
  const restarted = pullRequest(plan,options);
  assert.deepEqual(await restarted.execute(), {status:'RECONCILE'});
  assert.deepEqual(incident(options.directory,plan.taskId).events, ['observed','selected','attempted']);
  assert.deepEqual(await restarted.reconcile(7), {status:'RECONCILE'});
  assert.deepEqual(await restarted.reconcile(1), {status:'MATCHING_EFFECT',number:1});
  effects[0].body = 'changed';
  assert.deepEqual(await restarted.reconcile(1), {status:'RECONCILE'});
  assert.equal(effects.length,1);
  const name = readdirSync(options.directory).find(n=>n.endsWith('.attempted'));
  writeFileSync(join(options.directory,name),plan.body);
  assert.equal(incident(options.directory,plan.taskId).status,'UNVERIFIED');
  assert.deepEqual(await pullRequest(plan,options).execute(), {status:'RECONCILE'});
});

test('cancel before dispatch survives restart and keeps parallel task active', async t => {
  const {options,effects} = fixture(t);
  const a = pullRequest(plan,options);
  const waiting = a.execute();
  assert.deepEqual(pullRequest(plan,options).cancel(), {status:'CANCELLED'});
  await waiting;
  assert.deepEqual(await pullRequest(plan,options).execute(), {status:'RECONCILE'});
  assert.equal(effects.length,0);
  const other = {...plan, taskId:'other'};
  const results = await Promise.all([1,2].map(()=>pullRequest(other,options).execute()));
  assert.deepEqual(results.map(x=>x.status).sort(),['RECONCILE','VERIFIED']);
  assert.equal(effects.length,1);
  const report = incident(options.directory,other.taskId);
  assert.deepEqual(report.events,['observed','selected','attempted','sent','committed']);
  assert.equal(JSON.stringify(report).includes(other.body),false);
  assert.deepEqual(pullRequest(other,options).cancel(), {status:'RECONCILE'});
});

test('ignore a second identical PR and stop after partial receipt loss', async t => {
  const {options,effects} = fixture(t);
  await pullRequest(plan,options).execute();
  const next = pullRequest(plan,options);
  effects.push({...effects[0],number:2});
  assert.deepEqual(await next.reconcile(2),{status:'RECONCILE'});
  assert.deepEqual(await next.reconcile(1),{status:'VERIFIED',number:1});
  const task = readdirSync(options.directory).find(n=>n.endsWith('.attempted'));
  rmSync(join(options.directory,task));
  assert.deepEqual(await next.execute(),{status:'RECONCILE'});
  assert.equal(incident(options.directory,plan.taskId).status,'UNVERIFIED');
  assert.equal(effects.length,2);
});

test('lost ID lookup is read-only and needs one exact candidate and the same account', async t => {
  const {options,effects,actor} = fixture(t);
  const request = options.request;
  let candidates = [];
  options.request = async (url, init) => {
    if (init.method === 'GET' && new URL(url).pathname.endsWith('/pulls')) {
      assert.deepEqual(Object.fromEntries(new URL(url).searchParams),
        {state:'all',base:'main',per_page:'2',head:'owner:ss/work'});
      return {status:200,json:async()=>candidates};
    }
    const response = await request(url,init);
    if (response.status === 201) throw Error('lost result');
    return response;
  };
  assert.equal((await pullRequest(plan,options).execute()).status,'RECONCILE');
  const restart = pullRequest(plan,options);
  for (const rows of [[],[{number:1},{number:2}],[{number:99}]]) {
    candidates = rows;
    assert.deepEqual(await restart.reconcile(),{status:'RECONCILE'});
  }
  candidates = [{number:1}];
  actor.id = 7;
  assert.deepEqual(await restart.reconcile(), {status:'RECONCILE'});
  actor.id = 3;
  assert.deepEqual(await restart.reconcile(), {status:'MATCHING_EFFECT',number:1});
  assert.equal(effects.length,1);
  assert.equal((await restart.execute()).status,'RECONCILE');
});

test('selected payload survives missing claim without a second dispatch', async t => {
  const {options,effects} = fixture(t);
  const request = options.request;
  options.request = async (...args) => {
    const response = await request(...args);
    if (response.status === 201) throw Error('lost result');
    return response;
  };
  await pullRequest(plan,options).execute();
  const name = readdirSync(options.directory).find(item => item.endsWith('.attempted'));
  rmSync(join(options.directory,name));
  assert.deepEqual(await pullRequest(plan,options).execute(),{status:'RECONCILE'});
  assert.equal(effects.length,1);
});
