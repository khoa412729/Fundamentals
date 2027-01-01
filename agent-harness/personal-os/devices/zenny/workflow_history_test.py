"""Check preserved historical evidence without launching a worker."""
import hashlib
import json
from pathlib import Path
import tempfile
from workflow_history import archive, scan


def write(path, data):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rejected(fn):
    try:
        fn()
    except (ValueError, OSError):
        return
    raise AssertionError("Expected to fail closed")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    data = root / "old"
    data.mkdir()
    out = root / 'archive'
    rid = 'a' * 32
    job = data / ('apps-job-' + rid)
    receipt = job / 'dispatch-isolated-receipt.json'
    pin = write(receipt, dict(status='STOPPED_NO_REPLAY'))
    state = data / ('workflow-' + rid) / 'state.json'
    row = dict(status="BLOCKED_RECONCILIATION", controller="v37-restricted",
               recipe_sha256=write(state.with_name('recipe.json'), dict(recipe="document_bundle")),
               stages=[dict(job_id=rid, status="UNCERTAIN_NO_REPLAY", receipt_sha256=pin,
                            receipt="../../ignored")])
    write(state, row)
    result = archive(data, out)
    assert result == dict(states=dict(uncertainNoReplay=1), workflows=1, matchedStageReceipts=1)
    assert archive(data, out) == result
    write(receipt, {})
    rejected(lambda: archive(data, out))
    rejected(lambda: archive(data, root / "bad"))
    assert not (root / "bad").exists()
    row["stages"][0]["job_id"] = "../outside"
    write(state, row)
    rejected(lambda: scan(data))
    data.rename(root / "disconnected")
    assert scan(out, archived=True)[1] == result
    write(out / job.name / receipt.name, dict(status="VERIFIED"))
    rejected(lambda: scan(out, archived=True))
print("PASS checkpoint isolation, no replay, drift, archived readback")
