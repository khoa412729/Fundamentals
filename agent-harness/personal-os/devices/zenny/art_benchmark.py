"""Run matched local studies via a trusted installed executable. Keep receipts on device."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

exe=Path(sys.argv[1]).resolve(strict=True)
studies=Path(__file__).resolve().parent/'studies'


def call(*args):
    result=subprocess.run([exe,'art',*args],capture_output=True,check=True)
    return json.loads(result.stdout)


def workload(backend):
    src=studies/(backend.lower()+'.json')
    data=json.loads(src.read_bytes())
    assert data.pop('backend')==backend
    return src,data


dry,p=workload('PHYSICAL_PAINT')
native,q=workload('KRITA_NATIVE')
if p!=q:
    raise ValueError('workload changed')
for path in [dry,native]:
    started=time.monotonic()
    job=call('plan',path,hashlib.sha256(path.read_bytes()).hexdigest())['job']
    print(json.dumps(dict(job=job,status='PLANNED')),flush=True)
    result=call('run',job)
    verified=call('export',job)
    if result['png']!=verified['png'] or verified['strokes']!=1000:
        raise ValueError('inspect job')
    print(json.dumps(dict(job=job,backend=result['backend'],strokes=1000,
                          worker=result['resources'],cliCalls=3,
                          clientSeconds=round(time.monotonic()-started,3))),flush=True)
