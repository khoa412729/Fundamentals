// Consume the length-prefixed stdout of git cat-file --batch. Never print a payload.
import inspect from '../personal-os/devices/zenny/Sensitive.cjs';

// Classify only for aggregate review. Magic bytes are hints, never format validation.
const hints = [
    ['image', /^(?:89504e470d0a1a0a|ffd8ff|47494638|52494646........57454250|00000100|424d)/],
    ['archive', /^(?:504b0304|504b0506|1f8b|377abcaf271c|52617221|fd377a585a00)/],
    ['document', /^(?:255044462d|d0cf11e0a1b11ae1)/],
    ['font', /^(?:774f4646|774f4632|4f54544f|00010000)/],
    ['media', /^(?:........66747970|4f676753|494433|52494646........57415645)/],
    ['compiled', /^(?:7f454c46|4d5a|0061736d|cafebabe|6465780a)/]
];

function classify(data, verdict) {
    if (verdict === 'UNSUPPORTED') {
        const prefix = data.subarray(0, 16).toString('hex');
        return hints.find(([, pattern]) => pattern.test(prefix))?.[0] ?? 'unknown';
    }
    if (verdict !== 'BLOCKED') return 'none';
    // Reuse the enforcement scanner to distinguish its highest applicable signal.
    if (inspect('', data, 'sensitive') === 'BLOCKED') return 'credential_pattern';
    if (inspect('', data, 'internal') === 'BLOCKED') return 'restricted_or_identifier';
    const text = data.toString('utf8').normalize('NFKC').replace(/[\u200b-\u200f\u2060\ufeff]/gu, '');
    const stripped = text.replace(/\b[\w.+-]{1,64}@([\w.-]+\.[a-z]{2,})\b/gi,
        (value, domain) => /(?:^|\.)(?:invalid|test|example|example\.(?:com|net|org))$/i.test(domain) ? ' ' : value);
    if (stripped !== text && inspect('', stripped) === 'CLEAN') return 'reserved_address_only';
    const masked = stripped.replace(/\b[\w.+-]{1,64}@[\w.-]+\.[a-z]{2,}\b/gi, ' ');
    return inspect('', masked) === 'CLEAN' ? 'address_pattern' : 'other_label_or_mixed';
}

let header = '', data = null, offset = 0, oid;
try {
    for await (const chunk of process.stdin) {
        let i = 0;
        while (i < chunk.length) {
            if (data === null) {
                const end = chunk.indexOf(10, i);
                header += chunk.toString('ascii', i, end < 0 ? chunk.length : end);
                if (end < 0) break;
                const match = /^([a-f0-9]{40}) blob (\d+)$/.exec(header);
                if (!match) throw Error();
                oid = match[1];
                data = Buffer.allocUnsafe(Number(match[2]));
                offset = 0;
                header = '';
                i = end + 1;
            }
            const size = Math.min(chunk.length - i, data.length - offset);
            chunk.copy(data, offset, i, i + size);
            offset += size;
            i += size;
            if (offset === data.length && i < chunk.length) {
                if (chunk[i++] !== 10) throw Error();
                const verdict = inspect('', data);
                const detail = process.argv[2] === '--triage' ? ' ' + classify(data, verdict) : '';
                process.stdout.write(oid + ' ' + verdict + detail + '\n');
                data = null;
            }
        }
    }
    if (header || data !== null) throw Error();
} catch {
    process.exitCode = 1;
}
