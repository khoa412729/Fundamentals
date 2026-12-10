import importlib.util
import json
from pathlib import Path
import tempfile
p = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('native_rift_gate', p/'native_rift_gate.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
e = json.loads((p/'native-rift-gate-evidence.json').read_text())
r = e['receipt']
assert e['classification']=='ACTUAL_ISOLATED_NATIVE_EXECUTION'
assert gate.blob((p/'native_rift_gate.py').read_bytes())==e['adapterBlob']
assert r['repository']==gate.REPOSITORY and r['ref']==gate.REF and r['pins']==gate.PINS
assert r['execution']=='NATIVE_GATE_EXECUTED'
assert gate.verify_result(r['strictExit'],r['stdout'],r['stderr'])==r['verdict']==gate.EXPECTED
assert not r['allowBlocked'] and not r['releaseAuthorized'] and not r['domainSimulationExecuted']
assert r['additionalWorkerGets']==0
assert e['directNativeComparison']=={'strictExit':2,'diagnosticAllowBlockedExit':0,'identicalVerdict':True}
for code,out,err in [(0,r['stdout'],''),(2,'{"decision":"PASS","unresolved":[],"client_verified":0}',''),(2,r['stdout'],'unexpected'),(2,'not json','')]:
    try:
        gate.verify_result(code,out,err)
    except ValueError:
        pass
    else:
        raise AssertionError('false gate pass')
with tempfile.TemporaryDirectory() as tmp:
    try:
        gate.run(tmp)
    except (ValueError,OSError):
        pass
    else:
        raise AssertionError('missing input accepted')
print('RIFT NATIVE RECEIPT REPLAY PASS; actual strict exit 2, 4 blocked evidence items; offline negative guards; no native inputs in CI')
