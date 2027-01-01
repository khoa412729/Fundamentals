// Consume the length-prefixed stdout of git cat-file --batch. Never print a payload.
import inspect from '../personal-os/devices/zenny/Sensitive.cjs';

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
                process.stdout.write(oid + ' ' + inspect('', data) + '\n');
                data = null;
            }
        }
    }
    if (header || data !== null) throw Error();
} catch {
    process.exitCode = 1;
}
