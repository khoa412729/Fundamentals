import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {shortSoak} from './short-soak.mjs';
const e=JSON.parse(readFileSync(new URL('./short-soak-endpoint.json',import.meta.url),'utf8'));
const r=shortSoak(e);console.log(JSON.stringify(r));assert.equal(r.status,'SHORT_SOAK_PASS_PENDING_HOST_REVIEW');assert.equal(e.queueCounts.DONE+e.queueCounts.ERROR,98);assert.equal(e.queueCounts.PENDING??0,0);
