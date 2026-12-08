import {runtimeBundle} from './bundle-verifier.mjs';
function runBundleTests(v,bundle,control){
 const out=[],test=(name,fn)=>{try{out.push({name,passed:!!fn()})}catch(e){out.push({name,passed:false,error:String(e)})}},reject=fn=>{try{fn();return false}catch{return true}},copy=x=>JSON.parse(JSON.stringify(x));
 test('all ten source modules verified',()=>v.verify(bundle)&&v.sources(bundle).length===10);
 test('independent control manifest matched',()=>JSON.stringify(v.manifest())===JSON.stringify(control.manifest));
 test('altered content denied',()=>{const x=copy(bundle);x.modules[0].content+=' ';return reject(()=>v.verify(x));});
 test('changed source blob denied',()=>{const x=copy(bundle);x.modules[0].blob='a'.repeat(40);return reject(()=>v.verify(x));});
 test('changed digest denied',()=>{const x=copy(bundle);x.modules[0].sha256='a'.repeat(64);return reject(()=>v.verify(x));});
 test('extra module denied',()=>{const x=copy(bundle);x.modules.push(x.modules[0]);return reject(()=>v.verify(x));});
 test('missing module denied',()=>{const x=copy(bundle);x.modules.pop();return reject(()=>v.verify(x));});
 test('reordered modules denied',()=>{const x=copy(bundle);x.modules.reverse();return reject(()=>v.verify(x));});
 test('wrong source release denied',()=>reject(()=>v.verify({...bundle,sourceCommit:'a'.repeat(40)})));
 test('manifest copy cannot alter verifier',()=>{const m=v.manifest();m[0].path='other';return v.verify(bundle);});
 return out;
}
export {runBundleTests};