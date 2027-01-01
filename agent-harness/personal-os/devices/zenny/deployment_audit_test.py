"""Pass the built EXE on Windows for real status and inspect-plan calls."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from unittest.mock import patch

import deployment_audit as audit
from extension_audit import review
import runtime_audit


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


def runtime_checks(folder):
    root = folder / "ZennyHarness"
    worker = folder / "ZennyUniversalAgent"
    root.mkdir()
    worker.mkdir()
    live = root / "ZennyHarness.exe"
    prior = root / "ZennyHarness.exe.previous"
    live.write_bytes(b"current")
    prior.write_bytes(b"rollback")
    interpreter = folder / "python.exe"
    interpreter.write_bytes(b"python")
    config = root / "python.path"
    config.write_bytes(str(interpreter).encode())
    backend = worker / "child_backend.py"
    backend.write_bytes(b"dispatcher")
    module = worker / "module"
    module.write_bytes(b"module")
    parent = worker / "manifest.json"
    child = worker / "child-manifest.json"
    for path in (parent, child):
        path.write_bytes(json.dumps({"pins": {str(module): audit.digest(module)}}).encode())
    legacy = worker / "agent.py"
    legacy.write_bytes(b"legacy")
    pins = [hashlib.sha256(config.read_bytes()).hexdigest(), *map(audit.digest, (interpreter, parent, child, backend))]
    meta = {p: dict(sha256=audit.digest(p), pins=pins, version=ver,
                    samePath=1, predatesFile=1, inaccessible=0)
            for p, ver in ((live, VERSION), (prior, "0.22.0"))}

    def observe(expected):
        result = audit.audit(root, None, VERSION, observe=True, previous_version="0.22.0")
        assert result["status"] == expected, result
        assert str(folder) not in json.dumps(result)
        return result

    with patch.object(audit, "invoke", side_effect=AssertionError("unexpected launch")), \
            patch.object(runtime_audit, "metadata", side_effect=meta.get):
        summary = observe("PARTIAL")
        assert summary["anchor"] == "LOCAL_ONLY" and summary["worker"] == "NOT_QUERIED"
        assert summary["runtime"]["process"]["predatesFile"] == 1
        assert summary["runtime"]["process"]["loadedBytes"] == "UNVERIFIED"
        for path in (config, interpreter, backend, parent, child, module, live, prior):
            old = path.read_bytes()
            path.write_bytes(old + b"changed")
            observe("FAILED")
            path.write_bytes(old)
        # Two builds can report the same version and require different worker files.
        meta[prior].update(version=VERSION, pins=[*pins[:3], "f" * 64, pins[4]])
        incompatible = audit.audit(root, None, VERSION, observe=True, previous_version=VERSION)
        assert incompatible["status"] == "FAILED" and incompatible["rollback"]["versionMatch"]
        assert incompatible["rollback"]["child-manifest.json"] is False
        assert "child-manifest.jsonFiles" not in incompatible["rollback"]
        assert incompatible["rollback"]["child_backend.py"] is True
        meta[prior]["version"] = "wrong"
        observe("FAILED")
        meta[prior].update(version="0.22.0", pins=pins[:2] + [audit.digest(legacy)])
        assert observe("PARTIAL")["rollback"]["profile"] == "LEGACY"
        legacy.unlink()
        observe("FAILED")
        meta[prior]["pins"] = []
        observe("FAILED")
        # Replacing the image and local indications together still conflicts with an external pin.
        good = audit.digest(live)
        live.write_bytes(b"substitute")
        meta[live]["sha256"] = audit.digest(live)
        assert audit.audit(root, good, VERSION, runtime=True)["live"] == "CONFLICT"


def browser_checks(folder):
    root = folder / "Extensions"
    selections = [("chrome", root), ("chrome", root)]
    primary = root / ("a" * 32) / "1.0_0" / "manifest.json"
    secondary = root / ("b" * 32) / "1_0" / "manifest.json"
    for path in (primary, secondary):
        path.parent.mkdir(parents=True)
    (folder / "Preferences").write_text("private-fixture")
    (root / "unrelated").write_text("inert")
    one = {"manifest_version": 3, "name": "private-fixture", "permissions": ["nativeMessaging"],
           "host_permissions": ["https://*.example.invalid/*"], "optional_permissions": ["proxy"],
           "optional_host_permissions": ["*://*/*"], "content_scripts": [{"matches": ["http://*/*"]}],
           "update_url": "https://clients2.google.com/service/update2/crx"}
    two = {"manifest_version": 2, "permissions": ["<all_urls>", "downloads"],
           "update_url": "https://example.invalid/update"}
    primary.write_text(json.dumps(one))
    secondary.write_text(json.dumps(two))
    initial = review(selections)
    raw = json.dumps({"extensions": initial}).encode()
    assert all(k not in raw for k in (b"private-fixture", b"example.invalid", b"a"*32, b"b"*32))
    result = initial["browsers"]["chrome"]
    assert result["manifests"] == 2 and result["roots"] == 1 and result["errors"] == 0
    assert result["counts"]["anyAllHosts"] == 2
    for key in ("required_nativeMessaging", "optional_proxy", "required_downloads",
                "required_subdomains", "required_allHosts", "optional_allHosts",
                "contentScripts_allHosts", "update_chrome", "update_other"):
        assert result["counts"][key] == 1
    assert initial["activeGrants"] == "UNVERIFIED"
    prior = folder / "baseline.json"
    prior.write_bytes(raw)
    baseline = (prior, audit.digest(prior))
    def changes():
        return review(selections, baseline)["comparison"]
    assert changes()["chrome"] == dict(hostSet=False, manifestSet=False)
    primary.write_text(json.dumps(dict(one, name="new")))
    assert changes()["chrome"] == dict(hostSet=False, manifestSet=True)
    primary.write_text(json.dumps(two))
    secondary.write_text(json.dumps(one))
    assert changes()["chrome"] == dict(hostSet=True, manifestSet=True)
    primary.write_text('{"manifest_version":2,"manifest_version":3}')
    assert changes() == "UNVERIFIED"
    assert review(selections)["browsers"]["chrome"]["status"] == "PARTIAL"
    primary.write_text(json.dumps(one))
    assert review([("chrome", folder / "missing" / "Extensions")], baseline)["comparison"] == "UNVERIFIED"
    prior.write_bytes(raw + b" ")
    assert changes() == "UNVERIFIED"
    if sys.platform != "win32":
        primary.unlink()
        primary.symlink_to(secondary)
        assert review(selections)["browsers"]["chrome"]["errors"] == 1


NETWORK_FIXTURE = r"""
$ErrorActionPreference='Stop'
$nic = @(
    @{InterfaceIndex=1; ConnectionState='Connected'; Forwarding='Enabled'},
    @{InterfaceIndex=2; ConnectionState='Connected'; Forwarding='Disabled'},
    @{InterfaceIndex=3; ConnectionState='Disconnected'; Forwarding='Enabled'}
)
$routes = @(@{InterfaceIndex=1}, @{InterfaceIndex=1}, @{InterfaceIndex=3})
$dns = @(
    @{InterfaceIndex=1; ServerAddresses=@('192.0.2.1', '192.0.2.2')},
    @{InterfaceIndex=2; ServerAddresses=@('192.0.2.3')},
    @{InterfaceIndex=3; ServerAddresses=@('192.0.2.4')}
)
$doh = @(
    @{ServerAddress='192.0.2.1'; DohTemplate='private'; AutoUpgrade=$true; AllowFallbackToUdp=$false},
    @{ServerAddress='192.0.2.2'; DohTemplate='private'; AutoUpgrade=$true; AllowFallbackToUdp=$true},
    @{ServerAddress='192.0.2.4'; DohTemplate='private'; AutoUpgrade=$true; AllowFallbackToUdp=$false}
)
@{
    known=(Measure-Network $nic $routes $dns $doh)
    unavailable=(Measure-Network $nic @() $dns $null)
    empty=(Measure-Network @() @() @() @())
} | ConvertTo-Json -Depth 3 -Compress
"""


def network_checks():
    result = runtime_audit.powershell(runtime_audit.NETWORK + NETWORK_FIXTURE)
    counts = dict(connected=2, withDefaultRoute=1, defaultWithForwarding=1, withDns=2,
                  defaultWithDns=1, resolverEntries=3, dohTemplate=2, automaticUpgrade=2,
                  automaticWithoutFallback=1)
    assert result["known"] == counts
    assert result["unavailable"] == dict(counts, withDefaultRoute=0, defaultWithForwarding=0,
                                         defaultWithDns=0, dohTemplate="UNKNOWN", automaticUpgrade="UNKNOWN",
                                         automaticWithoutFallback="UNKNOWN")
    assert result["empty"] == dict.fromkeys(counts, 0)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Zenny audit ") as folder:
        if len(sys.argv) > 1:
            exercise(Path(folder), Path(sys.argv[1]))
        else:
            with patch.object(audit, "invoke", success):
                exercise(Path(folder), None)
    with tempfile.TemporaryDirectory() as folder:
        runtime_checks(Path(folder).resolve())
        browser_checks(Path(folder).resolve())
    with patch.object(runtime_audit, "powershell", side_effect=OSError()):
        assert runtime_audit.posture() == "UNKNOWN"
    with patch.object(runtime_audit, "powershell", return_value={"secureBoot": "UNKNOWN", "build": 1}):
        assert runtime_audit.posture() == {"secureBoot": "UNKNOWN", "build": 1}
    if sys.platform == "win32":
        network_checks()
    print("PASS deployment audit", "native" if len(sys.argv) > 1 else "mock")
