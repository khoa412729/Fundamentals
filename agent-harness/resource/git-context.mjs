// On-demand Git context receipt; not a runtime or an authorization layer.
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {TextDecoder} from 'node:util';
import {pathToFileURL} from 'node:url';
import {readFile} from 'node:fs/promises';

function git(cwd,args,input,offline){
 return new Promise((resolve,reject)=>{
  // Pin the real tree even if this clone has a local history overlay.
  // Missing promisor objects can make an ordinary cat-file read fetch data.
  // Limit only these two child processes. Leave explicit online recovery intact.
  const env=offline?{...process.env,GIT_NO_LAZY_FETCH:'1',GIT_ALLOW_PROTOCOL:'',GIT_TERMINAL_PROMPT:'0'}:process.env;
  const child=spawn('git',['--no-replace-objects',...args],{cwd,env,stdio:['pipe','pipe','pipe']});
  const stdout=[],stderr=[];
  child.stdout.on('data',b=>stdout.push(b));child.stderr.on('data',b=>stderr.push(b));
  child.on('error',reject);
  child.stdin.on('error',reject);
  child.on('close',code=>code===0?resolve(Buffer.concat(stdout)):reject(Error('git '+args[0]+': '+Buffer.concat(stderr).toString().trim())));
  child.stdin.end(input);
 });
}

function select(text,selector){
 const lines=text.split('\n');
 if(lines.at(-1)==='')lines.pop();
 let first,last;
 if(selector==='*'){first=1;last=lines.length;}
 else if(/^L[1-9]\d*(?:-L[1-9]\d*)?$/.test(selector)){
  const [a,b]=selector.split('-');first=Number(a.slice(1));last=b?Number(b.slice(1)):first;
 }else{
  const heading=/^(#{1,6})\s+.+$/.exec(selector);
  if(!heading)throw Error('selector must be *, L<n>-L<n>, or an exact Markdown heading: '+selector);
  const hits=lines.flatMap((line,i)=>line.replace(/\r$/,'')===selector?[i]:[]);
  if(hits.length!==1)throw Error('heading absent or ambiguous: '+selector);
  first=hits[0]+1;last=lines.length;
  for(let i=first;i<lines.length;i++){
   const h=/^(#{1,6})\s+/.exec(lines[i]);
   if(h&&h[1].length<=heading[1].length){last=i;break;}
  }
 }
 if(!Number.isSafeInteger(first)||!Number.isSafeInteger(last)||first<1||last>lines.length||(last<first&&selector!=='*'))throw Error('line range outside source: '+selector);
 return {selector,first,last,lines:lines.slice(first-1,last)};
}

async function gitContext(ref,requests,{cwd=process.cwd(),offline=false}={}){
 if(!ref||!requests.length)throw Error('ref and source selectors required');
 for(const {path,selector} of requests){
  if(!path||/[\r\n\0]/.test(path)||typeof selector!=='string')throw Error('invalid source request');
 }
 // Resolve once, including symbolic refs; never read worktree contents.
 const commit=(await git(cwd,['rev-parse','--verify','--end-of-options',ref+'^{commit}'],undefined,offline)).toString().trim();
 const paths=[...new Set(requests.map(r=>r.path))];
 const response=await git(cwd,['cat-file','--batch'],paths.map(p=>commit+':'+p+'\n').join(''),offline);
 const decoder=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});
 const sources=new Map();let at=0;
 for(const path of paths){
  const end=response.indexOf(10,at);if(end<0)throw Error('missing git object header: '+path);
  const header=response.subarray(at,end).toString();
  const m=/^([0-9a-f]{40}|[0-9a-f]{64}) blob (\d+)$/.exec(header);
  if(!m)throw Error('source is not an available Git blob: '+path);
  const [,blob,size]=m,n=Number(size);at=end+1;
  if(!Number.isSafeInteger(n)||n<0||at+n>=response.length||response[at+n]!==10)throw Error('invalid git object frame: '+path);
  const bytes=response.subarray(at,at+n);at+=n+1;
  const actual=createHash(blob.length===40?'sha1':'sha256').update('blob '+n+'\0').update(bytes).digest('hex');
  if(actual!==blob)throw Error('Git blob content mismatch: '+path);
  sources.set(path,{blob,text:decoder.decode(bytes)});
 }
 if(at!==response.length)throw Error('unexpected extra git object output');
 return {commit,receipts:requests.map(({path,selector})=>{
  const {blob,text}=sources.get(path);return {path,blob,...select(text,selector)};
 }),gitProcesses:2,uniquePathReads:paths.length};
}

// The caller retains the prior full receipt. Omit only exact matching source lines;
// this does not assert that the caller remembers them or authorize dropping instructions.
const gitHash=x=>typeof x==='string'&&/^(?:[0-9a-f]{40}|[0-9a-f]{64})$/.test(x);
const receiptKey=r=>JSON.stringify([r.path,r.selector]);
const lineHash=lines=>createHash('sha256').update(JSON.stringify(lines),'utf8').digest('hex');
const validLines=r=>r&&typeof r.path==='string'&&typeof r.selector==='string'&&gitHash(r.blob)
 &&Number.isSafeInteger(r.first)&&Number.isSafeInteger(r.last)&&r.first>=1&&r.last>=r.first-1
 &&Array.isArray(r.lines)&&r.lines.length===r.last-r.first+1&&r.lines.every(x=>typeof x==='string');
function priorIndex(prior){
 const index=new Map();
 if(!prior||!gitHash(prior.commit)||!Array.isArray(prior.receipts))return index;
 for(const r of prior.receipts){
  if(!validLines(r))continue;
  const k=receiptKey(r);
  if(!index.has(k))index.set(k,[]);
  index.get(k).push(r);
 }
 return index;
}
// A single contiguous replacement keeps the unchanged edges available by digest.
// Use the full selection when the patch metadata costs more than the omitted text.
function changedSelection(full,previous){
 const before=previous.lines,after=full.lines;
 const limit=Math.min(before.length,after.length);
 let prefix=0,suffix=0;
 while(prefix<limit&&before[prefix]===after[prefix])prefix++;
 while(suffix<limit-prefix&&before.at(-1-suffix)===after.at(-1-suffix))suffix++;
 if(!prefix&&!suffix)return full;
 const {blob,first,last}=previous;
 const patch={...full,status:'patch',prior:{blob,first,last,lineSha256:lineHash(before)},
  prefix,suffix,lines:after.slice(prefix,after.length-suffix)};
 return Buffer.byteLength(JSON.stringify(patch))<Buffer.byteLength(JSON.stringify(full))?patch:full;
}
// Keep moved or unchanged runs even when edits are far apart. Index each
// distinct line once and prefer extending a run over jumping to a duplicate.
function spanSelection(full,previous,fallback){
 const before=previous.lines,index=new Map();
 // Keep the simpler patch for a single edit. Repeated line breaks in
 // inserted text alone do not establish a retained block in the middle.
 if(fallback.status==='patch'){
  const middle=new Set(before.slice(fallback.prefix,before.length-fallback.suffix));
  if(!fallback.lines.some(line=>line.trim()&&middle.has(line)))return fallback;
 }
 for(let i=0;i<before.length;i++)if(!index.has(before[i]))index.set(before[i],i);
 const spans=[];
 for(const line of full.lines){
  const last=spans.at(-1);
  if(Array.isArray(last)&&before[last[0]+last[1]]===line)last[1]++;
  else if(index.has(line))spans.push([index.get(line),1]);
  else spans.push(line);
 }
 const {lines,...identity}=full;
 const {blob,first,last}=previous;
 const candidate={...identity,status:'spans',prior:{blob,first,last,lineSha256:lineHash(before)},spans};
 return Buffer.byteLength(JSON.stringify(candidate))<Buffer.byteLength(JSON.stringify(fallback))?candidate:fallback;
}

function expandSpans(spans,before,length){
 if(!Array.isArray(spans))throw Error('missing spans; read full current source');
 const lines=[];
 for(const span of spans){
  if(typeof span==='string'){
   lines.push(span);
   continue;
  }
  if(!Array.isArray(span)||span.length!==2)throw Error('invalid span');
  const [start,count]=span;
  if(!Number.isSafeInteger(start)||!Number.isSafeInteger(count)||start<0||count<1||
     start+count>before.length||lines.length+count>length)throw Error('invalid span range');
  for(let i=start;i<start+count;i++)lines.push(before[i]);
 }
 return lines;
}

function contextDelta(current,prior,{patch=false,spans=false}={}){
 patch=patch||spans;
 const old=priorIndex(prior);
 let reused=0;
 const receipts=current.receipts.map(r=>{
  const digest=lineHash(r.lines);
  const previous=old.get(receiptKey(r))?.find(x=>x.lines.length===r.lines.length&&x.lines.every((line,i)=>line===r.lines[i]));
  if(!previous){
   const full={...r,status:'full',lineSha256:digest};
   const base=old.get(receiptKey(r))?.[0];
   if(!patch||!base)return full;
   const single=changedSelection(full,base);
   return spans?spanSelection(full,base,single):single;
  }
  const {lines,...identity}=r;
  reused++;
  return {...identity,status:'reuse',lineSha256:digest,prior:{blob:previous.blob,first:previous.first,last:previous.last}};
 });
 const patched=receipts.filter(r=>r.status==='patch'||r.status==='spans').length;
 return {...(patch?{patchCount:patched}:{}),commit:current.commit,priorCommit:gitHash(prior?.commit)&&Array.isArray(prior.receipts)?prior.commit:null,
  receipts,reusedCount:reused,fullCount:receipts.length-reused-patched,gitProcesses:current.gitProcesses,uniquePathReads:current.uniquePathReads};
}

// Retained and Git-backed recovery use the same packet shape and counts.
// These checks detect accidental loss. Only a trusted source can establish intent.
function validateDelta(delta){
 if(!gitHash(delta?.commit)||!Array.isArray(delta.receipts)||!delta.receipts.length)
  throw Error('pinned delta required');
 const counts={full:0,reuse:0,patch:0};
 for(const r of delta.receipts){
  const kind=r?.status==='spans'?'patch':r?.status;
  if(typeof kind!=='string'||!Object.hasOwn(counts,kind)||typeof r.path!=='string'||!gitHash(r.blob))
   throw Error('invalid delta selection');
  counts[kind]++;
 }
 if(counts.full!==delta.fullCount||counts.reuse!==delta.reusedCount||counts.patch!==(delta.patchCount??0))
  throw Error('delta selection count mismatch');
}

// Reconstruct exactly the ordinary current receipt; a missing/tampered retained source
// is an explicit instruction to fetch the full current selection instead of guessing.
function materializeContext(delta,prior){
 validateDelta(delta);
 const old=priorIndex(prior);
 const receipts=delta.receipts.map(r=>{
  const {status,lineSha256,prior:prev,prefix,suffix,spans,path,blob,selector,first,last}=r;
  let lines;
  if(status==='full')lines=r.lines;
  else if(status==='reuse'||status==='patch'||status==='spans'){
   if(!prior||prior.commit!==delta.priorCommit||!prev)throw Error('prior receipt unavailable; read full current source');
   const expected=status==='reuse'?lineSha256:prev.lineSha256;
   const match=old.get(receiptKey(r))?.find(x=>x.blob===prev.blob&&x.first===prev.first&&x.last===prev.last&&lineHash(x.lines)===expected);
   if(!match)throw Error('prior selection unavailable or changed; read full current source: '+r.path);
   lines=match.lines;
   if(status==='spans')lines=expandSpans(spans,lines,r.last-r.first+1);
   if(status==='patch'){
    if(!Number.isSafeInteger(prefix)||!Number.isSafeInteger(suffix)||prefix<0||suffix<0||
       prefix+suffix>lines.length||!Array.isArray(r.lines))throw Error('invalid patch; read full current source');
    lines=lines.slice(0,prefix).concat(r.lines,lines.slice(lines.length-suffix));
   }
  }else throw Error('unknown delta receipt status');
  // Keep only source fields. A consumer may edit its own copy of reused lines.
  const full={path,blob,selector,first,last,lines};
  if(!validLines(full)||lineHash(lines)!==lineSha256)throw Error('selection digest/range mismatch; read full current source: '+r.path);
  if(status==='full'||status==='reuse')full.lines=lines.slice();
  return full;
 });
 const gitProcesses=Number.isSafeInteger(delta.gitProcesses)&&delta.gitProcesses>=0?delta.gitProcesses:null;
 return {commit:delta.commit,receipts,gitProcesses,uniquePathReads:new Set(receipts.map(r=>r.path)).size};
}
// Lost prior: reread only the selected target blobs. The delta supplies the
// pinned requests and expected identities, never source text or a mutable ref.
async function recoverContext(delta,options){
 validateDelta(delta);
 const current=await gitContext(delta.commit,delta.receipts,options);
 if(current.commit!==delta.commit)throw Error('resolved commit differs from pin');
 for(const [i,row] of current.receipts.entries()){
  const expected=delta.receipts[i];
  if(row.blob!==expected.blob||row.first!==expected.first||row.last!==expected.last||
     lineHash(row.lines)!==expected.lineSha256)throw Error('recovered selection mismatch: '+row.path);
 }
 return current;
}
export {gitContext,select,contextDelta,materializeContext,recoverContext};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const argv=process.argv.slice(2);
 try{
  let prior=null,deltaMode=false;
  const offline=argv[0]==='--offline';
  if(offline)argv.shift();
  const stablePrefix=argv[0]==='--stable-prefix';
  if(stablePrefix)argv.shift();
  let packet;
  const save=argv[0]==='--save-checkpoint';
  const output=save?argv.splice(0,2)[1]:null;
  if(save&&(!output||!['--checkpoint','--checkpoint-bound'].includes(argv[0])))
   throw Error('--save-checkpoint requires a new file and a checkpoint command');
  if(['--checkpoint','--resume','--checkpoint-bound','--resume-bound','--memory'].includes(argv[0])){
   try{
    const {handoffCLI,saveCheckpoint}=await import('./context-handoff.mjs');
    packet=await handoffCLI(argv,(ref,requests)=>gitContext(ref,requests,{offline}));
    if(save)packet=await saveCheckpoint(output,packet);
   }catch{
    // Private file names, selectors and Git errors stay out of shared logs.
    throw Error('verify task, turn, clients, current revision, pins, selections and local files');
   }
  }else if(argv[0]==='--recover'){
   if(argv.length!==2&&!(argv.length===4&&argv[2]==='--sha256'))
    throw Error('usage: node git-context.mjs --recover delta.json [--sha256 HEX]');
   const raw=await readFile(argv[1]);
   // Bind the entire handoff, including its choice of revision and selections.
   if(argv.length===4&&createHash('sha256').update(raw).digest('hex')!==argv[3].toLowerCase())
    throw Error('handoff SHA-256 mismatch');
   packet=await recoverContext(JSON.parse(raw.toString('utf8')),{offline});
  }else{
   const spans=argv[0]==='--spans';
   const patch=spans||argv[0]==='--patch';
   if(patch||argv[0]==='--prior'){
    deltaMode=true;const file=argv[1];argv.splice(0,2);
    if(file)try{prior=JSON.parse(await readFile(file,'utf8'));}catch{prior=null;}
   }
   const [ref,...args]=argv;
   if(args.length%2||!args.length)throw Error('usage: node git-context.mjs [--stable-prefix] [--prior receipt.json | --patch receipt.json | --spans receipt.json] <ref> <path> <selector> [<path> <selector> ...]');
   const requests=[];for(let i=0;i<args.length;i+=2)requests.push({path:args[i],selector:args[i+1]});
   const current=await gitContext(ref,requests,{offline});
   packet=deltaMode?contextDelta(current,prior,{patch,spans}):current;
  }
  // Keep the caller's selection order. Only move volatile top-level pins.
  if(stablePrefix){
   const {commit,priorCommit,...body}=packet;
   console.log(JSON.stringify({...body,commit,priorCommit}));
  }else console.log(JSON.stringify(packet));
 }catch(e){console.error(e.message);process.exitCode=1;}
}
