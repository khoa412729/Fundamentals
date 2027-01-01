// Replays the whole registry chain and checks that ACC, retired on 25 December 2026, stays history only.
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {operational} from './engine.mjs';
import {createOS} from '../personal-os/engine.mjs';
const text=n=>readFileSync(new URL(n,import.meta.url),'utf8'),blob=t=>createHash('sha1').update('blob '+Buffer.byteLength(t)+'\0').update(t).digest('hex');
const o=operational(),os=createOS(),texts=readdirSync(new URL('snapshots/',import.meta.url)).sort().map(n=>text('snapshots/'+n)),chain=texts.map(t=>JSON.parse(t)),registry=JSON.parse(text('registry.json'));
const results=[];
function test(name,fn){try{fn();results.push({name,passed:true})}catch(e){results.push({name,passed:false,error:String(e)})}}
const finish=chain.findIndex(s=>s.event?.op==='finish'&&s.event.id==='acc-v2-unified-operations-review'),job=chain[finish-1].jobs.find(j=>j.id==='acc-v2-unified-operations-review'),grant=id=>({...job.grant,taskId:id});
test('every snapshot follows from the one before',()=>{for(let i=1;i<chain.length;i++)assert.ok(o.verifyLink(chain[i-1],blob(texts[i-1]),chain[i]),'snapshot '+i)});
test('registry is the last snapshot',()=>assert.equal(text('registry.json'),texts.at(-1)));
test('a changed ACC receipt is rejected',()=>{const event=structuredClone(chain[finish].event);event.receipt.result.decision='CHANGED';assert.throws(()=>o.apply(chain[finish-1],blob(texts[finish-1]),event))});
test('no new unified operations job',()=>{const id='another-unified-review';assert.throws(()=>o.apply(registry,blob(texts.at(-1)),{op:'register',id,priority:10,request:{...job.request,id},grant:grant(id)}),/retired/)});
test('ACC requests have no route',()=>{for(const t of ['observe acc','kiểm tra trạng thái ACC'])assert.equal(os.route(t).kind,'UNSUPPORTED')});
test('ACC requests cannot be registered',()=>{const id='new-acc-job';assert.throws(()=>os.register(id,['observe acc'],{accRead:true,authorized:true,goalId:id,origin:'user-turn',repo:'khoa412729/Fundamentals',taskId:'observe'}))});
test('old register commands verify but cannot be submitted even to their original base',()=>{
 for(const id of ['v21-acc-health','v30-domain-review','acc-v2-unified-operations-review']){
  const i=chain.findIndex(s=>s.event?.op==='register'&&s.event.id===id);
  assert.ok(i>0);
  assert.throws(()=>o.apply(chain[i-1],blob(texts[i-1]),chain[i].event),/retired/);
 }
});
test('bootstrap omits terminal and retired work while preserving active context',()=>{
 const view=i=>os.bootstrapView(chain[i],{path:'agent-harness/operational/registry.json',ref:'a'.repeat(40),blob:blob(texts[i])});
 const last=view(chain.length-1);
 assert.deepEqual(last.active,[]);
 assert.ok(!Object.hasOwn(last.packet.packet.fields,'event'));
 for(const id of ['v21-acc-health','v30-domain-review','acc-v2-unified-operations-review']){
  const i=chain.findIndex(s=>s.event?.op==='register'&&s.event.id===id);
  assert.ok(!JSON.stringify(view(i)).includes(id));
 }
 const i=chain.findIndex(s=>s.event?.op==='start'&&s.event.id==='v21-lesson-review');
 assert.ok(view(i).active.some(j=>j.id==='v21-lesson-review'));
 assert.equal(view(i).packet.packet.fields.event.id,'v21-lesson-review');
});
console.log(JSON.stringify({total:results.length,passed:results.filter(x=>x.passed).length,failed:results.filter(x=>!x.passed)}));
if(results.some(x=>!x.passed))process.exitCode=1;
