import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {gitContext,select} from './git-context.mjs';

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
