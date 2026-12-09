import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const need=(ok,msg)=>{if(!ok)throw Error(msg)};
const utc=s=>typeof s==='string'&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s;
const slot=s=>Math.floor(Date.parse(s)/300000);
const n=x=>{need(typeof x==='string'&&/^\d+$/.test(x)&&Number.isSafeInteger(Number(x)),'invalid counter');return Number(x)};
const labels=['Runtime version','Worker observed UTC','Active monitor rows','Archived chunks','Archived attempts','Reserved GETs UTC day','Fundamentals latest','Rift-suite latest','Daily task status','Archive status','Exception inbox','Soak first UTC','Soak last UTC','Soak observed cycles','Soak gap count','Soak status','Queue rows','Archive audit','Soak exception cycles'];
const opsLabels=['Setting','Worker mode','Instruction','Last worker UTC','Last worker status','Processed transitions','Deferred row errors',null,'Monitor mode','Monitor status','Task mode','Task status','Reliability mode','Reliability status'];
function parse(s){
 need(s?.repository==='khoa412729/Fundamentals'&&s.workbookId==='1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ'&&s.release?.version==='1.0.0'&&s.release.revision===13&&s.release.sourceBlob==='c0372a754e2db3c7c34a6c14bb36a0b74271493e','release/workbook mismatch');
 need(Array.isArray(s.health)&&s.health.length===labels.length&&s.health.every((r,i)=>Array.isArray(r)&&r.length===2&&r[0]===labels[i]),'health schema');
 need(Array.isArray(s.ops)&&s.ops.length===opsLabels.length&&s.ops.every((r,i)=>Array.isArray(r)&&(opsLabels[i]===null?r.length===0:r.length===2&&r[0]===opsLabels[i])),'ops schema');
 const h=Object.fromEntries(s.health),o=Object.fromEntries(s.ops.filter(r=>r.length));
 const first=h['Soak first UTC'],last=h['Soak last UTC'],worker=o['Last worker UTC'];
 need(h['Runtime version']==='1.0.0'&&utc(first)&&utc(last)&&utc(worker)&&h['Worker observed UTC']===last&&Date.parse(first)<=Date.parse(last)&&Date.parse(worker)>=Date.parse(last)&&Date.parse(worker)-Date.parse(last)<300000,'incoherent observation timestamps');
 const cycles=n(h['Soak observed cycles']),gaps=n(h['Soak gap count']),exceptions=n(h['Soak exception cycles']);
 need(cycles>=1&&cycles+gaps===slot(last)-slot(first)+1,'cumulative slot continuity');
 const audit=h['Archive audit'],auditAt=typeof audit==='string'&&audit.startsWith('FULL_CHAIN_VERIFIED ')?audit.slice(20):'';
 const clean=h['Exception inbox']==='NONE'&&h['Fundamentals latest']==='SUCCESS'&&h['Rift-suite latest']==='SUCCESS'&&o['Worker mode']==='RUN'&&o['Monitor mode']==='ON'&&o['Task mode']==='ON'&&o['Reliability mode']==='ON'&&o['Last worker status']==='OK'&&String(o['Deferred row errors'])==='0'&&['ARCHIVE_READY','ARCHIVE_VERIFIED_6'].includes(h['Archive status'])&&h['Archive status']===o['Reliability status']&&h['Daily task status']===o['Task status']&&/ COMPLETED$/.test(h['Daily task status'])&&utc(auditAt)&&Date.parse(auditAt)<=Date.parse(last)&&Date.parse(last)-Date.parse(auditAt)<3600000;
 return {first,last,worker,cycles,gaps,exceptions,clean,queue:n(h['Queue rows']),active:n(h['Active monitor rows'])};
}
export function assess(base,end){
 const a=parse(base),b=parse(end);
 need(a.clean,'anchor is not clean');need(a.first===b.first&&Date.parse(b.last)>=Date.parse(a.last)&&b.cycles>=a.cycles&&b.gaps>=a.gaps&&b.exceptions>=a.exceptions,'reset or counter rollback');
 const elapsedMs=Date.parse(b.last)-Date.parse(a.last),cycles=b.cycles-a.cycles,gaps=b.gaps-a.gaps,exceptions=b.exceptions-a.exceptions;
 need(cycles+gaps===slot(b.last)-slot(a.last),'window slot continuity');
 const status=exceptions>0||gaps>12||!b.clean||b.queue>=900||b.active>=4500?'REVIEW_REQUIRED':elapsedMs>=86400000&&cycles>=276?'PASS_OBSERVED_COUNTER_WINDOW':'COLLECTING';
 return {status,anchorUtc:a.last,endUtc:b.last,earliest24hUtc:new Date(Date.parse(a.last)+86400000).toISOString(),elapsedMs,cycles,gaps,exceptions,originalExceptionCycles:b.exceptions,anchorExcluded:true,scope:'observed aggregate counter window only; not continuous uptime or native soak PASS'};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const read=p=>JSON.parse(readFileSync(p,'utf8'));
 console.log(JSON.stringify(assess(read(process.argv[2]),read(process.argv[3])),null,2));
}
