"""Opt-in Windows concurrency check. Run python -B isolation_test.py EXE SHA256.

Requires Edge and Python with Tk/IDLE. Uses a temporary copy of the
repository's DeskDive notice. Plain Office reports use Open XML in 0.24.
Only IDLE and Edge get dedicated desktops.

The foreground hook observes the calling desktop. A pre-existing window's
activation does not identify the cause. New Office windows without direct
ownership evidence count as unknown. Last-input samples show session activity,
not its source or exact number of actions. Clipboard changes are unattributed.
Zero sequence numbers are unavailable. A registered listener independently
counts posted clipboard updates. VERIFIED covers effects and the observed
interval only. No claim of private clipboard or concurrent human input.
Request overlap and simultaneous process liveness are distinct. Neither
measures simultaneous CPU execution. The five-second check covers local run()
through verification and cleanup, excluding transport and model latency.
No input injection, clipboard contents, window titles or input payloads.
Failed workers leave ZennyIsolation-* under the local temporary directory.
A separate XML readback of an existing output never turns a failure into
a pass. The failure phase distinguishes the launcher from file validation.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from xml.etree import ElementTree as ET
import zipfile
import zlib


def require(condition):
    if not condition:
        raise ValueError("verification failed")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


TASKS = ("idle", "edge", "word", "excel")


class ProcessGroup:
    """Retain read-only handles to the four actual Harness processes.

    IDLE, Word and Excel use their CLI launchers, Edge its detached PDF worker.
    An unsignaled wait-any snapshot proves all were live together. Handles
    remain valid through process exit and cannot follow a recycled PID.
    """
    def __init__(self):
        self.handles = {}
        self.ready = None
        self.samples = self.overlap = 0
        k = self.kernel = c.WinDLL("kernel32")
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.OpenProcess.restype = w.HANDLE
        k.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)]
        k.CloseHandle.argtypes = [w.HANDLE]
        k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        k.WaitForMultipleObjects.argtypes = [w.DWORD, c.POINTER(w.HANDLE), w.BOOL, w.DWORD]

    def observe(self, key, pid, exe):
        # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION. No control rights.
        handle = self.kernel.OpenProcess(0x101000, False, pid)
        if not handle:
            return
        try:
            image = c.create_unicode_buffer(32768)
            size = w.DWORD(len(image))
            if (not self.kernel.QueryFullProcessImageNameW(handle, 0, image, c.byref(size))
                    or not Path(image.value).samefile(exe)):
                return
            self.handles[key] = handle
            if len(self.handles) == len(TASKS):
                self.ready = time.monotonic_ns()
        except OSError:
            pass  # Missing evidence cannot count as a successful latency check.
        finally:
            if key not in self.handles:
                self.kernel.CloseHandle(handle)

    def sample(self):
        if self.ready is None:
            return
        handles = (w.HANDLE * len(TASKS))(*(self.handles[key] for key in TASKS))
        before = time.monotonic_ns()
        if self.kernel.WaitForMultipleObjects(len(handles), handles, False, 0) == 258:  # WAIT_TIMEOUT
            self.samples += 1
            self.overlap = before - self.ready

    def wait_edge(self):
        # Avoid repeatedly launching the CLR just to learn RUNNING. Always
        # inspect the job receipt and actual PDF separately after this wait.
        handle = self.handles.get("edge")
        return bool(handle and self.kernel.WaitForSingleObject(handle, 90000) == 0)

    def close(self):
        for handle in self.handles.values():
            self.kernel.CloseHandle(handle)


def latency(row, begin, end, intervals, stages, group):
    first = min(a for a, _ in intervals.values())
    last = max(b for _, b in intervals.values())
    verified = (row["status"] == "VERIFIED" and set(row["effectsVerified"]) == set(TASKS)
                and row["requestOverlapMs"] > 0 and group.samples > 0)
    total = end - begin
    return dict(totalNs=total, totalMs=round(total / 1e6, 3),
                setupMs=round((first - begin) / 1e6, 3), finishMs=round((end - last) / 1e6, 3),
                processSamples=group.samples, processOverlapLowerBoundMs=round(group.overlap / 1e6, 3),
                local5s=("MET" if total <= 5_000_000_000 else "MISSED") if verified else "UNVERIFIED",
                paths={key: dict(startMs=round((a - begin) / 1e6, 3), endMs=round((b - begin) / 1e6, 3),
                                 durationMs=round((b - a) / 1e6, 3), **stages[key])
                       for key, (a, b) in intervals.items()})


class LastInput(c.Structure):
    _fields_ = [("size", w.UINT), ("tick", w.DWORD)]


class Monitor:
    def __init__(self):
        self.pids = set()
        self.desktops = set()
        self.events = []
        self.activity = []
        self.missed = 0
        self.user = u = c.WinDLL("user32")
        enum_cb = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        event_cb = c.WINFUNCTYPE(None, w.HANDLE, w.DWORD, w.HWND, w.LONG,
                                w.LONG, w.DWORD, w.DWORD)
        u.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
        u.GetWindowThreadProcessId.restype = w.DWORD
        u.GetThreadDesktop.argtypes = [w.DWORD]
        u.GetThreadDesktop.restype = w.HANDLE
        u.GetUserObjectInformationW.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)]
        u.GetForegroundWindow.restype = w.HWND
        u.GetClipboardSequenceNumber.restype = w.DWORD
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, c.c_int, c.c_int,
                                      c.c_int, c.c_int, w.HWND, w.HMENU, w.HINSTANCE, c.c_void_p]
        u.CreateWindowExW.restype = w.HWND
        u.AddClipboardFormatListener.argtypes = [w.HWND]
        u.RemoveClipboardFormatListener.argtypes = [w.HWND]
        u.DestroyWindow.argtypes = [w.HWND]
        self.window = None
        self.updates = None
        u.EnumWindows.argtypes = [enum_cb, w.LPARAM]
        u.SetWinEventHook.argtypes = [w.DWORD, w.DWORD, w.HANDLE, event_cb, w.DWORD, w.DWORD, w.DWORD]
        u.SetWinEventHook.restype = w.HANDLE
        u.UnhookWinEvent.argtypes = [w.HANDLE]
        u.PeekMessageW.argtypes = [c.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT]
        u.DispatchMessageW.argtypes = [c.POINTER(w.MSG)]
        u.DispatchMessageW.restype = c.c_ssize_t
        self.callback = event_cb(self.event)
        self.baseline = set()

        @enum_cb
        def remember(hwnd, _):
            # Only ephemeral handle identities, never titles or process names.
            self.baseline.add(self.identity(hwnd))
            return True

        require(u.EnumWindows(remember, 0))
        self.original = self.desktop(c.windll.kernel32.GetCurrentThreadId())
        require(self.original)

    def identity(self, hwnd):
        pid = w.DWORD()
        tid = self.user.GetWindowThreadProcessId(hwnd, c.byref(pid))
        return hwnd, pid.value, tid

    def desktop(self, tid):
        handle = self.user.GetThreadDesktop(tid)
        name, size = c.create_unicode_buffer(256), w.DWORD()
        if handle and self.user.GetUserObjectInformationW(handle, 2, name, c.sizeof(name), c.byref(size)):
            return name.value

    def event(self, hook, event, hwnd, obj, child, thread, tick):
        try:
            key = self.identity(hwnd)
            _, pid, tid = key
            if not hwnd or not pid or not tid or (thread and thread != tid):
                self.missed += 1
                return
            self.events.append((pid, self.desktop(tid), key in self.baseline))
        except Exception:
            self.missed += 1

    def observe_message(self, msg):
        pass

    def sample(self):
        msg = w.MSG()
        while self.user.PeekMessageW(c.byref(msg), None, 0, 0, 1):
            # AddClipboardFormatListener *posts* WM_CLIPBOARDUPDATE to
            # this message-only window. Never open the clipboard.
            if self.updates is not None and msg.hWnd == self.window and msg.message == 0x031D:
                self.updates += 1
            self.observe_message(msg)
            self.user.DispatchMessageW(c.byref(msg))
        info = LastInput(c.sizeof(LastInput), 0)
        require(self.user.GetLastInputInfo(c.byref(info)))
        now = time.monotonic()
        if self.last is not None and self.last != info.tick:
            self.activity.append((self.time, now))
        self.last, self.time = info.tick, now

    def __enter__(self):
        self.last = None
        self.sample()
        self.hook = self.user.SetWinEventHook(3, 3, None, self.callback, 0, 0, 0)
        require(self.hook)
        # HWND_MESSAGE (-3) has no display surface or activation.
        self.window = self.user.CreateWindowExW(0, "STATIC", None, 0, 0, 0, 0, 0,
                                                -3, None, None, None)
        if self.window and self.user.AddClipboardFormatListener(self.window):
            self.updates = 0
        self.before = self.user.GetForegroundWindow()
        self.sequence = self.user.GetClipboardSequenceNumber()
        return self

    def __exit__(self, *args):
        try:
            # Deliver queued out-of-context callbacks before unhooking.
            for _ in range(5):
                time.sleep(.02)
                self.sample()
            self.after = self.user.GetForegroundWindow()
            self.final = self.user.GetClipboardSequenceNumber()
        finally:
            removed = self.updates is None or self.user.RemoveClipboardFormatListener(self.window)
            # Drain notifications posted up to listener removal.
            try:
                self.sample()
            finally:
                destroyed = not self.window or self.user.DestroyWindow(self.window)
                require(self.user.UnhookWinEvent(self.hook) and removed and destroyed)

    def summary(self, start, end):
        counts = dict(owned=0, preExisting=0, unknown=self.missed)
        for pid, desktop, existing in self.events:
            if pid in self.pids or desktop in self.desktops:
                counts["owned"] += 1
            elif existing and desktop == self.original:
                counts["preExisting"] += 1
            else:
                counts["unknown"] += 1
        delta = ((self.final - self.sequence) & 0xffffffff) if self.final and self.sequence else None
        return dict(foreground=counts, foregroundEndpointsEqual=bool(self.before and self.before == self.after),
                    clipboardSequenceDelta=delta, clipboardUpdates=self.updates,
                    clipboardObservation=clipboard_observation(self.sequence, self.final, self.updates),
                    activityChanges=len(self.activity),
                    activityDuringOverlap=sum(start <= a <= b <= end for a, b in self.activity),
                    requestOverlapMs=round(max(0, end - start) * 1000, 1))


def clipboard_observation(before, after, updates):
    # Zero can mean no station access. Do not infer an unchanged sequence
    # from two zeros, or disregard a transition to or from zero.
    if updates or before != after:
        return "CHANGE_OR_COUNTER_TRANSITION"
    if updates is None and not before:
        return "UNAVAILABLE"
    return "NO_CHANGE_OBSERVED"


def check_docx(path, text):
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        paragraphs = ["".join(t.text or "" for t in p.findall(".//{*}t"))
                      for p in root.findall(".//{*}body/{*}p")]
        require(paragraphs == text.split("\n"))


def check_xlsx(path, text):
    with zipfile.ZipFile(path) as archive:
        strings = ET.fromstring(archive.read("xl/sharedStrings.xml"))
        values = ["".join(t.text or "" for t in x.findall(".//{*}t")) for x in strings.findall("{*}si")]
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        require(sheet.find(".//{*}f") is None and sheet.find(".//{*}is") is None)
        actual = {}
        for cell in sheet.findall(".//{*}c"):
            value = cell.find("{*}v")
            if value is not None:
                require(cell.get("t") == "s")
                actual[cell.attrib["r"]] = values[int(value.text)]
        require(actual == {"A" + str(i): s for i, s in enumerate(text.split("\n"), 1) if s})


def inspect_output(path, text, check):
    """Only inspect the generated fixture. Never open Office or retry the export."""
    try:
        before = (path.stat().st_mtime_ns, digest(path))
        check(path, text)
        if (path.stat().st_mtime_ns, digest(path)) != before:
            return "CHANGED"
        return "MATCH"
    except FileNotFoundError:
        return "MISSING"
    except (ValueError, KeyError, IndexError, TypeError, ET.ParseError,
            zipfile.BadZipFile, EOFError, zlib.error, OSError, RuntimeError):
        return "UNVERIFIED"


def run(exe, pin, monitor_type=Monitor):
    begin = time.monotonic_ns()
    require(digest(exe) == pin)
    text = Path(__file__).with_name("DeskDive-NOTICE.txt").read_text(encoding="utf-8-sig").rstrip("\n")
    require(text and "\t" not in text)
    monitor = monitor_type()
    root = Path(tempfile.mkdtemp(prefix="ZennyIsolation-")).resolve()
    source = root / "Ghi công.txt"
    source.write_bytes(text.encode())
    sha = digest(source)
    intervals = {}
    processes = ProcessGroup()
    stages = {key: {} for key in TASKS}
    phases = {}
    diagnostics = {}

    def call(*args, office_app=None, tracked=None):
        with subprocess.Popen([exe, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as process:
            monitor.pids.add(process.pid)
            if tracked or office_app:
                processes.observe(tracked or office_app, process.pid, exe)
            try:
                data, _ = process.communicate(timeout=110)
            except subprocess.TimeoutExpired:
                process.kill()
                raise
            if office_app:
                phases[office_app] = "launcher"
                diagnostics[office_app] = dict(exitCode=process.returncode)
                if process.returncode:
                    try:
                        reply = json.loads(data)
                        if type(reply.get("code")) is int:
                            diagnostics[office_app]["launcherHresult"] = reply["code"]
                        if reply.get("error") == "ExcelFailure":
                            diagnostics[office_app].update(
                                workerPhase=reply["phase"], workerMs=reply["workerMs"],
                                phaseMs=reply["phaseMs"], published=reply["published"],
                                modal=reply.get("modal"), comRetries=reply.get("comRetries"))
                    except (ValueError, AttributeError):
                        pass
            require(process.returncode == 0)
            if office_app:
                phases[office_app] = "response"
            reply = json.loads(data)
            if office_app == "excel":
                diagnostics[office_app].update({key: reply.get(key) for key in (
                    "engine", "excelMs", "comRetries", "sharingRetries", "recoveredReadHresult", "recoveredStageHresult")})
            return reply

    def idle():
        row = call("desktop", "idle", str(Path(sys.executable).resolve()), source, sha, tracked="idle")
        proof = row["evidence"]
        monitor.pids.add(proof["pid"])
        monitor.desktops.add(proof["desktop"])
        require(row["status"] == "VERIFIED" and proof["editorTextEqual"] is True
                and proof["app"] == "IDLE" and proof["desktop"].startswith("Zenny-"))
        if type(proof.get("elapsedMs")) is int:
            stages["idle"]["editorMs"] = proof["elapsedMs"]

    def edge():
        args = source, root, sha
        launch = time.monotonic_ns()
        started = call("desktop-pdf", *args)
        dispatched = time.monotonic_ns()
        profile = stages["edge"]
        profile["launchMs"] = round((dispatched - launch) / 1e6, 3)
        require(started["status"] == "STARTED" and started["desktop"].startswith("Zenny-"))
        monitor.pids.add(started["pid"])
        monitor.desktops.add(started["desktop"])
        processes.observe("edge", started["pid"], exe)
        deadline = time.monotonic() + 90
        profile["workerExitObserved"] = processes.wait_edge()
        profile["statusCalls"] = 0
        while True:
            profile["statusCalls"] += 1
            row = call("bundle-status", root, started["job"])
            if row["status"] not in ("RUNNING", "UNKNOWN"):
                break
            if time.monotonic() >= deadline:
                raise TimeoutError("PDF worker did not finish")
            time.sleep(.1)
        receipt = time.monotonic_ns()
        profile["waitAndStatusMs"] = round((receipt - dispatched) / 1e6, 3)
        require(row["status"] == "VERIFIED" and row["desktop"] == started["desktop"]
                and row["job"] == started["job"] and row["edgeThreads"] > 0 and row["pdf"] == "PUBLISHED")
        pdf = root / "report.pdf"
        inspection = call("inspect-bundle", *args, "pdf")
        require(inspection["status"] == "VERIFIED" and inspection["pdf"] == "MATCH")
        require(pdf.read_bytes().startswith(b"%PDF-") and
                digest(pdf) == (root / "report.pdf.sha256").read_text(encoding="utf-8"))
        profile["readbackMs"] = round((time.monotonic_ns() - receipt) / 1e6, 3)

    def office(app, ext, check):
        target = root / ("notice." + ext)
        phases[app] = "start-or-wait"
        launch = time.monotonic_ns()
        reply = call(app, source, target, office_app=app)
        received = time.monotonic_ns()
        stages[app]["exportMs"] = round((received - launch) / 1e6, 3)
        require(reply["status"] == "VERIFIED")
        phases[app] = "file-readback"
        check(target, text)
        if reply.get("engine") == "OpenXML":
            require(digest(target) == reply["sha256"])
        stages[app]["readbackMs"] = round((time.monotonic_ns() - received) / 1e6, 3)

    def timed(key, action, *args):
        start = time.monotonic_ns()
        try:
            action(*args)
        finally:
            intervals[key] = start, time.monotonic_ns()

    start = time.monotonic()
    try:
        with monitor, ThreadPoolExecutor(4) as pool:
            jobs = dict(idle=pool.submit(timed, "idle", idle), edge=pool.submit(timed, "edge", edge),
                        word=pool.submit(timed, "word", office, "word", "docx", check_docx),
                        excel=pool.submit(timed, "excel", office, "excel", "xlsx", check_xlsx))
            while not all(job.done() for job in jobs.values()):
                monitor.sample()
                processes.sample()
                time.sleep(.02)
    finally:
        processes.close()
    row = monitor.summary(max(t[0] for t in intervals.values()) / 1e9, min(t[1] for t in intervals.values()) / 1e9)
    if "engine" in diagnostics.get("excel", {}):
        row["excel"] = diagnostics["excel"]
    row["elapsedMs"] = round((time.monotonic() - start) * 1000, 1)
    row["appMs"] = {key: round((b - a) / 1e6, 1) for key, (a, b) in intervals.items()}
    row["errors"] = {key: type(job.exception()).__name__ for key, job in jobs.items() if job.exception()}
    for app, ext, check in (("excel", "xlsx", check_xlsx), ("word", "docx", check_docx)):
        if app in row["errors"]:
            detail = diagnostics.get(app, {})
            detail["phase"] = phases.get(app, "unknown")
            detail["xmlAfterRun"] = inspect_output(root / ("notice." + ext), text, check)
            row.setdefault("officeFailures", {})[app] = detail
    row["effectsVerified"] = [key for key in jobs if key not in row["errors"]]
    row["distinctDesktops"] = len(monitor.desktops) == 2 and monitor.original not in monitor.desktops
    row["inputsIntact"] = digest(source) == sha and digest(exe) == pin
    events = row["foreground"]
    if row["errors"] or not row["inputsIntact"] or not row["distinctDesktops"] or events["owned"]:
        row["status"] = "FAILED"
    elif (events["unknown"] or row["clipboardObservation"] != "NO_CHANGE_OBSERVED" or not row["requestOverlapMs"]
          or (not row["foregroundEndpointsEqual"] and not events["preExisting"])):
        row["status"] = "PARTIAL"
    else:
        row["status"] = "VERIFIED"
    # On failure a detached worker may still be publishing. Preserve for local inspection.
    if not row["errors"]:
        try:
            shutil.rmtree(root)
        except OSError:
            row["cleanupPending"] = True
            if row["status"] == "VERIFIED":
                row["status"] = "PARTIAL"
    row["latency"] = latency(row, begin, time.monotonic_ns(), intervals, stages, processes)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    try:
        result = run(args.exe.resolve(strict=True), args.sha256.lower())
    except Exception as error:
        result = dict(status="FAILED", error=type(error).__name__)
    print(json.dumps(result))
    sys.exit(0 if result["status"] == "VERIFIED" else 1)
