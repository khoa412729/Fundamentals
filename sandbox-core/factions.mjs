import {assertState,applyCommand} from './integration.mjs';

const ok=(v,m)=>{if(!v)throw Error(m)};
const id=x=>typeof x==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,47}$/.test(x)&&!["constructor","prototype","__proto__"].includes(x);
const text=x=>typeof x==="string"&&x.trim().length>0&&x.length<=1500;
const int=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
const has=(m,k)=>Object.hasOwn(m,k);
const copy=x=>JSON.parse(JSON.stringify(x));
const key=(kind,...p)=>"fac:"+kind+":"+p.join(":");
const npc=(s,x)=>id(x)&&x!==s.player&&has(s.actors,x);
const knows=(r,x)=>!!r&&(r.visibility==="public"||Array.isArray(r.knownBy)&&r.knownBy.includes(x));
const evidence=(s,src,x)=>typeof src==="string"&&src.length<=200&&has(s.facts,src)&&knows(s.facts[src],x)&&!s.facts[src].facType&&!["lw.tick","ah.change"].includes(s.facts[src].kind)&&s.facts[src].orgType!=="tick";
const rows=(s,t)=>Object.values(s.facts).filter(r=>r.facType===t).sort((a,b)=>a.revision-b.revision||a.id.localeCompare(b.id));
const get=(s,t,...p)=>has(s.facts,key(t,...p))?s.facts[key(t,...p)]:null;
function check(s,a,r){assertState(s,a);ok(r===s.revision,"stale faction revision")}
function write(s,a,r,records){
 check(s,a,r);ok(records.length>0,"empty faction transaction");
 const seen=new Set();
 for(const x of records){ok(!has(s.facts,x.id)&&!seen.has(x.id),"duplicate faction record");seen.add(x.id)}
 return applyCommand(s,a,{id:records[0].id,expectedRevision:r,authority:"gm",ops:records.map(x=>({type:"fact",record:{...copy(x),at:s.clock.minute,revision:s.revision+1}}))});
}
function group(s,g){
 const r=get(s,"group",g);ok(id(g)&&r?.facType==="group"&&r.group===g,"unknown faction");return r;
}
function active(s,g){group(s,g);return !get(s,"end",g)}
function memberMap(s,g,before=Infinity){
 const f=group(s,g),m=new Map(f.at<before?[[f.founder,f]]:[]);
 for(const r of rows(s,"member").filter(r=>r.group===g&&r.at<before)){
  if(r.action==="join")m.set(r.actor,r);else m.delete(r.actor);
 }
 return m;
}
function members(s,a,g){assertState(s,a);return active(s,g)?[...memberMap(s,g).keys()].sort():[]}
function witnessed(s,people){
 ok(Array.isArray(people)&&people.every(x=>x===s.player||npc(s,x)),"invalid witness");
 return [...new Set(people)];
}
function createFaction(s,a,{group:g,founder,name,kind="informal",source,witnesses=[],expectedRevision}){
 check(s,a,expectedRevision);
 ok(id(g)&&npc(s,founder)&&text(name)&&["informal","formal"].includes(kind)&&evidence(s,source,founder),"invalid faction or founding evidence");
 // "formal" describes an existing evidenced group; it grants no institutional power.
 ok(Array.isArray(witnesses),"witnesses array required");
 return write(s,a,expectedRevision,[{id:key("group",g),facType:"group",group:g,founder,name,kind,source,knownBy:witnessed(s,[founder,...witnesses])}]);
}
function changeMembership(s,a,{group:g,actor,action,source,witnesses=[],expectedRevision}){
 check(s,a,expectedRevision);ok(active(s,g)&&npc(s,actor)&&["join","leave"].includes(action)&&evidence(s,source,actor),"invalid membership evidence");
 const m=memberMap(s,g);ok(action==="join"?!m.has(actor):m.has(actor),"invalid membership transition");
 ok(!rows(s,"member").some(r=>r.group===g&&r.actor===actor&&r.source===source),"membership evidence already used");
 ok(Array.isArray(witnesses),"witnesses array required");
 return write(s,a,expectedRevision,[{id:key("member",g,actor,String(s.revision+1)),facType:"member",group:g,actor,action,source,knownBy:witnessed(s,[actor,...witnesses])}]);
}
function dissolveFaction(s,a,{group:g,expectedRevision}){
 check(s,a,expectedRevision);ok(active(s,g)&&memberMap(s,g).size===0,"only empty factions dissolve");
 return write(s,a,expectedRevision,[{id:key("end",g),facType:"end",group:g,knownBy:[]}]);
}
function recordPosition(s,a,{actor,issue,value,source,expectedRevision}){
 check(s,a,expectedRevision);ok(npc(s,actor)&&id(issue)&&int(value,-100,100)&&evidence(s,source,actor),"invalid position evidence");
 ok(!rows(s,"position").some(r=>r.actor===actor&&r.issue===issue&&r.source===source),"position evidence already used");
 return write(s,a,expectedRevision,[{id:key("position",actor,issue,String(s.revision+1)),facType:"position",actor,issue,value,source,knownBy:[actor]}]);
}
function position(s,actor,issue){
 const r=rows(s,"position").filter(r=>r.actor===actor&&r.issue===issue).at(-1);
 return r?{value:r.value,source:r.source}:null;
}
// Opinion overlap is descriptive, not actual consent or authority.
function factionView(s,a,g,issue){
 assertState(s,a);ok(id(issue),"invalid issue");
 const people=members(s,a,g),opinions=people.map(actor=>({actor,position:position(s,actor,issue)}));
 return {group:g,active:active(s,g),members:people,opinions,support:opinions.filter(r=>r.position?.value>0).length,oppose:opinions.filter(r=>r.position?.value<0).length,neutral:opinions.filter(r=>r.position?.value===0).length,unknown:opinions.filter(r=>r.position===null).length};
}
function network(s,a){
 assertState(s,a);
 const groups=rows(s,"group").filter(g=>active(s,g.group));
 const edges=[];
 for(let i=0;i<groups.length;i++)for(let j=i+1;j<groups.length;j++){
  const x=groups[i].group,y=groups[j].group,b=new Set(members(s,a,y)),shared=members(s,a,x).filter(k=>b.has(k));
  if(shared.length)edges.push({from:x,to:y,shared});
 }
 return {groups:groups.map(g=>({group:g.group,members:members(s,a,g.group)})),edges};
}
function representative(s,g,x){return active(s,g)&&memberMap(s,g).has(x)&&npc(s,x)}
function recordPact(s,a,{left,right,leftActor,rightActor,leftSource,rightSource,stance,witnesses=[],expectedRevision}){
 check(s,a,expectedRevision);ok(left!==right&&representative(s,left,leftActor)&&representative(s,right,rightActor)&&leftActor!==rightActor&&["cooperate","oppose","neutral"].includes(stance),"invalid pact participants");
 ok(evidence(s,leftSource,leftActor)&&evidence(s,rightSource,rightActor),"bilateral evidence required");
 const pair=[left,right].sort();
 ok(!rows(s,"pact").some(r=>r.groups[0]===pair[0]&&r.groups[1]===pair[1]&&(r.sources.includes(leftSource)||r.sources.includes(rightSource))),"pact evidence already used");
 ok(Array.isArray(witnesses),"witnesses array required");
 return write(s,a,expectedRevision,[{id:key("pact",...pair,String(s.revision+1)),facType:"pact",groups:pair,actors:[leftActor,rightActor],sources:[leftSource,rightSource],stance,knownBy:witnessed(s,[leftActor,rightActor,...witnesses])}]);
}
function pactView(s,a,left,right){
 assertState(s,a);group(s,left);group(s,right);
 const pair=[left,right].sort(),p=rows(s,"pact").filter(r=>r.groups[0]===pair[0]&&r.groups[1]===pair[1]).at(-1);
 return p&&active(s,left)&&active(s,right)?{stance:p.stance,actors:copy(p.actors),sources:copy(p.sources)}:null;
}
function openInitiative(s,a,{initiative,group:g,sponsor,issue,summary,source,closes,quorum,expectedRevision}){
 check(s,a,expectedRevision);
 ok(id(initiative)&&representative(s,g,sponsor)&&id(issue)&&text(summary)&&evidence(s,source,sponsor),"invalid initiative");
 const electorate=members(s,a,g);ok(electorate.length<=100&&int(quorum,1,electorate.length)&&int(closes,s.clock.minute+1,Number.MAX_SAFE_INTEGER),"invalid quorum/deadline");
 return write(s,a,expectedRevision,[{id:key("initiative",initiative),facType:"initiative",initiative,group:g,sponsor,issue,summary,source,closes,quorum,electorate,knownBy:electorate}]);
}
function initiativeOf(s,i){const r=get(s,"initiative",i);ok(id(i)&&r?.facType==="initiative","unknown initiative");return r}
function castBallot(s,a,{initiative,actor,vote,source,expectedRevision}){
 check(s,a,expectedRevision);const r=initiativeOf(s,initiative);
 ok(!get(s,"result",initiative)&&s.clock.minute<r.closes&&representative(s,r.group,actor)&&r.electorate.includes(actor)&&["support","oppose","abstain"].includes(vote)&&evidence(s,source,actor),"invalid or closed ballot");
 return write(s,a,expectedRevision,[{id:key("ballot",initiative,actor),facType:"ballot",initiative,actor,vote,source,knownBy:[actor]}]);
}
function tally(s,r){
 const electorate=new Set(r.electorate),end=get(s,"end",r.group);
 // Freeze eligibility at the exclusive deadline even if the GM tallies later.
 const dissolved=!!end&&end.at<r.closes;
 const current=new Set(dissolved?[]:memberMap(s,r.group,r.closes).keys());
 const ballots=rows(s,"ballot").filter(b=>b.initiative===r.initiative&&b.at<r.closes&&electorate.has(b.actor)&&current.has(b.actor));
 const support=ballots.filter(b=>b.vote==="support").length,oppose=ballots.filter(b=>b.vote==="oppose").length,abstain=ballots.filter(b=>b.vote==="abstain").length,participation=ballots.length;
 const status=dissolved?"dissolved":participation<r.quorum?"no_quorum":support>oppose?"supported":support<oppose?"opposed":"tied";
 return {support,oppose,abstain,participation,quorum:r.quorum,status};
}
function closeInitiative(s,a,{initiative,expectedRevision}){
 check(s,a,expectedRevision);const r=initiativeOf(s,initiative);
 ok(s.clock.minute>=r.closes||!active(s,r.group),"initiative not due");
 return write(s,a,expectedRevision,[{id:key("result",initiative),facType:"result",initiative,group:r.group,issue:r.issue,...tally(s,r),knownBy:[r.sponsor]}]);
}
// An explicit, witnessed report is a separate fact; never expose private ballots or hidden group membership.
function publishResult(s,a,{initiative,reporter,witnesses,summary,expectedRevision}){
 check(s,a,expectedRevision);const r=get(s,"result",initiative);
 ok(r?.facType==="result"&&npc(s,reporter)&&knows(r,reporter)&&text(summary),"invalid result disclosure");
 ok(Array.isArray(witnesses),"witnesses array required");
 const recipients=witnessed(s,[reporter,...witnesses]);
 return write(s,a,expectedRevision,[{id:key("report",initiative,String(s.revision+1)),facType:"report",initiative,reporter,summary,status:r.status,support:r.support,oppose:r.oppose,abstain:r.abstain,participation:r.participation,quorum:r.quorum,knownBy:recipients}]);
}
function institutionalReport(s,a){
 assertState(s,a);
 return rows(s,"report").filter(r=>knows(r,s.player)).map(r=>({initiative:r.initiative,summary:r.summary,status:r.status,support:r.support,oppose:r.oppose,abstain:r.abstain,participation:r.participation,quorum:r.quorum,at:r.at}));
}
export {createFaction,changeMembership,dissolveFaction,members,recordPosition,position,factionView,network,recordPact,pactView,openInitiative,castBallot,closeInitiative,publishResult,institutionalReport};
