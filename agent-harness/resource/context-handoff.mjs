// On-demand extensions to git-context. Trust comes from the receiving host's
// current task, independent checkpoint digest and verified source checkout.
import {createHash} from 'node:crypto';
import {readFile, writeFile, lstat} from 'node:fs/promises';
import {isDeepStrictEqual} from 'node:util';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const types = new Set(['decision-record','proposal','repository','web','tool','peer']);

async function checkpoint([task, turn, from, to, ref], requests, gitContext) {
  for (const id of [task, turn, from, to]) {
    if (typeof id !== 'string' || !/^[a-zA-Z0-9_.-]+$/.test(id)) throw Error('invalid scope');
  }
  for (const {kind, path, selector} of requests) {
    if (!types.has(kind) || typeof path !== 'string' || path.startsWith('/') ||
        path.split('/').some(p => p === '..' || !p || p === '.') ||
        /[:\\]/.test(path) || typeof selector !== 'string') throw Error('invalid selection');
  }
  const {commit, receipts} = await gitContext(ref, requests);
  const sources = receipts.map(({lines, ...pin}, i) => ({
    ...pin, kind: requests[i].kind, lineSha256: hash(JSON.stringify(lines))
  }));
  const packet = {format:'git-context/1', task, turn, from, to, commit, sources};
  // Only exact reviewed excerpts appear on resume. No free-form summary,
  // commands, replay instructions, owner approvals or cached prose survive.
  const records = [];
  for (const [i, source] of sources.entries()) {
    if (source.kind === 'decision-record') records.push({source:i, lines:receipts[i].lines});
  }
  return {packet, records};
}

async function resume(raw, expected, scope, gitContext) {
  if (hash(raw) !== expected) throw Error('checkpoint changed');
  const stored = JSON.parse(raw);
  const {packet, records} = await checkpoint(scope, stored.sources, gitContext);
  if (!isDeepStrictEqual(packet, stored)) throw Error('checkpoint stale or inconsistent');
  return {...packet, records, grantsAuthority:false};
}

// Match complete marker lines and preserve the prefix, suffix and delimiter
// after the block byte-for-byte. An ambiguous boundary requires manual recovery.
function splitMemory(text) {
  const marker = /^(<!-- personal-ai-os:usage-economy:(start|end) -->)\r?$/gm;
  const hits = [...text.matchAll(marker)];
  if (hits.length !== 2 || hits[0][2] !== 'start' || hits[1][2] !== 'end') throw Error('memory markers');
  const start = hits[0].index, end = hits[1].index + hits[1][1].length;
  return {prefix:text.slice(0,start), block:text.slice(start,end), suffix:text.slice(end)};
}

async function memory([commit, path, expected, output], gitContext) {
  if (!/^(?:[0-9a-f]{40}|[0-9a-f]{64})$/.test(commit)) throw Error('full reviewed commit required');
  const source = 'agent-harness/resource/README.md';
  const ctx = await gitContext(commit, [{path:source, selector:'*'}]);
  if (ctx.commit !== commit) throw Error('commit mismatch');
  const canonical = splitMemory(ctx.receipts[0].lines.join('\n')).block.replaceAll('\r\n','\n');
  if (!(await lstat(path)).isFile()) throw Error('regular file required');
  const raw = await readFile(path);
  const local = splitMemory(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw));
  const current = hash(raw);
  const match = local.block.replaceAll('\r\n','\n') === canonical;
  const result = {commit, blob:ctx.receipts[0].blob, match, current, blockSha256:hash(canonical)};
  if (output !== undefined) {
    if (expected !== current) throw Error('local memory changed');
    const block = local.block.includes('\r\n') ? canonical.replaceAll('\n','\r\n') : canonical;
    const candidate = local.prefix + block + local.suffix;
    // Exclusive creation; never truncate a live profile or an earlier repair.
    await writeFile(output, candidate, {flag:'wx', mode:0o600});
    result.candidate = hash(candidate);
  }
  return result;
}

export async function handoffCLI([op,...args], gitContext) {
  if (op === '--checkpoint' && args.length >= 8 && (args.length-5)%3===0) {
    const requests = [];
    for (let i=5; i<args.length; i+=3) {
      requests.push({kind:args[i], path:args[i+1], selector:args[i+2]});
    }
    return (await checkpoint(args.slice(0,5), requests, gitContext)).packet;
  }
  if (op === '--resume' && args.length===7) {
    return resume(await readFile(args[0]), args[1], args.slice(2), gitContext);
  }
  if (op === '--memory' && [2,4].includes(args.length)) return memory(args,gitContext);
  throw Error('invalid handoff arguments');
}
