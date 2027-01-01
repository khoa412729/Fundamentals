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


def invoke(values, ok, folder=None):
    process = subprocess.run([sys.executable, "-I", "-B", "-S", script, folder or source, *values],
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


def reviewed(path):
    return {"path": str(path), "sha256": digest(path.read_bytes())}


with tempfile.TemporaryDirectory(prefix="worker migration ") as temp:
    root = Path(temp).resolve()
    source = root / "dispatcher"
    shared = root / "shared"
    source.mkdir()
    shared.mkdir()
    components = [source / name for name in ("manifest.json", "child-manifest.json", "child_backend.py")]
    parent, child, backend = components
    backend.write_bytes(b'raise AssertionError("original dispatcher")')
    controller = shared / "controller.py"
    controller.write_bytes(b'raise AssertionError("original controller")')
    helper = shared / "queue.py"
    helper.write_bytes(b'READY = True')
    fixture = shared / "InputFixture.exe"
    fixture.write_bytes(b"reviewed fixture")
    evidence = shared / "prior.json"
    evidence.write_bytes(b"archival evidence")
    secret = shared / "account.json"
    secret.write_bytes(b"must stay in original directory")
    files = [helper, controller]
    admin = shared / "admin_v37_candidate.py"
    admin.write_bytes(b"raise AssertionError('must not run during packaging')")
    files.append(admin)
    for suffix in ("exe", "json", "cs"):
        static = shared / ("engine." + suffix)
        static.write_bytes(suffix.encode())
        files.append(static)
    parent.write_bytes(encode({"pins": {str(f): digest(f.read_bytes()).upper() for f in (helper, evidence)}}))
    child.write_bytes(encode({"pins": {str(f): digest(f.read_bytes()) for f in (backend, *files)}}))
    expected = pins()
    legacy = invoke(expected, True)
    old = root / ("ZennyHarness.Worker-" + legacy["workerId"])
    old_files = {p: p.read_bytes() for p in old.iterdir()}
    adapted = root / "new.py"
    adapted.write_bytes(b'''from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).parent / "engine" / "controller.py"))
''')
    replacement = root / "compat.py"
    replacement.write_bytes(b'''from pathlib import Path
import runpy
root = Path(__file__).parent
assert runpy.run_path(str(root / "queue.py"))["READY"]
assert (root / "InputFixture.exe").read_bytes() == b"reviewed fixture"
print("READY")
''')
    plan = root / "engine-map.json"
    config = dict(files={str(f): f.name for f in files},
                  dispatcher=reviewed(adapted), overrides={str(controller): reviewed(replacement)},
                  extras={fixture.name: reviewed(fixture)}, evidence=[str(evidence)])

    def migrate(row, ok=False):
        plan.write_bytes(encode(row))
        return invoke([*expected, "--engine-map", plan, digest(plan.read_bytes())], ok)

    for bad in ([str(evidence)] * 2, [str(secret)], [str(helper)], [str(controller)]):
        assert migrate(dict(config, evidence=bad))["error"] == "INVALID_EVIDENCE"
    for bad in ({"other.exe": reviewed(fixture)}, {fixture.name: reviewed(helper)}, [],
                {fixture.name: dict(reviewed(fixture), sha256="0" * 64)}):
        migrate(dict(config, extras=bad))
    for path, relative in ((secret, secret.name), (helper, "../escape.py"), (helper, "alias.py")):
        migrate(dict(config, files={**config["files"], str(path): relative}))
    assert not (root / "escape.py").exists()
    for path in (adapted, replacement, fixture, helper, evidence, controller):
        original = path.read_bytes()
        path.write_bytes(b"changed")
        migrate(config)
        path.write_bytes(original)
    invoke([*expected, "--engine-map", plan, "0" * 64], False)
    assert list(root.glob("ZennyHarness.Worker-*")) == [old]
    result = migrate(config, True)
    assert result["workerId"] != legacy["workerId"]
    assert result["engineFiles"] == 7 and result["evidenceFiles"] == 1
    assert result["dependencies"] == {
        "parent": {"total": 2, "external": 0, "externalPython": 0},
        "child": {"total": 8, "external": 0, "externalPython": 0},
    }
    folder = root / ("ZennyHarness.Worker-" + result["workerId"])
    engine = folder / "engine"
    assert {f.name for f in engine.iterdir()} == {f.name for f in (*files, fixture)}
    assert (folder / "evidence" / "0000.bin").read_bytes() == evidence.read_bytes()
    check = [*result["runtimePins"].split(), "--check"]
    assert invoke(check, True, folder)["dependencies"] == result["dependencies"]
    logs = engine / "jobs"
    logs.mkdir()
    documents = engine / "apps-job-42"
    documents.mkdir()
    (documents / "result.arbitrary").write_bytes(b"example document")
    (engine / "run-background.flag").write_bytes(b"ready")
    (logs / "snapshot.part").write_bytes(b"pending")
    journal = logs / "progress.jsonl"
    journal.write_bytes(b"existing journal")
    stamp = journal.stat().st_mtime_ns
    assert migrate(config, True) == result and journal.stat().st_mtime_ns == stamp
    assert pins() == expected and all(p.read_bytes() == data for p, data in old_files.items())
    for path in (engine / "shadow.py", logs / "library.DLL", engine / "app.runtimeconfig.json",
                 logs / "__init__.py", engine / "shadow.pyc"):
        path.write_bytes(b"unexpected")
        invoke(check, False, folder)
        migrate(config)
        assert path.read_bytes() == b"unexpected"
        path.unlink()
    for path in (engine / "controller.py", engine / fixture.name, folder / "evidence" / "0000.bin"):
        original = path.read_bytes()
        path.write_bytes(b"changed")
        invoke(check, False, folder)
        path.write_bytes(original)
    # Exercise the fixture dispatcher only after the original programs have
    # gone offline. No installed worker, session engine or device is invoked.
    source.rename(root / "offline")
    shared.rename(root / "history")
    assert invoke(check, True, folder)["dependencies"] == result["dependencies"]
    assert subprocess.check_output([sys.executable, "-I", "-B", "-S", folder / backend.name],
                                   timeout=10).strip() == b"READY"
    assert journal.read_bytes() == b"existing journal"
print("PASS isolated engine, reviewed adaptations, extra pin, archived parent evidence and retained journals")
