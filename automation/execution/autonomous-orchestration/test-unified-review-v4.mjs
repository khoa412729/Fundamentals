import {unifiedReview} from './unified-review-v4.mjs';
const now=Date.parse('2026-12-13T08:20:26Z');
function tests(){
 const spec={id:"ACC-V4-TEST",objective:"UNIFIED_READONLY_REVIEW",expires:now+7200000};
 const assert=b=>{if(!b)throw Error("assert")};const reject=f=>{let x=false;try{f()}catch(_){x=true}assert(x)};
 const e=unifiedReview(),start=()=>e.init(spec,now);
 const health={version:"1.1.6",exception:"NONE",heartbeat:new Date(now).toISOString()},release={repo:"khoa412729/Fundamentals",version:"1.1.6",revision:20,sourceBlob:"935105b2281f70a78f95c92e52a5a77f54e4fac8",actualBlob:"935105b2281f70a78f95c92e52a5a77f54e4fac8",mainHead:"a".repeat(40)};
 const monitor={targets:[["fund","khoa412729/Fundamentals",445008838],["rift","khoa412729/Rift-suite",444998482]].map(([target,repository,workflowId])=>({target,repository,workflowId,branch:"main",status:"completed",conclusion:"success",runId:1,headSha:"b".repeat(40),ledgerState:"VERIFIED",observedUtc:new Date(now).toISOString()}))};
 const os={sourceBlob:"b3a47d1b2f731fa02730c12d84e3a31288f03dfb",compatReleaseBlob:release.sourceBlob,compatVersion:"1.1.6",mode:"SOURCE_ONLY"};
 const host=a=>({device:a,marker:"ACC-V4-"+a.toUpperCase()+"-READONLY",platform:a==="Zenny"?"Win32NT":"Linux",finished:true});
 const receipt=(s,value)=>({...s.active,status:"OK",observed:now,value});
 const step=(s,a,v)=>{s=e.reserve(s,a,now);return e.accept(s,receipt(s,v),now)};
 const after=()=>step(step(start(),"ACC_HEALTH",health),"GITHUB_RELEASE",release);
 const tests={
 "six observations with actual dependency ordering":()=>{let s=after();for(const [a,v] of [["POCO",host("POCO")],["ACC_MONITOR",monitor],["PERSONAL_OS_SOURCE",os],["Zenny",host("Zenny")]])s=step(s,a,v);assert(s.phase==="DONE"&&s.receipts.length===6)},
 "host cannot run before ACC and release":()=>reject(()=>e.reserve(start(),"Zenny",now)),
 "unknown action refused":()=>reject(()=>e.reserve(after(),"SHELL",now)),
 "one in-flight action":()=>reject(()=>e.reserve(e.reserve(start(),"ACC_HEALTH",now),"ACC_HEALTH",now)),
 "scope substitution denied":()=>{const s=e.reserve(start(),"ACC_HEALTH",now);reject(()=>e.accept(s,{...receipt(s,health),scope:"RDC"},now))},
 "wrong workflow rejected":()=>{const s=e.reserve(start(),"ACC_HEALTH",now);reject(()=>e.accept(s,{...receipt(s,health),id:"OTHER"},now))},
 "stale heartbeat denied":()=>reject(()=>step(start(),"ACC_HEALTH",{...health,heartbeat:new Date(now-900001).toISOString()})),
 "future heartbeat denied":()=>reject(()=>step(start(),"ACC_HEALTH",{...health,heartbeat:new Date(now+1).toISOString()})),
 "production exception holds":()=>reject(()=>step(start(),"ACC_HEALTH",{...health,exception:"ERROR"})),
 "wrong release pin denied":()=>reject(()=>step(step(start(),"ACC_HEALTH",health),"GITHUB_RELEASE",{...release,actualBlob:"x"})),
 "cross-device receipt denied":()=>reject(()=>step(after(),"POCO",host("Zenny"))),
 "unfinished process not proof":()=>reject(()=>step(after(),"Zenny",{...host("Zenny"),finished:false})),
 "failed CI observation denied":()=>reject(()=>step(after(),"ACC_MONITOR",{targets:monitor.targets.map(x=>({...x,conclusion:"failure"}))})),
 "monitor wrong repo denied":()=>reject(()=>step(after(),"ACC_MONITOR",{targets:monitor.targets.map(x=>({...x,repository:"other/repo"}))})),
 "monitor missing target denied":()=>reject(()=>step(after(),"ACC_MONITOR",{targets:[monitor.targets[0],monitor.targets[0]]})),
 "source compatibility not runtime claim":()=>reject(()=>step(after(),"PERSONAL_OS_SOURCE",{...os,mode:"LIVE_EXECUTION"})),
 "no duplicate action":()=>reject(()=>e.reserve(after(),"ACC_HEALTH",now)),
 "expired workflow refused":()=>reject(()=>e.reserve(start(),"ACC_HEALTH",spec.expires)),
 "hold terminates":()=>assert(e.ready(e.hold(start(),"OWNER_STOP")).length===0),
 "write objective denied":()=>reject(()=>e.init({...spec,objective:"SEND_ZALO"},now))
 };
 return Object.entries(tests).map(([name,f])=>{try{f();return {name,status:"PASS"}}catch(e){return {name,status:"FAIL",error:String(e)}}})
}
const report=tests();console.log(JSON.stringify(report,null,2));if(report.some(x=>x.status!=='PASS'))process.exitCode=1;
