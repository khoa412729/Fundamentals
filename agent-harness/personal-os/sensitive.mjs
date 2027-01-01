import {readFileSync} from 'node:fs';
import inspect from './devices/zenny/Sensitive.cjs';

try {
  const [name] = process.argv.slice(2);
  const data = readFileSync(0);
  if (name === '--batch') {
    const rows = JSON.parse(data.toString('utf8'));
    const verdicts = rows.map(({name, base64}) => {
      const bytes = Buffer.from(base64, 'base64');
      if (bytes.toString('base64') !== base64) throw Error();
      return inspect(name, bytes);
    });
    console.log(JSON.stringify(verdicts));
  } else {
    const status = inspect(name, data);
    console.log(status);
    process.exitCode = ['CLEAN', 'BLOCKED', 'UNSUPPORTED'].indexOf(status);
  }
} catch {
  console.log('INVALID_INPUT');
  process.exitCode = 2;
}
