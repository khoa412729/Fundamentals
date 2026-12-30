import {createHash} from 'node:crypto';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {gitContext,select,contextDelta,materializeContext,recoverContext} from './git-context.mjs';

test('batched pinned reads preserve exact source, ordering, duplicate selectors and ignore worktree changes',async()=>{
 const cwd=mkdtempSync(join(tmpdir(),'git-context-'));
 const git=(...args)=>execFileSync('git',args,{cwd,encoding:'utf8'}).trim();
 try{
  git('init','-q');git('config','user.name','test');git('config','user.email','test@example.invalid');
  // Preserve the fixture's CRLF bytes even when the user enables autocrlf.
  writeFileSync(join(cwd,'.gitattributes'),'"b space.md" -text\n');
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

test('a local replacement cannot change the committed instructions in a receipt',async()=>{
 const cwd=mkdtempSync(join(tmpdir(),'git-context-pin-'));
 const git=(...args)=>execFileSync('git',args,{cwd,encoding:'utf8'}).trim();
 try{
  git('init','-q');git('config','user.name','test');git('config','user.email','test@example.invalid');
  const save=body=>{
   writeFileSync(join(cwd,'AGENTS.md'),body);
   git('add','AGENTS.md');git('commit','-qm','fixture');
   return git('rev-parse','HEAD');
  };
  const first=save('original guidance'),later=save('later guidance');
  const req=[{path:'AGENTS.md',selector:'*'}];
  const original=await gitContext(first,req,{cwd});
  git('replace',first,later);
  assert.deepEqual(await gitContext(first,req,{cwd}),original);
  assert.deepEqual((await gitContext('HEAD',req,{cwd})).receipts[0].lines,['later guidance']);
  assert.equal(git('show',first+':AGENTS.md'),'later guidance');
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
  const run=(...args)=>execFileSync(process.execPath,
   [fileURLToPath(new URL('./git-context.mjs',import.meta.url)),'--stable-prefix',...args],
   {cwd,encoding:'utf8'});
  const stable=run('HEAD','stable.md','*');
  assert.equal(stable.startsWith('{"receipts":'),true);
  const full=await gitContext('HEAD',[priorReq[2]],{cwd});
  assert.deepEqual(JSON.parse(stable),full);
  const spans=JSON.parse(run('--spans',priorFile,'HEAD','stable.md','*'));
  assert.deepEqual(materializeContext(spans,prior),full);
  const patch=JSON.parse(run('--patch',priorFile,'HEAD','stable.md','*'));
  assert.deepEqual(materializeContext(patch,prior),full);
  const fallback=execFileSync(process.execPath,[fileURLToPath(new URL('./git-context.mjs',import.meta.url)),'--prior',join(cwd,'missing.json'),'HEAD','stable.md','*'],{cwd,encoding:'utf8'});
  assert.equal(JSON.parse(fallback).fullCount,1);
 }finally{rmSync(cwd,{recursive:true,force:true});}
});

test('optional changed selections recover exact edges, edits and empty spans',()=>{
 const receipt=lines=>({commit:'b'.repeat(40),gitProcesses:2,uniquePathReads:1,
  receipts:[{path:'a',selector:'*',first:1,last:lines.length,blob:'a'.repeat(40),lines}]});
 const a='Việt 😀'.repeat(100),b='B'.repeat(600);
 for(const [before,after] of [
  [[a,b],[a,'new',b]],[[a,'old',b],[a,b]],[[a,b],[a,'x']],[[a,b],['x',b]],
  [[a,a,a],[a,a]],[[a],[a,a]],[[a,'old',b],[a,'new',b]]
 ]){
  const prior=receipt(before),current=receipt(after);
  const delta=contextDelta(current,prior,{patch:true});
  assert.equal(delta.patchCount,1);
  assert.equal(delta.fullCount,0);
  assert.deepEqual(materializeContext(JSON.parse(JSON.stringify(delta)),prior),current);
  assert.equal(contextDelta(current,prior).fullCount,1);
  const bad=structuredClone(delta);
  bad.receipts[0].lines.push('tampered');
  assert.throws(()=>materializeContext(bad,prior),/mismatch/);
  bad.receipts[0].suffix=before.length+1;
  assert.throws(()=>materializeContext(bad,prior),/invalid patch/);
  const stale=receipt([...before]);stale.receipts[0].lines[0]='stale';
  assert.throws(()=>materializeContext(delta,stale),/unavailable/);
 }
 for(const old of [null,receipt([]),receipt(['x','z'])]){
  const current=receipt(['x','y']);
  const delta=contextDelta(current,old,{patch:true});
  assert.equal(delta.fullCount,1);
  assert.deepEqual(materializeContext(delta,old),current);
 }
});

test('spans recover scattered edits, moved lines and duplicates without a larger entry',()=>{
 const source=lines=>({commit:'a'.repeat(40),gitProcesses:2,uniquePathReads:1,
  receipts:[{path:'notes',selector:'*',first:1,last:lines.length,blob:'b'.repeat(40),lines}]});
 const a='Tiếng Việt 😀'.repeat(80),b='B'.repeat(600);
 const prior=source(['start',a,'',b,'',a,'end']);
 const current=source(['new',b,'',a,'x',a,'',b,'last']);
 const delta=contextDelta(current,prior,{spans:true});
 const r=delta.receipts[0];
 assert.equal(r.status,'spans');
 assert.equal(delta.patchCount,1);
 assert.deepEqual(r.spans,['new',[3,3],'x',[1,3],'last']);
 assert.deepEqual(materializeContext(JSON.parse(JSON.stringify(delta)),prior),current);
 assert.throws(()=>materializeContext(delta,null),/prior receipt/);
 assert.throws(()=>materializeContext(delta,source(['stale'])),/prior selection/);
 for(const bad of [null,[0],[-1,2],[1,0],[6,2],[2,1.5],[0,7],[0,3],'bad']){
  const edited=structuredClone(delta);
  edited.receipts[0].spans[1]=bad;
  assert.throws(()=>materializeContext(edited,prior),/span|mismatch/);
 }
 for(const lines of [[],['a','b'],['start',a,'',b,'',a,'end'],[a,'',b],['start',a,b,'end']]){
  const full=source(lines);
  const single=contextDelta(full,prior,{patch:true});
  const best=contextDelta(full,prior,{spans:true});
  assert.ok(Buffer.byteLength(JSON.stringify(best))<=Buffer.byteLength(JSON.stringify(single)));
  assert.deepEqual(materializeContext(best,prior),full);
 }
});

test('recover from a delta alone after HEAD moves, rejecting stale pins and partial batches',async()=>{
 const cwd=mkdtempSync(join(tmpdir(),'git-context-recover-'));
 const git=(...args)=>execFileSync('git',args,{cwd,encoding:'utf8'}).trim();
 const cli=(file,...args)=>execFileSync(process.execPath,[fileURLToPath(new URL('./git-context.mjs',import.meta.url)),
  '--recover',file,...args],{cwd,encoding:'utf8',stdio:'pipe'});
 try{
  git('init','-q');git('config','user.name','test');git('config','user.email','test@example.invalid');
  const body='Việt 😀'.repeat(100);
  const save=text=>{
   writeFileSync(join(cwd,'a.md'),text);
   git('add','a.md');git('commit','-qm','edit');
  };
  const req=['*','L2','L1','L2'].map(selector=>({path:'a.md',selector}));
  save('first\n'+body+'\nlast\n');
  const prior=await gitContext('HEAD',req,{cwd});
  save('changed\n'+body+'\nend\n');
  const current=await gitContext('HEAD',req,{cwd});
  const delta=contextDelta(current,prior,{spans:true});
  assert.deepEqual(delta.receipts.map(r=>r.status),['spans','reuse','full','reuse']);
  save('later\n');
  const file=join(cwd,'delta.json');
  writeFileSync(file,JSON.stringify(delta));
  assert.deepEqual(JSON.parse(cli(file)),current);
  const pin=createHash('sha256').update(JSON.stringify(delta)).digest('hex');
  assert.deepEqual(JSON.parse(cli(file,'--sha256',pin)),current);
  // A different valid packet can be internally consistent, yet belong to a later turn.
  const later=await gitContext('HEAD',[{path:'a.md',selector:'*'}],{cwd});
  writeFileSync(file,JSON.stringify(contextDelta(later,current)));
  assert.deepEqual(JSON.parse(cli(file)),later);
  assert.throws(()=>cli(file,'--sha256',pin),
   e=>e.status===1&&e.stdout===''&&e.stderr.includes('SHA-256 mismatch'));
  writeFileSync(file,'invalid JSON');
  assert.throws(()=>cli(file,'--sha256',pin),
   e=>e.status===1&&e.stdout===''&&e.stderr.includes('SHA-256 mismatch'));
  for(const change of [d=>d.commit='HEAD',d=>d.receipts.pop(),d=>d.receipts[2].blob='a'.repeat(40),
                       d=>d.receipts[1].first++,d=>d.receipts[3].lineSha256='0'.repeat(64)]){
   const bad=structuredClone(delta);change(bad);
   writeFileSync(file,JSON.stringify(bad));
   assert.throws(()=>cli(file),e=>e.status===1&&e.stdout==='');
  }
 }finally{rmSync(cwd,{recursive:true,force:true});}
});

test('retained context rejects the same missing selections and mutable target as Git recovery',async()=>{
 const current={commit:'a'.repeat(40),gitProcesses:2,uniquePathReads:2,
  receipts:['AGENTS.md','ROADMAP.md'].map(path=>({path,selector:'*',first:1,last:1,blob:'b'.repeat(40),lines:['fixture']}))};
 const prior={...current,commit:'c'.repeat(40),receipts:current.receipts.slice(0,1)};
 const delta=contextDelta(current,prior);
 assert.deepEqual(materializeContext(delta,prior),current);
 for(const edit of [d=>d.receipts.pop(),d=>d.receipts.shift(),d=>d.commit='HEAD',
                    d=>d.patchCount=1,d=>d.receipts[1].blob='invalid']){
  const partial=structuredClone(delta);
  edit(partial);
  assert.throws(()=>materializeContext(partial,prior),/pinned delta|invalid delta|selection count/);
  await assert.rejects(recoverContext(partial),/pinned delta|invalid delta|selection count/);
 }
});

test('restored source rows omit unrelated claims and keep retained lines independent',()=>{
 const row={path:'AGENTS.md',selector:'*',first:1,last:1,blob:'a'.repeat(40),lines:['original']};
 const prior={commit:'b'.repeat(40),gitProcesses:2,uniquePathReads:1,receipts:[row]};
 const current={...prior,receipts:[row,row,{...row,lines:['updated'],path:'notes.md'}],uniquePathReads:2};
 const delta=contextDelta(current,prior);
 for(const item of delta.receipts)item.ownerDecision='fixture claim';
 const restored=materializeContext(delta,prior);
 assert.deepEqual(restored,current);
 const malformedStats={...delta,gitProcesses:{ownerDecision:'claim'},uniquePathReads:'claim'};
 assert.deepEqual(materializeContext(malformedStats,prior),{...current,gitProcesses:null});
 restored.receipts[0].lines[0]='edited locally';
 restored.receipts[2].lines[0]='edited locally';
 assert.equal(prior.receipts[0].lines[0],'original');
 assert.equal(restored.receipts[1].lines[0],'original');
 assert.equal(delta.receipts[2].lines[0],'updated');
});
