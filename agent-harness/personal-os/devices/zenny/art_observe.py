"""Opt-in Windows Art Studio observation. Keep job IDs and output local.

python -B art_observe.py EXE SHA256 --run studies/physical_paint.json PLAN_SHA256
python -B art_observe.py EXE SHA256 --inspect JOB

Run dispatches exactly one new dry-bristle plan on the installed, bound EXE.
Inspect only reads a saved export. It cannot reconstruct earlier desktop events.
The observer counts changes on the calling desktop, never clipboard contents,
titles, or input payloads. Changes do not establish cause or user interference.
Worker CPU and peak working set exclude the launcher and caller. Optional
usage figures are caller-reported, never inferred from run time or strokes.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

import art_plan
from isolation_test import Monitor, digest, require

UNKNOWN = "UNKNOWN"


def usage(inputs=None, outputs=None, quota=None):
    for value in (inputs, outputs):
        require(value is None or type(value) is int and value >= 0)
    require(quota is None or type(quota) in (float, int) and 0 <= quota <= 100)
    return dict(source=UNKNOWN if all(v is None for v in (inputs, outputs, quota)) else "CALLER_REPORTED",
                inputTokens=UNKNOWN if inputs is None else inputs,
                outputTokens=UNKNOWN if outputs is None else outputs,
                quotaUsedPct=UNKNOWN if quota is None else quota)


def invoke(exe, monitor, *args):
    # Keep pumping WinEvent callbacks and WM_CLIPBOARDUPDATE during each
    # blocking command. The installed worker owns cancellation and timeout.
    with subprocess.Popen([exe, "art", *args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          creationflags=subprocess.CREATE_NO_WINDOW) as child:
        if monitor is not None:
            monitor.pids.add(child.pid)
        with ThreadPoolExecutor(1) as pool:
            reply = pool.submit(child.communicate)
            while monitor is not None and not reply.done():
                monitor.sample()
                time.sleep(.01)
            output, _ = reply.result()
        require(child.returncode == 0)
        return json.loads(output, object_pairs_hook=art_plan.unique)


def check_export(receipt, job):
    require(receipt["status"] == "EXPORTED" and receipt["job"] == job and
            receipt["backend"] in ("KRITA_NATIVE", "BLENDER_NATIVE", "PHYSICAL_PAINT"))
    for key in ("plan", "png"):
        require(re.fullmatch("[0-9a-f]{64}", receipt[key]))
    metrics = receipt["resources"]
    require(type(metrics) is dict)
    return {key: metrics[key] if type(metrics.get(key)) is int and
            metrics[key] >= (1 if key == "peakBytes" else 0) else UNKNOWN
            for key in ("cpuMs", "peakBytes", "elapsedMs")}


def changes(monitor, begin, end):
    seen = monitor.summary(begin, end)
    # One sequential job. No claim of overlap with another worker or person.
    row = {key: seen[key] for key in ("foreground", "foregroundEndpointsEqual",
           "clipboardSequenceDelta", "clipboardUpdates", "clipboardObservation", "activityChanges")}
    events = row["foreground"]
    if events["owned"]:
        verdict = "LAUNCHER_FOREGROUND"
    elif (events["unknown"] or events["preExisting"] or
          row["clipboardObservation"] == "CHANGE_OR_COUNTER_TRANSITION"):
        verdict = "UNATTRIBUTED_CHANGE"
    elif not row["foregroundEndpointsEqual"] or row["clipboardObservation"] != "NO_CHANGE_OBSERVED":
        verdict = "UNCONFIRMED"
    else:
        verdict = "NO_CHANGE_OBSERVED"
    return dict(verdict=verdict, **row)


def observe(exe, pin, *, run=None, inspect=None, inputs=None, outputs=None, quota=None):
    started = time.monotonic()
    row = dict(status="FAILED", phase="preflight", exportVerified=False, isolation=UNKNOWN,
               worker=UNKNOWN, cliCalls=0, usage=usage())

    def call(monitor, command, *args):
        require(digest(exe) == pin)
        row["phase"] = command
        row["cliCalls"] += 1
        return invoke(exe, monitor, command, *args)

    try:
        row["usage"] = usage(inputs, outputs, quota)
        require((run is None) != (inspect is None))
        exe = Path(exe).resolve(strict=True)
        pin = pin.lower()
        require(exe.suffix.lower() == ".exe" and digest(exe) == pin)
        if inspect is not None:
            require(re.fullmatch("[0-9a-f]{32}", inspect))
            row.update(job=inspect, mode="READBACK")
            exported = call(None, "export", inspect)
            row["worker"] = check_export(exported, inspect)
            # Some native jobs have endpoint counters. They cannot recover
            # a missing event hook or attribute a change to this worker.
            metrics = exported["resources"]
            foreground, clipboard = metrics.get("foregroundChanges"), metrics.get("clipboardChanged")
            row["recordedChanges"] = dict(
                foregroundChanges=foreground if type(foreground) is int and foreground >= 0 else UNKNOWN,
                clipboardChanged=clipboard if type(clipboard) is bool else UNKNOWN)
            row.update(backend=exported["backend"], exportVerified=True)
        else:
            file, plan_pin = run
            plan = Path(file).resolve(strict=True)
            require(plan.suffix == ".json" and plan.stat().st_size <= 262144)
            raw = plan.read_bytes()
            plan_pin = plan_pin.lower()
            require(hashlib.sha256(raw).hexdigest() == plan_pin)
            spec, strokes = art_plan.expand(raw)
            require(spec["backend"] == art_plan.PHYSICAL)
            row.update(mode="FRESH", backend=art_plan.PHYSICAL, phase="observer")
            monitor = Monitor()
            begin = None
            try:
                with monitor:
                    begin = time.monotonic()
                    job = call(monitor, "plan", plan, plan_pin)["job"]
                    require(re.fullmatch("[0-9a-f]{32}", job))
                    row["job"] = job
                    result = call(monitor, "run", job)
                    row["worker"] = check_export(result, job)
                    require(result["backend"] == art_plan.PHYSICAL and result["plan"] == plan_pin
                            and result["strokes"] == len(strokes) and re.fullmatch("[0-9a-f]{64}", result["journal"]))
                    exported = call(monitor, "export", job)
                    require(check_export(exported, job) == row["worker"] and exported == result)
                    row.update(strokes=len(strokes), exportVerified=True)
            finally:
                if begin is not None:
                    try:
                        row["isolation"] = changes(monitor, begin, time.monotonic())
                    except Exception:
                        row["isolation"] = dict(verdict="UNCONFIRMED")
            require(digest(plan) == plan_pin)
        require(digest(exe) == pin)
        row["status"] = ("PARTIAL" if run and row["isolation"]["verdict"] != "NO_CHANGE_OBSERVED"
                         else "VERIFIED")
        row["phase"] = "complete"
    except Exception as exc:
        # A lost response never authorizes a second plan or paint command.
        row["error"] = type(exc).__name__
        if run and row["cliCalls"]:
            row["status"] = "RECONCILE"
    row["elapsedMs"] = round((time.monotonic() - started) * 1000, 1)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe")
    parser.add_argument("pin")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", nargs=2, metavar=("PLAN", "PLAN_SHA256"))
    mode.add_argument("--inspect", metavar="JOB")
    parser.add_argument("--input-tokens", type=int, dest="inputs")
    parser.add_argument("--output-tokens", type=int, dest="outputs")
    parser.add_argument("--quota-used-pct", type=float, dest="quota")
    result = observe(**vars(parser.parse_args()))
    print(json.dumps(result, allow_nan=False))
    sys.exit(0 if result["status"] == "VERIFIED" else 1)
