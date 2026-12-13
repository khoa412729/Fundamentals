import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const base=readFileSync(process.argv[2]||new URL('../apps-script/Code-v1.1.8.gs',import.meta.url),'utf8');
const candidate=readFileSync(process.argv[3]||new URL('./Code-perf-candidate.gs',import.meta.url),'utf8');
const U={DigestAlgorithm:{SHA_256:'SHA_256'},Charset:{UTF_8:'UTF_8'},computeDigest:(_,s)=>[...createHash('sha256').update(s).digest()]};
function ctx(src){let c=vm.createContext({Utilities:U,console,assert});vm.runInContext(src,c);return c}
const fixture=String.raw`
const now='2026-12-13T12:00:00.000Z';
const row=(slot)=>monRow_(monId_('fund',slot,1),'fund',slot,slot,'EXCEPTION',{reservedGets:2,finishedUtc:slot,reason:'PERMANENT'});
const r1=row('2026-12-13T10:00:00.000Z'),r2=row('2026-12-13T10:30:00.000Z');
const a=relChunk_(relEmpty_(),'', [r1],now), b=relChunk_(JSON.parse(a[2]).after,a[3],[r2],now);
function probe(kind){
 let data=[REL_HEADER,a,b],reads=0,formulas=0;
 if(kind==='empty')data=[REL_HEADER];
 if(kind==='one')data=[REL_HEADER,a];
 if(kind==='badHash')data=[REL_HEADER,a,[...b.slice(0,3),'0'.repeat(64)]];
 if(kind==='badPrevious')data=[REL_HEADER,[...a.slice(0,3),'0'.repeat(64)],b];
 if(kind==='badHeader')data=[['bad','','',''],a,b];
 const sheet={getLastRow:()=>data.length,getRange:(r,c,n,w)=>({getValues:()=>{reads++;return data.slice(r-1,r-1+n).map(x=>x.slice(c-1,c-1+w))},getFormulas:()=>{formulas++;return Array.from({length:n},(_,i)=>Array.from({length:w},(_,j)=>kind==='formula'&&r+i===2&&j===2?'=1':''))}})};
 const book={getSheetByName:()=>sheet};
 try{const {sh,...tail}=relTail_(book,now);return {ok:true,tail,reads,formulas}}catch(e){return {ok:false,reads,formulas}}
}
`;
const old=ctx(base), next=ctx(candidate);vm.runInContext(fixture,old);vm.runInContext(fixture,next);
let n=0;
for(const k of ['empty','one','two','badHash','badPrevious','badHeader','formula']){
 const a=vm.runInContext('probe('+JSON.stringify(k)+')',old),b=vm.runInContext('probe('+JSON.stringify(k)+')',next);
 assert.equal(a.ok,b.ok,k);if(a.ok)assert.equal(JSON.stringify(a.tail),JSON.stringify(b.tail),k);
 if(k==='two'){assert.equal(a.reads,3);assert.equal(b.reads,2);assert.equal(a.formulas,3);assert.equal(b.formulas,2);}
 if(k.startsWith('bad')||k==='formula')assert.equal(b.ok,false,k);
 console.log('PASS '+k+' '+a.reads+'/'+a.formulas+' -> '+b.reads+'/'+b.formulas);n++;
}
vm.runInContext('selfTest()',next);
console.log('Archive performance equivalence '+n+'/'+n+' PASS');
