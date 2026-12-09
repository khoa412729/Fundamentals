import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
import {pathToFileURL} from 'node:url';
import {assess} from './soak-window.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const need=(ok,msg)=>{if(!ok)throw Error(msg)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const source=readFileSync(new URL('../apps-script/Code-v1.0.gs',import.meta.url),'utf8');
const baseline=read('./soak-baseline.json'),prior=read('./recovery-evidence.json'),anchor=Date.parse(Object.fromEntries(baseline.health)['Soak last UTC']);
const historical=[...prior.archiveRows.flatMap(r=>JSON.parse(r[2]).rows),...prior.activeRows];
export function shortSoak(end){
 const long=assess(baseline,end),h=Object.fromEntries(end.health),o=Object.fromEntries(end.ops.filter(x=>x.length));
 need(createHash('sha1').update('blob '+Buffer.byteLength(source)+'\0').update(source).digest('hex')===baseline.release.sourceBlob,'source pin');
 need(Array.isArray(end.monitor)&&end.monitor.length<=5001&&Array.isArray(end.archive)&&end.archive.length<=2001,'ledger bounds');
 const ctx=vm.createContext({s:end,now:o['Last worker UTC'],console,Utilities:{DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,x)=>Array.from(createHash('sha256').update(x).digest(),b=>b>127?b-256:b)}});
 vm.runInContext(source,ctx);
 const v=JSON.parse(vm.runInContext('(()=>{monAssert_(JSON.stringify(s.monitor[0])===JSON.stringify(MON_HEADERS)&&JSON.stringify(s.archive[0])===JSON.stringify(REL_HEADER));let seed=relEmpty_(),previous="",all=[];for(const row of s.archive.slice(1)){monAssert_(row[1]===previous);const c=relDecode_(row,now);monAssert_(JSON.stringify(c.before)===JSON.stringify(seed));seed=c.after;previous=row[3];all.push(...c.rows)}const active=s.monitor.slice(1),full=monValidate_([...all,...active],now),tail=monValidate_(active,now,seed.total?seed:null);monAssert_(full.reserved===tail.reserved&&JSON.stringify(Array.from(full.last))===JSON.stringify(Array.from(tail.last)));return JSON.stringify({rows:[...all,...active],archived:all.length,reserved:full.reserved})})()',ctx));
 need(same(v.rows.slice(0,historical.length),historical),'historical prefix changed');
 need(v.rows.length===Number(h['Active monitor rows'])+Number(h['Archived attempts'])&&v.archived===Number(h['Archived attempts'])&&end.monitor.length-1===Number(h['Active monitor rows'])&&end.archive.length-1===Number(h['Archived chunks'])&&v.reserved===Number(h['Reserved GETs UTC day']),'dashboard/ledger mismatch');
 const post=v.rows.filter(r=>Date.parse(r[2])>anchor),last=Date.parse(long.endUtc);
 const expected=[];for(let t=(Math.floor(anchor/1800000)+1)*1800000;t+300000<=last;t+=1800000)expected.push(new Date(t).toISOString());
 const pairs=expected.filter(slot=>['fund','rift'].every(k=>post.some(r=>r[1]===k&&r[2]===slot&&r[4]==='VERIFIED'&&JSON.parse(r[5]).outcome==='SUCCESS')));
 const bad=post.some(r=>r[4]!=='VERIFIED'||JSON.parse(r[5]).outcome!=='SUCCESS');
 const queueUnchanged=String(h['Queue rows'])===String(Object.fromEntries(baseline.health)['Queue rows']);
 const blocked=long.status==='REVIEW_REQUIRED'||long.gaps!==0||long.exceptions!==0||bad||!queueUnchanged||v.reserved>240||expected.length!==pairs.length;
 const status=blocked?'REVIEW_REQUIRED':long.elapsedMs>=7200000&&long.cycles>=24&&pairs.length>=4?'SHORT_SOAK_PASS_PENDING_HOST_REVIEW':'COLLECTING';
 return {status,anchorUtc:long.anchorUtc,endUtc:long.endUtc,earliest2hUtc:new Date(anchor+7200000).toISOString(),elapsedMs:long.elapsedMs,cycles:long.cycles,gaps:long.gaps,exceptions:long.exceptions,monitorPairs:pairs.length,expectedPairs:expected.length,originalExceptionCycles:long.originalExceptionCycles,queueUnchanged,ledgerVerified:true,longSoak:long.status,scope:'Short observed window only; host must verify fresh readback, queue/checkpoint continuity, no intervention, source/control continuity and authorize guarded deployment. No automatic promotion.'};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(shortSoak(JSON.parse(readFileSync(process.argv[2],'utf8'))),null,2));
