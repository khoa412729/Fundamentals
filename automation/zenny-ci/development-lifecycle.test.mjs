import {test} from 'node:test';
import assert from 'node:assert/strict';
import {verifyDevelopmentCI,REPO,WORKFLOW,GATE} from './development-lifecycle.mjs';
const head='a'.repeat(40),run={id:7,repository:{full_name:REPO},head_sha:head,workflow_id:WORKFLOW,head_branch:'main',event:'push',run_attempt:1,status:'completed',conclusion:'success'};
const job={id:8,run_id:7,head_sha:head,run_attempt:1,name:'validate',status:'completed',conclusion:'success',steps:[{name:'test',status:'completed',conclusion:'success'},{name:GATE,status:'completed',conclusion:'success'}]};
const jobs={total_count:1,jobs:[job]};
test('exact successful completion',()=>assert.equal(verifyDevelopmentCI(head,run,jobs).complete,true));
test('absent and active runs never complete',()=>{assert.equal(verifyDevelopmentCI(head,null,null).state,'WAITING_CI');assert.equal(verifyDevelopmentCI(head,{...run,status:'in_progress'},null).complete,false)});
test('failed run blocks completion',()=>assert.equal(verifyDevelopmentCI(head,{...run,conclusion:'failure'},null).state,'BLOCKED_CI'));
for(const delta of [{head_sha:'b'.repeat(40)},{event:'pull_request'},{event:'workflow_dispatch'},{run_attempt:2},{head_branch:'other'},{workflow_id:1},{repository:{full_name:'other/repo'}}])test('reject run '+JSON.stringify(delta),()=>assert.throws(()=>verifyDevelopmentCI(head,{...run,...delta},jobs)));
for(const delta of [{run_id:9},{head_sha:'b'.repeat(40)},{run_attempt:2},{conclusion:'failure'},{steps:[]},{steps:[...job.steps,job.steps[1]]},{steps:[...job.steps,{name:'failed',status:'completed',conclusion:'failure'}]}])test('reject job '+JSON.stringify(delta),()=>assert.throws(()=>verifyDevelopmentCI(head,run,{...jobs,jobs:[{...job,...delta}]})));
test('reject incomplete job list',()=>assert.throws(()=>verifyDevelopmentCI(head,run,{...jobs,total_count:2})));

import {createCompatibleRuntimeOS} from '../../agent-harness/runtime/compat.mjs';
test('current ACC facade uses same completion gate',()=>{const os=createCompatibleRuntimeOS({version:'1.1.4',sourceBlob:'7354e03fcdeb972693bef3f81389d3539b168ed6'});assert.equal(os.developmentCompletion(head,run,jobs).complete,true);assert.equal(os.developmentCompletion(head,null,null).complete,false);assert.equal(os.route('chạy ci xuyên repository').kind,'DENIED')});
