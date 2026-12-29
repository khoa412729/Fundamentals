// On-demand Git context receipt; not a runtime or an authorization layer.
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {TextDecoder} from 'node:util';
import {pathToFileURL} from 'node:url';

function git(cwd,args,input){
 return new Promise((resolve,reject)=>{
  const child=spawn('git',args,{cwd,stdio:['pipe','pipe','pipe']});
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

async function gitContext(ref,requests,{cwd=process.cwd()}={}){
 if(!ref||!requests.length)throw Error('ref and source selectors required');
 for(const {path,selector} of requests){
  if(!path||/[\r\n\0]/.test(path)||typeof selector!=='string')throw Error('invalid source request');
 }
 // Resolve once, including symbolic refs; never read worktree contents.
 const commit=(await git(cwd,['rev-parse','--verify','--end-of-options',ref+'^{commit}'])).toString().trim();
 const paths=[...new Set(requests.map(r=>r.path))];
 const response=await git(cwd,['cat-file','--batch'],paths.map(p=>commit+':'+p+'\n').join(''));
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

export {gitContext,select};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const [ref,...args]=process.argv.slice(2);
 try{
  if(args.length%2||!args.length)throw Error('usage: node git-context.mjs <ref> <path> <selector> [<path> <selector> ...]');
  const requests=[];for(let i=0;i<args.length;i+=2)requests.push({path:args[i],selector:args[i+1]});
  console.log(JSON.stringify(await gitContext(ref,requests)));
 }catch(e){console.error(e.message);process.exitCode=1;}
}
