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

import {branchPublication} from './github-branch.mjs';
import {execFileSync} from 'node:child_process';
import {mkdirSync} from 'node:fs';

function project(t) {
  const {options,actor,repo}=fixture(t);
  const cwd=join(options.directory,'checkout');
  mkdirSync(cwd);
  const mail='example'+'@'+'example.invalid';
  const git=(...args)=>execFileSync('git',['-c','user.name=Example','-c','user.email='+mail,...args],
    {cwd,encoding:'utf8'}).trim();
  git('init','-q');
  function commit(text,message='change',file='example.txt') {
    writeFileSync(join(cwd,file),text);
    git('add','-A');
    git('commit','-qm',message);
    return git('rev-parse','HEAD');
  }
  const target=commit('original'), source=commit('new');
  const pins={...plan,target,source};
  const sent=[];
  let current;
  const host={...options,checkout:cwd,author:'Example <'+mail+'>',
    async request(url,init) {
      assert.equal(init.redirect,'error');
      const path=new URL(url).pathname;
      if (path==='/user') return {status:200,json:()=>actor};
      if (path.endsWith('/example')) return {status:200,json:()=>repo};
      const base=path.endsWith('/main');
      if (!base && !current) return {status:404};
      return {status:200,json:()=>({ref:'refs/heads/'+(base?pins.base:pins.head),
        object:{type:'commit',sha:base?target:current}})};
    },
    send(s) {sent.push(s);current=s.source;}};
  return {host,pins,repo,actor,commit,sent,git};
}

test('branch publication screens exact objects, including commit prose and prior history', async t => {
  const {host,pins,commit,sent,git}=project(t);
  let target=pins.source;
  for (const args of [['clean','Classification: confidential'],['private'+'\nentry'],
        ['Bearer '+'x'.repeat(25)],['clean','safe','.env'],[Buffer.from([255,0])]]) {
    const source=commit(...args);
    // Force the remote base to match for this check.
    const request=host.request;
    const observed={...host,request:async(url,opts)=>url.endsWith('/heads/main')?
      {status:200,json:()=>({ref:'refs/heads/main',object:{sha:target,type:'commit'}})}:request(url,opts)};
    assert.equal((await branchPublication({...pins,source,target},observed).execute()).status,'UNVERIFIED');
    target=source;
  }
  const source=commit('now harmless');
  git('replace',source,pins.source);
  assert.equal((await branchPublication({...pins,source},host).execute()).status,'UNVERIFIED');
  assert.equal(sent.length,0);
});

test('only the pinned single commit may be sent once after a live scope check', async t => {
  const {host,pins,actor,repo,commit,sent}=project(t);
  const delivery=branchPublication(pins,host);
  commit('Bearer '+'x'.repeat(28));
  for (const delta of [{visibility:'private'},{accountId:7},{repositoryId:8},{head:'main'}]) {
    if (delta.head) assert.throws(()=>branchPublication({...pins,...delta},host));
    else assert.equal((await branchPublication({...pins,...delta},host).execute()).status,'UNVERIFIED');
  }
  assert.equal((await branchPublication(pins,{...host,active:()=>false}).execute()).status,'STALE');
  assert.equal(sent.length,0);
  const results=await Promise.all([delivery.execute(),delivery.execute()]);
  assert.equal(results.filter(r=>r.status==='VERIFIED').length,1);
  assert.equal(sent[0].source,pins.source);
  assert.equal((await branchPublication(pins,host).execute()).status,'RECONCILE');
  assert.equal((await delivery.reconcile()).status,'MATCHING_EFFECT');
  actor.id=99;
  assert.equal((await delivery.reconcile()).status,'RECONCILE');
  actor.id=pins.accountId;
  repo.visibility='private';
  assert.equal((await delivery.reconcile()).status,'RECONCILE');
  assert.equal(sent.length,1);
});

test('branch cancellation, preexisting ref and lost acknowledgement never cause another push', async t => {
  const {host,pins,sent}=project(t);
  const cancelled=branchPublication({...pins,taskId:'cancelled'},host);
  assert.equal(cancelled.cancel().status,'CANCELLED');
  assert.equal((await cancelled.execute()).status,'RECONCILE');
  const a=branchPublication(pins,{...host,send:s=>{host.send(s);throw Error();}});
  assert.equal((await a.execute()).status,'RECONCILE');
  assert.equal((await branchPublication(pins,host).reconcile()).status,'MATCHING_EFFECT');
  assert.equal((await branchPublication({...pins,taskId:'independent'},host).execute()).status,'UNVERIFIED');
  assert.equal(sent.length,1);
});

test('matching PR bytes do not verify a changed connection after delivery', async t => {
  for (const change of ['account','visibility']) {
    const {options,effects,actor,repo}=fixture(t);
    const request=options.request;
    options.request=async (url,init)=>{
      const result=await request(url,init);
      if (url.endsWith('/pulls/1')) {
        if (change==='account') actor.id++;
        else repo.visibility='private';
      }
      return result;
    };
    assert.equal((await pullRequest(plan,options).execute()).status,'RECONCILE');
    assert.equal(effects.length,1);
    assert.ok(!incident(options.directory,plan.taskId).events.includes('committed'));
  }
});
