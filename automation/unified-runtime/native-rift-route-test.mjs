import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createUnifiedRuntime} from './observe.mjs';
const r=createUnifiedRuntime(JSON.parse(readFileSync(new URL('./v2-accepted-release.json',import.meta.url),'utf8')));
const x=r.route('kiểm tra cổng nghiệp vụ Rift');
assert.equal(x.kind,'HOST_NATIVE_READ');assert.equal(x.mode,'read');assert.equal(x.requiresFreshGrant,true);assert.equal(x.requiresPinnedInputs,true);assert.equal(x.releaseAuthorized,false);assert.equal(x.dispatch,false);
assert.equal(r.route('check rift domain gate').id,x.id);assert.equal(r.route('chạy ci xuyên repository').kind,'DENIED');
console.log('RIFT NATIVE ROUTE PASS: host-only descriptor, no automatic execution');
