import {test} from 'node:test';
import assert from 'node:assert/strict';
import {buildReport,loadInputs} from './report.mjs';
const [a,l,r]=loadInputs();
test('accepted baseline',()=>assert.deepEqual(buildReport(a,l,r),{host:{version:'2.0.0',status:'PASS_ACCEPTED_TECHNICAL_SCOPE'},worker:{version:'1.1.1',revision:15,evidence:'accepted snapshot, not live telemetry'},registry:{revision:34,reviewId:'acc-v2-unified-operations-review',status:'COMPLETED'},rift:{empiricalValidationRequired:false,productReleaseAuthorized:false}}));
for(const [name,args] of [['missing acceptance',[null,l,r]],['worker mismatch',[a,{...l,revision:16},r]],['registry mismatch',[a,l,{...r,revision:35}]],['missing review',[a,l,{...r,jobs:[]}]],['Rift scope mismatch',[{...a,ownerScope:{...a.ownerScope,riftClientExperimentsRequired:true}},l,r]]])test(name,()=>assert.throws(()=>buildReport(...args)));
