"""Read-only audit of a trusted installation from its matching trusted checkout.

Pin the install result and, for upgrades, the pre-install live SHA-256.
Only the pinned live EXE runs. Use native-status on current builds.
The checks are point-in-time observations, not authentication or repair.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import tempfile


SOURCE = Path(__file__).resolve().parent
NOTICES = ("DeskDive-LICENSE-APACHE.txt", "DeskDive-LICENSE-MIT.txt",
           "DeskDive-NOTICE.txt", "MiniSkydive-LICENSE.txt", "RESEARCH.md")


def plain(path, directory=False):
    info = path.lstat()
    if (not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("unexpected file type")


def digest(path):
    plain(path)
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            sha.update(block)
    return sha.hexdigest()


def check(path, pin):
    try:
        if pin is None:
            plain(path)
            return "UNVERIFIED"
        return "MATCH" if digest(path) == pin else "CONFLICT"
    except FileNotFoundError:
        return "ABSENT" if pin is None else "MISSING"
    except (OSError, ValueError):
        return "FAILED"


def recovery_state(path):
    try:
        path.lstat()
        return "PRESENT"
    except FileNotFoundError:
        return "ABSENT"
    except OSError:
        return "FAILED"


def invoke(exe, *args):
    result = subprocess.run([exe, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=45)
    body = json.loads(result.stdout)
    if not isinstance(body, dict):
        raise ValueError("unexpected response")
    return result.returncode, body


def audit(directory, live_sha256, version, previous=None, runtime=False,
          previous_version=None, observe=False):
    if observe:
        if live_sha256 is not None or previous is not None:
            raise ValueError("observations cannot replace independent pins")
        runtime = True
    elif not live_sha256 or not version:
        raise ValueError("missing pin or version")
    if previous_version and not (previous or observe):
        raise ValueError("previous version needs a pin")

    if any(not re.fullmatch("[0-9a-fA-F]{64}", pin)
           for pin in (live_sha256, previous) if pin is not None):
        raise ValueError("invalid pin")
    root = directory.absolute()
    plain(root, directory=True)
    root = root.resolve(strict=True)  # Expand Windows short names for inspect-plan.
    live = root / "ZennyHarness.exe"
    prior = root / "ZennyHarness.exe.previous"
    recovery = root / "ZennyHarness.exe.recovery"
    if observe:
        live_sha256 = digest(live)
        if previous_version:
            previous = digest(prior)
    notices = root / ("notices-" + live_sha256.upper())
    pins = {live: live_sha256.lower()}
    if previous is not None:
        pins[prior] = previous.lower()

    report = dict(status="FAILED", live=check(live, pins[live]),
                  previous=check(prior, pins.get(prior)), recovery=recovery_state(recovery))
    if report["live"] != "MATCH" or report["recovery"] != "ABSENT":
        return report
    report["anchor"] = "LOCAL_ONLY" if observe else "CALLER_PIN"
    try:
        if runtime or previous_version:
            from runtime_audit import bindings
            report["runtime"] = bindings(live, pins[live], version, check)
            if report["runtime"]["status"] != "MATCH":
                return report
            if previous_version:
                if report["previous"] != "MATCH":
                    return report
                report["rollback"] = bindings(prior, pins[prior], previous_version, check)
                if report["rollback"]["status"] != "MATCH":
                    return report
            report["worker"] = "NOT_QUERIED"
            if observe:
                # No independent anchor. Only establish local consistency. Never launch the EXE.
                report.update(status="PARTIAL", live=check(live, pins[live]),
                              previous=check(prior, pins.get(prior)), recovery=recovery_state(recovery))
                if (report["live"] != "MATCH" or report["recovery"] != "ABSENT" or
                        (previous_version and report["previous"] != "MATCH")):
                    report["status"] = "FAILED"
                return report
            if (check(live, pins[live]) != "MATCH" or recovery_state(recovery) != "ABSENT"):
                return report
        plain(notices, directory=True)
        pins.update((notices / name, digest(SOURCE / name)) for name in NOTICES)
        with tempfile.TemporaryDirectory() as folder:
            # inspect-plan requires distinct source names. EXE pins come from
            # the installation handoff, so no source binary needs to exist.
            stage = Path(folder).resolve(strict=True)
            plan = [dict(source=str((SOURCE if path.parent == notices else stage) / path.name),
                         target=str(path), sha256=pin) for path, pin in pins.items()]
            manifest = Path(folder) / "inspection.json"
            manifest.write_text(json.dumps(plan), encoding="utf-8")
            code, result = invoke(live, "inspect-plan", str(manifest), "2")
            report["inspectMatch"] = (code == 0 and result.get("verified") == len(pins)
                                      and result.get("results") == [{"status": "MATCH"}] * len(pins))
        if check(live, pins[live]) != "MATCH":
            report["live"] = "CHANGED"
            return report
        legacy = re.fullmatch(r"0\.(?:[0-9]|1[0-9])\.[0-9]+", version)
        if legacy and (root / "python.path").exists():
            report["versionMatch"] = False
            report["legacyDiagnostic"] = "UNVERIFIED"
            return report
        code, status = invoke(live, "status" if legacy else "native-status")
        report["versionMatch"] = (code == 0 and status.get("version") == version
                                  and status.get("nativeCopy") is True)
        report.update(live=check(live, pins[live]), previous=check(prior, pins.get(prior)),
                      recovery=recovery_state(recovery),
                      notices={name: check(notices / name, pins[notices / name]) for name in NOTICES})
        if (report["inspectMatch"] and report["versionMatch"] and report["live"] == "MATCH"
                and report["recovery"] == "ABSENT" and all(v == "MATCH" for v in report["notices"].values())):
            if report["previous"] in ("ABSENT", "MATCH"):
                report["status"] = "VERIFIED"
            elif report["previous"] == "UNVERIFIED":
                report["status"] = "PARTIAL"
        if (runtime or previous_version) and report["status"] == "VERIFIED":
            process = report["runtime"]["process"]
            if process["predatesFile"] or process["inaccessible"]:
                report["status"] = "PARTIAL"
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        report["error"] = type(exc).__name__
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("live_sha256", nargs="?")
    parser.add_argument("version")
    parser.add_argument("--previous", help="expected rollback SHA-256")
    parser.add_argument("--runtime", action="store_true", help="also check the embedded runtime and dependencies")
    parser.add_argument("--previous-version", help="check the rollback image with the current dependencies")
    parser.add_argument("--observe", action="store_true", help="Windows local consistency only, omit SHA arguments")
    parser.add_argument("--posture", action="store_true", help="project Windows security indicators separately")
    parser.add_argument("--extensions", nargs=2, action="append", default=[], metavar=("BROWSER", "EXTENSIONS_DIR"),
                        help="read static Chrome or Edge extension manifests at explicit local roots")
    parser.add_argument("--extension-baseline", nargs=2, metavar=("REPORT", "SHA256"),
                        help="compare a private, pinned prior audit of the same extension roots")
    args = parser.parse_args()
    roots = vars(args).pop("extensions")
    baseline = vars(args).pop("extension_baseline")
    if any(browser not in ("chrome", "edge") for browser, _ in roots) or (baseline and not roots):
        parser.error("supply --extensions chrome or --extensions edge with an Extensions directory")
    include_posture = vars(args).pop("posture")
    try:
        report = audit(**vars(args))
    except (OSError, ValueError) as exc:
        report = dict(status="FAILED", error=type(exc).__name__)
    if include_posture:
        from runtime_audit import posture
        report["posture"] = posture()
    if roots:
        from extension_audit import review
        report["extensions"] = review(roots, baseline)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
