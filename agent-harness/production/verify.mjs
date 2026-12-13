import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {runtimeProfile} from '../runtime/compat.mjs';
import {createRuntimeOS} from '../runtime/engine.mjs';
import {operational} from '../operational/engine.mjs';
const dir=dirname(fileURLToPath(import.meta.url)),root=resolve(dir,'../..');
const read=p=>readFileSync(resolve(dir,p),'utf8'),json=p=>JSON.parse(read(p));
const blob=p=>{const b=readFileSync(resolve(root,p));return createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')};
const inv=json('inventory.json'),catalog=json('catalog.json'),admin=json('evidence/admin-source.json'),intent=json('evidence/intent.json'),sub=json('evidence/submission.json');
const results=[];
function test(name,fn){try{assert.ok(fn());results.push({name,passed:true})}catch(e){results.push({name,passed:false,error:String(e)})}}
test('265 baseline blob entries unique',()=>inv.assets.length===265&&new Set(inv.assets.map(x=>x.path)).size===265);
test('method IDs complete',()=>inv.methods.flatMap(x=>x.ids).sort().join(',')===Array.from({length:13},(_,i)=>'M'+String(i+1).padStart(2,'0')).join(','));
test('all six method pins match',()=>inv.methods.every(x=>blob(x.path)===x.blob));
test('three upstream pins reference only',()=>inv.submodules.length===3&&inv.submodules.every(x=>x.status.includes('not installed')));
test('four domain routes unique',()=>catalog.routes.length===4&&new Set(catalog.routes.map(x=>x.domain)).size===4);
// Historical catalog pins refer to immutable source snapshots, not mutable current READMEs.
const historicalCatalogPaths={
 'automation/release.json':'automation/github-bridge/evidence/release-v0.6-revision8.json',
 'portable-ai-context/04_methodologies/README.md':'agent-harness/production/evidence/catalog-methodologies-readme.md',
 'ai-skills/README.md':'agent-harness/production/evidence/catalog-ai-skills-readme.md'
};
test('catalog historical source pins verified',()=>catalog.routes.every(r=>r.sourcePins.every(x=>blob(historicalCatalogPaths[x.path]??x.path)===x.blob)));
test('current ACC release independently validated',()=>{const r=json('../../automation/release.json');runtimeProfile(r);return blob('automation/apps-script/'+r.source)===r.sourceBlob&&r.revision>=8;});
test('existing v3.1 adapter unchanged',()=>blob('agent-harness/runtime/adapter.mjs')===intent.adapterBlob);
test('existing runtime route reused',()=>createRuntimeOS().route('chạy kiểm tra acc').command==='WF_SYSTEM_CHECK');
test('v3.0 registry historical snapshot retained',()=>blob('agent-harness/operational/snapshots/030.json')==='2f5de3c35eed523cde7c95835a337d07569a1c5f');
test('current registry valid with preserved historical jobs',()=>{const p='agent-harness/operational/',s=json('../operational/registry.json'),old=json('../operational/snapshots/030.json'),o=operational();return s.revision>=30&&o.validate(s)&&blob(p+'registry.json')===blob(p+'snapshots/'+String(s.revision).padStart(3,'0')+'.json')&&JSON.stringify(s.history)===JSON.stringify(old.history)&&JSON.stringify(s.jobs.slice(0,old.jobs.length))===JSON.stringify(old.jobs);});
test('ACC source retained',()=>blob('automation/apps-script/Code-v0.6.gs')==='fb97878fe4f2b636df6ac7d908ef2bbd128d36ca');
const edu=read('outputs/education.md'),adm=read('outputs/administration.md');
test('source link resolves',()=>existsSync(resolve(dir,'outputs/../../unified/workspaces/education/causal-reasoning.md'))&&edu.includes('(../../unified/workspaces/education/causal-reasoning.md)'));
test('five stage timing total',()=>[2,4,4,6,4].reduce((a,b)=>a+b,0)===20&&edu.includes('diagnostic 2 + worked example 4 + controlled 4 + guided 6 + transfer 4 = 20'));
test('controlled matching answer key',()=>['C1–c','C2–a','C3–b'].every(x=>edu.includes(x)));
test('transfer prompts distinct and keyed',()=>['T1.','T2.','T1 acceptable chain','T2 acceptable chain'].every(x=>edu.includes(x)));
test('no official grading claim',()=>edu.includes('not an IELTS band score')&&edu.includes('not yet measured'));
test('source records complete',()=>admin.records.length===34&&admin.records.every((r,i)=>r.sourceRow===i+2));
test('every historical source row rendered',()=>admin.records.every(r=>adm.includes('| '+r.sourceRow+' |')));
test('no invented completion',()=>admin.records.every(r=>r.completion==='UNVERIFIED')&&adm.includes('Không thể kết luận tỷ lệ hoàn thành'));
test('duplicate/missing source identifiers noted',()=>adm.includes('STT 10')&&adm.includes('Dòng 29'));
test('submission identity',()=>sub.id===intent.intent.commands[0].id&&sub.command==='WF_SYSTEM_CHECK'&&sub.row===80&&sub.status==='PENDING');
if(existsSync(resolve(dir,'evidence/terminal.json'))){
 const e=json('evidence/terminal.json');
 test('live receipt exact ID and verified output',()=>e.verified.status==='VERIFIED'&&e.verified.receipts[0].id===sub.id&&e.verified.receipts[0].result.outcome==='COMPLETED');
 test('live time after submit',()=>Date.parse(e.verified.receipts[0].processedUtc)>=Date.parse(sub.submittedUtc));
 test('operations artifact delivered',()=>existsSync(resolve(dir,'outputs/operations.md'))&&read('outputs/operations.md').includes(sub.id));
}
console.log(JSON.stringify({classification:'production structural/integrity checks; not independent semantic review',total:results.length,passed:results.filter(x=>x.passed).length,failed:results.filter(x=>!x.passed)}));if(results.some(x=>!x.passed))process.exitCode=1;
