// Runs the exported Personal AI OS checks; importing a self-test file alone runs nothing.
import {readFileSync} from 'node:fs';
import {createOS} from './engine.mjs';
import {catalogV3} from './catalog.mjs';
import {runV30Tests} from './self-test.mjs';
import {operational} from '../operational/engine.mjs';
import {runOperationalTests} from '../operational/self-test.mjs';
import {autonomous} from '../autonomous/engine.mjs';
import {persistentGoalEngine} from '../persistent-goals/engine.mjs';
import {runHardening} from '../adaptive/hardening-test.mjs';
import {runMWOTests} from '../orchestration/self-test.mjs';
import {runRTOTests} from '../resource/self-test.mjs';
import {runUPAHTests} from '../unified/self-test.mjs';
const p=persistentGoalEngine(),o=operational(),genesis=JSON.parse(readFileSync(new URL('../operational/snapshots/000.json',import.meta.url),'utf8'));
const suites={'personal-os':await runV30Tests(createOS(),o,autonomous(o,p),p,catalogV3(),genesis),operational:await runOperationalTests(o,genesis),adaptive:await runHardening(),orchestration:runMWOTests(),resource:await runRTOTests(),unified:runUPAHTests()};
for(const [suite,results] of Object.entries(suites)){
 const failed=results.filter(x=>!x.passed);console.log(JSON.stringify({suite,total:results.length,passed:results.length-failed.length,failed}));
 if(failed.length||!results.length)process.exitCode=1;
}
