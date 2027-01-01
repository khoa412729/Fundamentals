// Optional host-side binding for existing text adapters. Construct this closure
// in the trusted launcher, before handing off to an agent. Do not expose bind,
// the raw adapter, or a way to mint a binding to the untrusted caller.
// No provider, network, credential, or write capability is installed here.
import inspect from './devices/zenny/Sensitive.cjs';

const keys = ['taskId', 'route', 'account', 'destination', 'recipient', 'classification'];
const classes = new Set(['public', 'internal', 'personal', 'sensitive']);

function snapshot(scope) {
  if (!scope || Object.keys(scope).length !== keys.length) throw Error('Invalid disclosure scope');
  const values = {};
  for (const k of keys) {
    const field = Object.getOwnPropertyDescriptor(scope, k);
    const v = field?.value;
    if (typeof v !== 'string' || !v.trim() || v !== v.trim() || /[\u0000-\u001f\u007f]/.test(v))
      throw Error('Invalid disclosure identity');
    values[k] = v;
  }
  if (!classes.has(values.classification)) throw Error('Unsupported data class');
  return Object.freeze(values);
}

export function sameScope(bound, candidate) {
  const values = snapshot(candidate);
  return keys.every(k => values[k] === bound[k]);
}

export function bindDisclosure(scope, text, adapter) {
  const bound = snapshot(scope);
  if (typeof text !== 'string' || !text.length) throw Error('Expected an exact text payload');
  if (inspect('', text, bound.classification) !== 'CLEAN') throw Error('Unsafe disclosure');
  const {observe, send, verify, active} = adapter;
  if (![observe, send, verify, active].every(f => typeof f === 'function'))
    throw Error('Missing host operation');
  let state = 'READY';
  return Object.freeze({
    cancel() { if (state === 'READY' || state === 'CHECKING') state = 'CANCELLED'; },
    async execute() {
      if (state !== 'READY') return {status:state};
      state = 'CHECKING';
      try {
        // Observe from the service or app. No payload is passed for preflight.
        const observed = await observe(bound);
        if (!sameScope(bound, observed) || active(bound.taskId) !== true || state !== 'CHECKING') {
          if (state !== 'CANCELLED') state = 'STALE';
          return {status:state};
        }
        // Reserve before entering the adapter, including synchronous throws.
        // send must address the bound recipient atomically, never current focus.
        state = 'RECONCILE';
        const handle = await send(bound, text);
        if (await verify(bound, text, handle) === true) state = 'VERIFIED';
      } catch {
        if (state === 'CHECKING') state = 'UNVERIFIED';
      }
      return {status:state};
    },
  });
}
