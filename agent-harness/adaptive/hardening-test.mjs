import {governed} from './governed.mjs';
async function runHardening(g=governed()){
 const out=[],test=async(name,f)=>{try{out.push({name,passed:!!await f()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=async f=>{try{await f();return false}catch{return true}};
 const r='khoa412729/Fundamentals',b='a'.repeat(40),id='edu-test',source={path:'agent-harness/unified/workspaces/education/causal-reasoning.md',ref:b,blob:b,repo:'other/repo'},t={id:'edu',domain:'education',mode:'read',source},gr={authorized:true,taskId:'edu',domain:'education',mode:'read',pins:[[r,source.path,b,b]]},p0=g.p.init(g.owner),p1=g.registerRead(p0,b,id,t,gr),p2=g.step(p1,b,id,'start',{id:'observe'},'read');
 await test('education extra source fields rejected before adapter',()=>reject(()=>g.educationRoute(p2,id,t,gr)));
 const o0=g.m.init(g.owner),o1=g.registerOps(o0,b,'ops-test'),o2=g.step(o1,b,'ops-test','start',{id:'observe'},'ops'),og={repo:r,goalId:'ops-test',taskId:'observe',authorized:true,accRead:true},rows=[['Setting','Value'],['Worker mode','PAUSE'],['Instruction','fixture'],['Last worker UTC','2026-12-08T15:48:06Z'],['Last worker status','OK'],['Processed transitions',0],['Deferred row errors',0]];
 await test('paused ACC not healthy',async()=> (await g.runOps(o2,'ops-test',og,async()=>rows)).status==='BLOCKED');
 await test('revoked ACC grant prevents adapter',async()=>{let calls=0;const denied=await reject(()=>g.runOps(o2,'ops-test',{...og,accRead:false},async()=>{calls++;return rows}));return denied&&calls===0});
 return out;
}
export {runHardening};
