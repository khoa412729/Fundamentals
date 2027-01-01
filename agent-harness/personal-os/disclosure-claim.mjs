import {openSync, closeSync, writeFileSync, fsyncSync} from 'node:fs';

// One durable claim in a private host-owned directory. Never replace another writer.
export function recordAttempt(path, data) {
  const fd = openSync(path, 'wx', 0o600);
  try {
    writeFileSync(fd, JSON.stringify(data));
    fsyncSync(fd);
  } finally { closeSync(fd); }
}
