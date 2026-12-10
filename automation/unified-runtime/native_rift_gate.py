"""Host-only adapter for one pinned Rift native gate. No domain engine copy or network."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

REPOSITORY = 'khoa412729/Rift-suite'
REF = '61f4dca16caa202c73925f9608a6fe8a0a3ca0e1'
PINS = {
    'yi-lab/yilab/quality.py': 'f751f42311e7754fedad029d509538c252b3908f',
    'yi-lab/quality/debt.json': '824934d7ff33e0786af762d2f9909fc184fc5b15',
    'yi-lab/quality/evidence.json': '5ccc39d4d4e56784a192d73cae62a543ca7ec5d6',
}
EXPECTED = {'decision': 'BLOCKED', 'unresolved': ['B01', 'B02', 'B03', 'B04'], 'client_verified': 0}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()

def verified_inputs(root):
    root = Path(root).resolve(strict=True)
    data = {}
    for name, pin in PINS.items():
        p = root / name
        require(p.resolve(strict=True).is_relative_to(root) and p.is_file() and not p.is_symlink(), 'invalid source path: ' + name)
        require(p.stat().st_size <= 128000, 'input size cap: ' + name)
        raw = p.read_bytes()
        require(len(raw) <= 128000 and blob(raw) == pin, 'source pin mismatch: ' + name)
        data[name] = raw
    return data

def verify_result(code, stdout, stderr):
    require(type(code) is int and code == 2, 'strict gate exit mismatch')
    require(isinstance(stdout, str) and len(stdout) <= 8192 and stderr == '', 'unexpected native output')
    result = json.loads(stdout)
    require(result == EXPECTED, 'unexpected domain gate result')
    return result

def run(root):
    data = verified_inputs(root)
    with tempfile.TemporaryDirectory(prefix='acc-rift-gate-') as folder:
        base = Path(folder)
        for name, raw in data.items():
            p = base / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
        # Execute only the verified snapshot bytes; never pass --allow-blocked.
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'TEMP', 'TMP') if k in os.environ}
        result = subprocess.run([sys.executable, '-I', '-B', str(base / 'yi-lab/yilab/quality.py')], cwd=base / 'yi-lab', env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', timeout=15, check=False)
        verdict = verify_result(result.returncode, result.stdout, result.stderr)
    return {'repository': REPOSITORY, 'ref': REF, 'pins': PINS, 'execution': 'NATIVE_GATE_EXECUTED', 'strictExit': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr, 'verdict': verdict, 'python': '.'.join(map(str, sys.version_info[:3])), 'allowBlocked': False, 'releaseAuthorized': False, 'domainSimulationExecuted': False, 'additionalWorkerGets': 0}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', help='Verified local Rift checkout or exact pinned snapshot root')
    args = p.parse_args()
    try:
        receipt = run(args.root)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({'execution': 'FAILED_CLOSED', 'errorClass': type(exc).__name__}))
        return 1
    print(json.dumps(receipt, indent=2))
    return receipt['strictExit']

if __name__ == '__main__':
    raise SystemExit(main())
