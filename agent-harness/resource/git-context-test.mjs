import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {gitContext,select,contextDelta,materializeContext} from './git-context.mjs';

test('batched pinned reads preserve exact source, ordering, duplicate selectors and ignore worktree changes',async()=>{
 const cwd=mkdtempSync(join(tmpdir(),'git-context-'));
 const git=(...args)=>execFileSync('git',args,{cwd,encoding:'utf8'}).trim();
 try{
  git('init','-q');git('config','user.name','test');git('config','user.email','test@example.invalid');
  const a='# T\nViệt 😀\n## A\nfirst\n### Child\nchild\n## B\nlast\n';
  const b='Unrelated\r\nexact\r\n';writeFileSync(join(cwd,'a.md'),a);writeFileSync(join(cwd,'b space.md'),b);
  writeFileSync(join(cwd,'empty'),'');writeFileSync(join(cwd,'binary'),Buffer.from([0xff]));
  writeFileSync(join(cwd,'large.txt'),'x'.repeat(2_000_000));
  git('add','.');git('commit','-qm','source');const commit=git('rev-parse','HEAD');
  writeFileSync(join(cwd,'a.md'),'changed');
  const req=[{path:'a.md',selector:'## A'},{path:'b space.md',selector:'L2'},{path:'a.md',selector:'L2-L3'},{path:'empty',selector:'*'}];
  const r=await gitContext('HEAD',req,{cwd});
  assert.equal(r.commit,commit);assert.equal(r.gitProcesses,2);assert.equal(r.uniquePathReads,3);
  assert.deepEqual(r.receipts.map(x=>x.path),req.map(x=>x.path));
  assert.deepEqual(r.receipts.map(x=>x.blob),req.map(x=>git('rev-parse',commit+':'+x.path)));
  assert.deepEqual(r.receipts.map(x=>x.lines),[['## A','first','### Child','child'],['exact\r'],['Việt 😀','## A'],[]]);
  assert.deepEqual(r.receipts.map(x=>[x.first,x.last]),[[3,6],[2,2],[2,3],[1,0]]);
  const large=await gitContext(commit,[{path:'large.txt',selector:'*'}],{cwd});
  assert.equal(large.receipts[0].lines[0].length,2_000_000);
  await assert.rejects(gitContext(commit,[{path:'missing',selector:'*'}],{cwd}),/not an available Git blob/);
  await assert.rejects(gitContext(commit,[{path:'binary',selector:'*'}],{cwd}));
  await assert.rejects(gitContext('no-such-ref',req,{cwd}));
  await assert.rejects(gitContext(commit,[{path:'a.md',selector:'L1-L999'}],{cwd}),/outside source/);
 }finally{rmSync(cwd,{recursive:true,force:true});}
});

test('selection has explicit boundaries, no silent truncation and no arbitrary size cap',()=>{
 const s='# A\n## B\nword\n# C\nlast\n';
 assert.deepEqual(select(s,'# A').lines,['# A','## B','word']);
 assert.deepEqual(select(s,'# C').lines,['# C','last']);
 assert.throws(()=>select(s,'# Missing'),/absent or ambiguous/);
 assert.throws(()=>select('# A\n# A\n','# A'),/absent or ambiguous/);
 assert.throws(()=>select(s,'L3-L2'),/outside source/);
 const large='x'.repeat(2_000_000);
 assert.equal(select(large,'*').lines[0],large);
});

test('delta retains current provenance and reuses only exact previous selected lines',async()=>{
 const cwd=mkdtempSync(join(tmpdir(),'git-context-delta-'));
 const git=(...args)=>execFileSync('git',args,{cwd,encoding:'utf8'}).trim();
 try{
  git('init','-q');git('config','user.name','test');git('config','user.email','test@example.invalid');
  writeFileSync(join(cwd,'a.md'),'# T\n## A\nfirst\n## B\nold\n');
  writeFileSync(join(cwd,'stable.md'),'Việt 😀\r\n');
  git('add','.');git('commit','-qm','prior');
  const priorReq=[{path:'a.md',selector:'## A'},{path:'a.md',selector:'## B'},{path:'stable.md',selector:'*'}];
  const prior=await gitContext('HEAD',priorReq,{cwd});
  writeFileSync(join(cwd,'a.md'),'# T\ninserted\n## A\nfirst\n## B\nnew\n');
  writeFileSync(join(cwd,'new.md'),'new source\n');
  git('add','.');git('commit','-qm','current');
  const req=[...priorReq,{path:'new.md',selector:'*'},priorReq[0]];
  const current=await gitContext('HEAD',req,{cwd});
  const delta=contextDelta(current,prior);
  assert.equal(delta.reusedCount,3);assert.equal(delta.fullCount,2);
  assert.deepEqual(delta.receipts.map(x=>x.status),['reuse','full','reuse','full','reuse']);
  assert.equal(delta.receipts[0].first,3);assert.equal(delta.receipts[0].prior.first,2);
  assert.notEqual(delta.receipts[0].blob,delta.receipts[0].prior.blob);
  assert.equal(Object.hasOwn(delta.receipts[0],'lines'),false);
  assert.deepEqual(materializeContext(delta,prior),current);
  const bad=structuredClone(prior);bad.receipts[0].lines[1]='tampered';
  assert.throws(()=>materializeContext(delta,bad),/prior selection unavailable/);
  assert.throws(()=>materializeContext(delta,null),/prior receipt unavailable/);
  const invalid=structuredClone(delta);invalid.receipts[1].lines[1]='tampered';
  assert.throws(()=>materializeContext(invalid,prior),/digest\/range mismatch/);
  const noPrior=contextDelta(current,null);
  assert.equal(noPrior.reusedCount,0);assert.deepEqual(materializeContext(noPrior,null),current);
  const priorFile=join(cwd,'prior.json');writeFileSync(priorFile,JSON.stringify(prior));
  const cli=execFileSync(process.execPath,[fileURLToPath(new URL('./git-context.mjs',import.meta.url)),'--prior',priorFile,'HEAD','stable.md','*'],{cwd,encoding:'utf8'});
  assert.equal(JSON.parse(cli).reusedCount,1);
  const fallback=execFileSync(process.execPath,[fileURLToPath(new URL('./git-context.mjs',import.meta.url)),'--prior',join(cwd,'missing.json'),'HEAD','stable.md','*'],{cwd,encoding:'utf8'});
  assert.equal(JSON.parse(fallback).fullCount,1);
 }finally{rmSync(cwd,{recursive:true,force:true});}
});
