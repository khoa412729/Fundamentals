// Trusted sender for the existing portable_handoff.py packet format.
// The host owns the relay, job directory and the current destination lookup.
// No path or mutable attachment reaches the transport.
import {createHash} from 'node:crypto';
import {existsSync, readFileSync} from 'node:fs';
import {join} from 'node:path';
import {bindDisclosure, sameScope} from './disclosure.mjs';
import {recordAttempt} from './disclosure-claim.mjs';
import inspect from './devices/zenny/Sensitive.cjs';

const hash = input => createHash('sha256').update(input).digest('hex');

function checkedPacket(raw, recipient, packetPin, sourcePin, classification) {
  if (typeof raw !== 'string' || hash(raw) !== packetPin) throw Error();
  const p = JSON.parse(raw);
  if (!['poco','zenny'].includes(recipient) || p.recipient !== recipient ||
      !['txt','tsv'].includes(p.format) || typeof p.transfer !== 'string' ||
      !/^[a-f0-9]{32}$/.test(p.transfer) || typeof p.payload !== 'string') throw Error();
  const data = Buffer.from(p.payload, 'base64');
  // Rebuild the canonical envelope just like the Python receiver. This
  // checks duplicate keys, unexpected metadata and trailing bytes too.
  const expected = JSON.stringify({bytes:data.length,format:p.format,payload:data.toString('base64'),
    recipient,sha256:hash(data),transfer:p.transfer,version:1});
  if (raw !== expected || sourcePin !== p.sha256 ||
      inspect('report.'+p.format, data, classification) !== 'CLEAN') throw Error();
  const text = new TextDecoder('utf-8', {fatal:true,ignoreBOM:true}).decode(data);
  // Only plain values on this path. Preserve legitimate signed numerals.
  if (p.format === 'tsv' && text.split(/[\t\n\r]/).some(cell => {
    const start = cell.normalize('NFKC').replace(/^[\s"'\u200b-\u200f\u2060]+/u,'');
    return /^[=+@-]/.test(start) && !/^[+-]\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?%?\s*$/.test(start);
  })) throw Error();
  return text;
}

export function bindReport(plan, host) {
  const {scope, packet, packetSha256, sourceSha256} = plan;
  const {directory, observe, active, send, verify} = host;
  let text;
  try {
    if (scope.route !== 'portable-report' || typeof send !== 'function' ||
        typeof verify !== 'function') throw Error();
    text = checkedPacket(packet, scope.recipient, packetSha256, sourceSha256, scope.classification);
  } catch { throw Error('Unsupported or changed report'); }
  const pinned = Object.freeze({...scope});
  const claim = join(directory, 'report-'+hash(pinned.taskId));
  const identity = {binding:hash(JSON.stringify([pinned.taskId,pinned.route,pinned.account,
    pinned.destination,pinned.recipient,pinned.classification,packetSha256,sourceSha256]))};
  async function readback(handle) {
    // A previous connection may still expose a matching file. Confirm the
    // current route even if the receipt and all bytes match. The transport
    // still has to address the bound peer atomically during verification.
    if (!sameScope(pinned, await observe(pinned))) return false;
    return await verify(pinned,packetSha256,sourceSha256,handle) === true &&
      sameScope(pinned, await observe(pinned));
  }
  const binding = bindDisclosure(pinned, text, {
    observe, active,
    async send(bound) {
      recordAttempt(claim, identity);
      if (active(bound.taskId) !== true) throw Error();
      return send(bound,packet,packetSha256);
    },
    verify: (_bound, _text, handle) => readback(handle)
  });
  return Object.freeze({
    execute() {
      if (existsSync(claim)) return Promise.resolve({status:'RECONCILE'});
      return binding.execute();
    },
    cancel() {
      try {
        recordAttempt(claim,{...identity,cancelled:true});
        binding.cancel();
        return {status:'CANCELLED'};
      } catch { return {status:'RECONCILE'}; }
    },
    async reconcile() {
      try {
        if (readFileSync(claim,'utf8') === JSON.stringify(identity) &&
            await readback())
          return {status:'MATCHING_EFFECT'};
      } catch {}
      return {status:'RECONCILE'};
    }
  });
}
