import {governed} from './governed.mjs';
async function runHardening(g=governed()){
 const out=[],test=async(name,f)=>{try{out.push({name,passed:!!await f()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=async f=>{try{await f();return false}catch{return true}};
 const r='khoa412729/Fundamentals',b='a'.repeat(40),id='edu-test',source={path:'agent-harness/unified/workspaces/education/causal-reasoning.md',ref:b,blob:b,repo:'other/repo'},t={id:'edu',domain:'education',mode:'read',source},gr={authorized:true,taskId:'edu',domain:'education',mode:'read',pins:[[r,source.path,b,b]]},p0=g.p.init(g.owner),p1=g.registerRead(p0,b,id,t,gr),p2=g.step(p1,b,id,'start',{id:'observe'},'read');
 await test('education extra source fields rejected before adapter',()=>reject(()=>g.educationRoute(p2,id,t,gr)));
 await test('discovery lists only maintained capabilities',()=>g.registry().governed.map(x=>x.domain).join()==='engineering,education');
 await test('no legacy adapter dispatch',()=>!g.runOps&&!g.opsRoute);
 return out;
}
export {runHardening};
