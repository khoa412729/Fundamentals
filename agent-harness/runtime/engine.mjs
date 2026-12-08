import {createOS} from '../personal-os/engine.mjs';
import {runtimeAdapter} from './adapter.mjs';
function createRuntimeOS(){const os=createOS(),acc=runtimeAdapter();return {...os,route:text=>acc.route(text)??os.route(text),runtime:acc};}
export {createRuntimeOS};
