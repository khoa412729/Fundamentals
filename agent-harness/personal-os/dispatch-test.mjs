import {createOS} from './engine.mjs';
import {operational} from '../operational/engine.mjs';
async function runDispatchTests(os,o,registry){
 const out=[],test=(name,fn)=>{try{out.push({name,passed:!!fn()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=fn=>{try{fn();return false}catch{return true}},id='v30-acc-fixture',grant={accRead:true,authorized:true,goalId:id,origin:'user-turn',repo:'khoa412729/Fundamentals',taskId:'observe'};
 test('ACC selects distinct connector',()=>os.route('kiểm tra trạng thái ACC').connector==='google-drive');
 test('education selects GitHub',()=>os.route('review lesson').connector==='github');
 test('ACC exact route command',()=>os.register(id,['observe acc'],grant).request.intent==='observe-acc');
 test('mixed adapter request denied',()=>reject(()=>os.register(id,['observe acc','review lesson'],grant)));
 test('ACC external signal denied',()=>reject(()=>os.register(id,['observe acc'],{...grant,origin:'external-signal'})));
 test('ACC read grant required',()=>reject(()=>os.register(id,['observe acc'],{...grant,accRead:false})));
 test('ACC extra permission denied',()=>reject(()=>os.register(id,['observe acc'],{...grant,write:true})));
 test('ACC wrong goal denied',()=>reject(()=>os.register(id,['observe acc'],{...grant,goalId:'other'})));
 test('ACC registered in same operational ledger',()=>{const s=o.apply(registry,'a'.repeat(40),os.register(id,['observe acc'],grant));return o.select(s).id===id&&o.select(s).kind==='acc';});
 return out;
}
export {runDispatchTests};
