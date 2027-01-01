"""Private helper for provision.ps1. Use the caller-verified interpreter with -I -B -S."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

# In isolated mode only import sibling modules from this trusted checkout.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from deployment_audit import audit, NOTICES
from pack_worker import checked, Conflict, inspect_worker, pin, regular, sha
from runtime_audit import metadata


def require(condition, reason):
    if not condition:
        raise Conflict(reason)


def copy_once(destination, data, digest):
    with destination.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    checked(destination, digest)


def verify(args, result):
    stage = args.stage
    regular(stage.parent, directory=True)
    if args.installed:
        regular(stage, directory=True)
    else:
        require(not os.path.lexists(stage), "STAGING_EXISTS")
    result["phase"] = "interpreter"
    python = Path(args.python)
    checked(python, pin(args.python_sha))
    require(python.samefile(sys.executable), "INTERPRETER_MISMATCH")
    pins = [sha(args.python.encode()), pin(args.python_sha), *map(pin, args.runtime), pin(args.worker)]
    result["phase"] = "dedicated-worker"
    worker = stage.parent / ("ZennyHarness.Worker-" + pins[5])
    report = inspect_worker(worker, *pins[2:5])
    result.update(dependencies=report["dependencies"], previousVersion=None, rollback="NOT_APPLICABLE")
    previous = None
    if args.prior:
        result["phase"] = "prior-image"
        image = Path(args.prior[0])
        previous = pin(args.prior[1])
        require(image.parent.parent == stage.parent, "USE_SIBLING_DIRECTORY")
        require(not os.path.lexists(str(image) + ".recovery"), "SOURCE_RECOVERY_PENDING")
        data = checked(image, previous, True)
        prior = metadata(image)
        require(prior["sha256"] == previous and prior["pins"] == pins, "PRIOR_BINDING_MISMATCH")
        result["previousVersion"] = prior["version"]
        if args.installed:
            copy_once(stage / "ZennyHarness.exe.previous", data, previous)
        result["phase"] = "prior-notices"
        # Prior notices may differ from this checkout. Preserve just the five
        # attribution files from that release, comparing both copies bytewise.
        folder = "notices-" + previous.upper()
        source, target = image.parent / folder, stage / folder
        regular(source, directory=True)
        if args.installed:
            target.mkdir()
        for name in NOTICES:
            regular(source / name)
            if args.installed:
                contents = (source / name).read_bytes()
                copy_once(target / name, contents, sha(contents))
                checked(source / name, sha(contents))
    if args.installed:
        result["phase"] = "installed-image"
        live, version = args.installed
        live = pin(live)
        image = stage / "ZennyHarness.exe"
        checked(image, live)
        binding = metadata(image)
        require(binding["sha256"] == live and binding["pins"] == pins, "BINDING_MISMATCH")
        result["phase"] = "deployment-audit"
        final = audit(stage, live, version, previous, runtime=True, previous_version=result["previousVersion"])
        require(final["status"] == "VERIFIED", "AUDIT_" + final["status"])
        require(final["runtime"]["profile"] == "DEDICATED", "WRONG_RUNTIME")
        if previous:
            require(final["rollback"]["profile"] == "DEDICATED", "WRONG_ROLLBACK")
            result["rollback"] = "VERIFIED"
    result.update(status="VERIFIED", phase="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("worker")
    parser.add_argument("python")
    parser.add_argument("python_sha")
    parser.add_argument("runtime", nargs=3)
    parser.add_argument("--prior", nargs=2)
    parser.add_argument("--installed", nargs=2)
    result = dict(status="FAILED", phase="staging")
    try:
        verify(parser.parse_args(), result)
    except Conflict as error:
        result["error"] = str(error)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as error:
        result["error"] = type(error).__name__
    print(json.dumps(result))
    return int(result["status"] != "VERIFIED")


if __name__ == "__main__":
    raise SystemExit(main())
