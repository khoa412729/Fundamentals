"""Pass the built EXE on Windows for real status and inspect-plan calls."""
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from unittest.mock import patch

import deployment_audit as audit


VERSION = re.search(r'const string Version = "([^"]+)"',
                    (audit.SOURCE / "Zenny.cs").read_text(encoding="utf-8-sig"))[1]


def success(exe, action, *args):
    if action == "native-status":
        return 0, dict(version=VERSION, nativeCopy=True)
    assert action == "inspect-plan" and args[1] == "2"
    plan = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    assert len(plan) in (6, 7)
    assert len({item["target"] for item in plan}) == len(plan)
    assert all(item["source"] != item["target"] for item in plan)
    # Deliberately report success even on damage. Independent checks must catch it.
    return 0, dict(verified=len(plan), results=[dict(status="MATCH")] * len(plan))


def exercise(root, exe):
    live = root / "ZennyHarness.exe"
    prior = root / "ZennyHarness.exe.previous"
    recovery = root / "ZennyHarness.exe.recovery"
    if exe:
        shutil.copyfile(exe, live)
    else:
        live.write_bytes(b"mock")
    pin = audit.digest(live)
    notices = root / ("notices-" + pin.upper())
    notices.mkdir()
    for name in audit.NOTICES:
        shutil.copyfile(audit.SOURCE / name, notices / name)

    def snapshot():
        return {p: (audit.digest(p), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}

    def run(expected, previous=None, version=VERSION):
        before = snapshot()
        report = audit.audit(root, pin.upper(), version, previous)
        assert report["status"] == expected, report
        assert before == snapshot()
        return report

    assert run("VERIFIED")["previous"] == "ABSENT"
    assert run("FAILED", pin)["previous"] == "MISSING"
    prior.write_bytes(b"prior")
    old = audit.digest(prior)
    assert run("PARTIAL")["previous"] == "UNVERIFIED"
    assert run("VERIFIED", old)["previous"] == "MATCH"
    assert run("FAILED", pin)["previous"] == "CONFLICT"
    assert not run("FAILED", old, "wrong")["versionMatch"]
    with patch.object(audit, "invoke", return_value=(1, {})):
        assert not run("FAILED", old)["inspectMatch"]
    with patch.object(audit, "invoke", side_effect=AssertionError("unexpected launch")):
        recovery.write_bytes(b"pending")
        assert run("FAILED", old)["recovery"] != "ABSENT"
        recovery.unlink()
        assert audit.audit(root, old, VERSION)["live"] == "CONFLICT"
    first, second = audit.NOTICES[:2]
    (notices / first).write_bytes(b"changed")
    (notices / second).unlink()
    report = run("FAILED", old)
    assert report["notices"][first] == "CONFLICT" and report["notices"][second] == "MISSING"
    assert report["inspectMatch"] == (exe is None)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Zenny audit ") as folder:
        if len(sys.argv) > 1:
            exercise(Path(folder), Path(sys.argv[1]))
        else:
            with patch.object(audit, "invoke", success):
                exercise(Path(folder), None)
    print("PASS deployment audit", "native" if len(sys.argv) > 1 else "mock")
