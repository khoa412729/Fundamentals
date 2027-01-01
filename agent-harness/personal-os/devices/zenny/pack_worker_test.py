"""Disposable, offline tests for the optional Harness worker bundle."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pins():
    return [digest(path.read_bytes()) for path in components]


def worker_id(values):
    return digest(" ".join(values).lower().encode("ascii"))


def invoke(values, ok):
    process = subprocess.run([sys.executable, "-I", "-B", "-S", script, source, *values],
                             capture_output=True, timeout=30)
    assert process.returncode == (0 if ok else 1), (process.returncode, process.stdout, process.stderr)
    result = json.loads(process.stdout)
    assert (result["status"] == "VERIFIED") == ok, result
    assert str(root) not in json.dumps(result) and not process.stderr
    assert not list(root.glob(".zh-worker-*"))
    return result


script = Path(__file__).resolve().with_name("pack_worker.py")
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp).resolve()
    source = root / "source worker"
    source.mkdir()
    engine = root / "engine"
    engine.write_bytes(b"trusted engine")
    extra = root / "extra"
    extra.write_bytes(b"trusted extra")
    components = [source / name for name in ("manifest.json", "child-manifest.json", "child_backend.py")]
    parent, child, backend = components
    backend.write_bytes(b'raise AssertionError("the packer must not execute a worker")\r\n')
    parent.write_bytes(json.dumps({"pins": {str(engine): digest(engine.read_bytes())}}).encode())
    record = {
        "owner_draft_recovery_candidate": {"old_manifest": str(source / "unrelated.json")},
        "evidence": {"old_manifest": str(child)},
        "note": str(backend),
        "pins": {str(backend): digest(backend.read_bytes()), str(extra): digest(extra.read_bytes())},
    }

    def encode(value):
        return b"\xef\xbb\xbf" + json.dumps(value, indent=2).replace("\n", "\r\n").encode()

    child.write_bytes(encode(record))
    expected = pins()
    worker = root / ("ZennyHarness.Worker-" + worker_id(expected))

    for path in [*components, engine, extra]:
        before = path.read_bytes()
        path.write_bytes(before + b"x")
        invoke(expected, False)
        assert not worker.exists()
        path.write_bytes(before)

    # A changed, untrusted manifest must never supply dependency paths.
    original = child.read_bytes()
    child.write_bytes(b"invalid JSON")
    assert invoke(expected, False)["error"] == "PIN_MISMATCH"
    child.write_bytes(json.dumps({"pins": {str(extra): digest(extra.read_bytes())}}).encode())
    assert invoke(pins(), False)["error"] == "BACKEND_BINDING"
    child.write_bytes(b'{"pins":{},"pins":{}}')
    assert invoke(pins(), False)["error"] == "DUPLICATE_KEY"
    child.write_bytes(original)
    invoke(["g" * 64, *expected[1:]], False)
    assert not list(root.glob("ZennyHarness.Worker-*"))

    worker.mkdir()
    invoke(expected, False)
    assert not list(worker.iterdir())
    worker.rmdir()
    # Symlink creation on Windows can require Developer Mode.
    try:
        worker.symlink_to(source, target_is_directory=True)
    except OSError:
        pass
    else:
        invoke(expected, False)
        worker.unlink()
    result = invoke([item.upper() for item in expected], True)
    assert result["workerId"] == worker_id(expected)
    outputs = [worker / path.name for path in components]
    assert outputs[0].read_bytes() == parent.read_bytes() and outputs[2].read_bytes() == backend.read_bytes()
    assert result["runtimePins"] == " ".join(digest(path.read_bytes()) for path in outputs)
    record["pins"] = {str(outputs[2]): expected[2], str(extra): digest(extra.read_bytes())}
    record["evidence"]["old_manifest"] = str(outputs[1])
    assert outputs[1].read_bytes() == encode(record)
    stamps = [path.stat().st_mtime_ns for path in outputs]
    assert invoke(expected, True) == result
    assert stamps == [path.stat().st_mtime_ns for path in outputs]
    for path in [*outputs, extra]:
        original = path.read_bytes()
        path.write_bytes(original + b"x")
        invoke(expected, False)
        assert path.read_bytes() == original + b"x"
        path.write_bytes(original)
    assert pins() == expected
    assert invoke(expected, True) == result
    # No installed pin requires the old source directory for this fixture.
    source.rename(root / "source offline")
    for manifest in outputs[:2]:
        for key, expected_digest in json.loads(manifest.read_bytes())["pins"].items():
            assert digest(Path(key).read_bytes()) == expected_digest
print("PASS anchored worker, dependency drift, isolated backend remap, idempotence and no overwrite")
