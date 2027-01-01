"""Opt-in Windows Art Studio observation. Keep job IDs and output local.

python -B art_observe.py EXE SHA256 --run studies/physical_paint.json PLAN_SHA256
python -B art_observe.py EXE SHA256 --backend KRITA_NATIVE --run studies/krita_native.json PLAN_SHA256
python -B art_observe.py EXE SHA256 --backend BLENDER_NATIVE --run studies/arm.json PLAN_SHA256
python -B art_observe.py EXE SHA256 --inspect JOB

Run dispatches one new plan on the installed, bound EXE. Default PHYSICAL_PAINT.
Native execution requires an explicit matching backend. No fallback or retry.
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
BLENDER = "BLENDER_NATIVE"
BACKENDS = (art_plan.PHYSICAL, art_plan.NATIVE, BLENDER)
VIEWS = {"hero", "front", "rear", "side"}
EXPORTS = {"glb", "obj", "fbx"}


def preflight(raw, backend):
    spec = json.loads(raw, object_pairs_hook=art_plan.unique)
    require(backend in BACKENDS and spec["backend"] == backend)
    if backend != BLENDER:
        spec, strokes = art_plan.expand(raw)
        return dict(canvas=spec["canvas"], strokes=len(strokes))
    # Match the v1 scene vocabulary without importing Blender or running a
    # modeler during preflight. The pinned worker revalidates it before use.
    require(set(spec) == {"version", "backend", "assembly", "lengths", "finish", "views",
                          "engine", "width", "samples", "seconds", "exports"})
    require(type(spec["version"]) is int and spec["version"] == 1 and
            spec["assembly"] in ("arm", "joint", "sentinel") and
            spec["finish"] in ("jade", "oxide", "porcelain") and
            spec["engine"] in ("cycles", "eevee", "oneapi"))
    require(type(spec["lengths"]) is list and len(spec["lengths"]) == 2 and
            all(type(v) in (int, float) and 1.6 <= v <= 3.2 for v in spec["lengths"]))
    for key, low, high in (("width", 320, 1920), ("samples", 1, 64)):
        require(type(spec[key]) is int and low <= spec[key] <= high)
    for key, allowed in (("views", VIEWS), ("exports", EXPORTS)):
        values = spec[key]
        require(type(values) is list and len(values) == len(set(values)) and set(values) <= allowed)
    require(spec["views"][0] == "hero" and type(spec["seconds"]) is int and
            spec["seconds"] in (0, 5, 8, 10) and (not spec["seconds"] or spec["assembly"] == "arm"))
    return spec


class WorkerFailure(Exception):
    def __init__(self, code, reply):
        status = reply.get("status") if isinstance(reply, dict) else None
        self.detail = dict(exitCode=code, status=status if status in
                           ("FAILED", "RECONCILE", "CANCELLED", "BLOCKED") else UNKNOWN)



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
        if child.returncode:
            try:
                failure = json.loads(output, object_pairs_hook=art_plan.unique)
            except ValueError:
                failure = None
            raise WorkerFailure(child.returncode, failure)
        return json.loads(output, object_pairs_hook=art_plan.unique)


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def check_export(receipt, job, expected=None):
    backend = receipt["backend"]
    require(receipt["status"] == "EXPORTED" and receipt["job"] == job and backend in BACKENDS)
    require(valid_hash(receipt["plan"]) and valid_hash(receipt["png"]))
    metrics = receipt["resources"]
    require(type(metrics) is dict)
    if "exit" in metrics:
        require(type(metrics["exit"]) is int)
        if metrics["exit"]:
            raise WorkerFailure(metrics["exit"], {"status": "FAILED"})
    if backend == BLENDER:
        views, exports, frames = receipt["views"], receipt["exports"], receipt.get("frames", [])
        require(valid_hash(receipt["blend"]) and receipt["issues"] == [] and
                type(views) is dict and set(views) <= VIEWS and views["hero"]["sha256"] == receipt["png"]
                and all(valid_hash(v["sha256"]) for v in views.values()))
        require(type(exports) is dict and set(exports) <= EXPORTS and all(map(valid_hash, exports.values())))
        require(type(frames) is list and len(frames) in (0, 80) and all(map(valid_hash, frames)))
        if expected:
            require(receipt["engine"] == expected["engine"] and set(views) == set(expected["views"])
                    and set(exports) == set(expected["exports"]) and len(frames) == (80 if expected["seconds"] else 0))
    else:
        require(type(receipt["strokes"]) is int and receipt["strokes"] > 0 and valid_hash(receipt["journal"]))
        if expected:
            require(receipt["strokes"] == expected["strokes"] and receipt["canvas"] == expected["canvas"])
        if backend == art_plan.NATIVE:
            require(valid_hash(receipt["kra"]) and receipt["pid"] == metrics["pid"]
                    and receipt["desktop"] == metrics["desktop"] and
                    re.fullmatch("ZennyArt[0-9a-f]{32}", receipt["desktop"]))
            if expected:
                require(receipt["method"] == "native-brush")
    return {key: metrics[key] if type(metrics.get(key)) is int and
            metrics[key] >= (1 if key == "peakBytes" else 0) else UNKNOWN
            for key in ("cpuMs", "peakBytes", "elapsedMs")}


def recorded_changes(metrics):
    fg, clipboard = metrics.get("foregroundChanges"), metrics.get("clipboardChanged")
    return dict(foregroundChanges=fg if type(fg) is int and fg >= 0 else UNKNOWN,
                clipboardChanged=clipboard if type(clipboard) is bool else UNKNOWN)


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


def observe(exe, pin, *, run=None, inspect=None, backend=None, inputs=None, outputs=None, quota=None):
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
            require(backend is None or backend == exported["backend"])
            row["recordedChanges"] = recorded_changes(exported["resources"])
            row.update(backend=exported["backend"], exportVerified=True)
        else:
            file, plan_pin = run
            plan = Path(file).resolve(strict=True)
            require(plan.suffix == ".json" and plan.stat().st_size <= 262144)
            raw = plan.read_bytes()
            plan_pin = plan_pin.lower()
            require(hashlib.sha256(raw).hexdigest() == plan_pin)
            if backend is None:
                backend = art_plan.PHYSICAL
            expected = preflight(raw, backend)
            row.update(mode="FRESH", backend=backend, phase="observer")
            monitor = Monitor()
            begin = None
            try:
                with monitor:
                    begin = time.monotonic()
                    job = call(monitor, "plan", plan, plan_pin)["job"]
                    require(re.fullmatch("[0-9a-f]{32}", job))
                    row["job"] = job
                    result = call(monitor, "run", job)
                    require(result["backend"] == backend and result["plan"] == plan_pin)
                    row["worker"] = check_export(result, job, expected)
                    row["recordedChanges"] = recorded_changes(result["resources"])
                    exported = call(monitor, "export", job)
                    require(check_export(exported, job, expected) == row["worker"] and exported == result)
                    if backend == BLENDER:
                        row.update(views=len(result["views"]), exports=len(result["exports"]),
                                   frames=len(result.get("frames", [])))
                    else:
                        row.update(strokes=result["strokes"])
                    row["exportVerified"] = True
            finally:
                if begin is not None:
                    try:
                        row["isolation"] = changes(monitor, begin, time.monotonic())
                    except Exception:
                        row["isolation"] = dict(verdict="UNCONFIRMED")
            recorded = row["recordedChanges"]
            if (recorded["clipboardChanged"] is True or recorded["foregroundChanges"] not in (0, UNKNOWN)):
                if row["isolation"]["verdict"] == "NO_CHANGE_OBSERVED":
                    row["isolation"]["verdict"] = "UNATTRIBUTED_CHANGE"
            require(digest(plan) == plan_pin)
        require(digest(exe) == pin)
        row["status"] = ("PARTIAL" if run and row["isolation"]["verdict"] != "NO_CHANGE_OBSERVED"
                         else "VERIFIED")
        row["phase"] = "complete"
    except Exception as exc:
        # A lost response never authorizes a second plan or paint command.
        row["error"] = type(exc).__name__
        if isinstance(exc, WorkerFailure):
            row["workerFailure"] = exc.detail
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
    parser.add_argument("--backend", choices=BACKENDS, help="Exact run backend (default PHYSICAL_PAINT)")
    parser.add_argument("--input-tokens", type=int, dest="inputs")
    parser.add_argument("--output-tokens", type=int, dest="outputs")
    parser.add_argument("--quota-used-pct", type=float, dest="quota")
    result = observe(**vars(parser.parse_args()))
    print(json.dumps(result, allow_nan=False))
    sys.exit(0 if result["status"] == "VERIFIED" else 1)
