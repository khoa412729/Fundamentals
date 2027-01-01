"""Bounded opt-in multi-app exercise with aggregate device activity counts.

Run in a fresh Python process, not in an application with its own raw-input
registrations. Read RID_HEADER only. No keys, buttons, coordinates, device
identities, titles or clipboard data. Device events can include virtual HID.

Use --summary RUN.jsonl to report the recorded batches including misses and
unverified observations. Percentiles cover verified concurrent batches only.
"""
import argparse
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
import time

import isolation_test as iso


class Registration(c.Structure):
    _fields_ = [('page', w.USHORT), ('usage', w.USHORT), ('flags', w.DWORD), ('target', w.HWND)]


class Header(c.Structure):
    _fields_ = [('kind', w.DWORD), ('size', w.DWORD), ('device', w.HANDLE), ('word', w.WPARAM)]


class DeviceMonitor(iso.Monitor):
    def devices(self, flags, window):
        # RIDEV_INPUTSINK on a message-only window, or RIDEV_REMOVE.
        devices = (Registration * 2)(*(Registration(1, usage, flags, window) for usage in (2, 6)))
        return self.user.RegisterRawInputDevices(devices, len(devices), c.sizeof(Registration))

    def __enter__(self):
        self.received = None
        self.unknown = 0
        super().__enter__()
        if self.window and self.devices(0x100, self.window):
            self.received = []
        return self

    def observe_message(self, msg):
        if self.received is None or msg.hWnd != self.window or msg.message != 0xff:
            return
        header = Header()
        size = w.UINT(c.sizeof(header))
        result = self.user.GetRawInputData(w.HANDLE(msg.lParam), 0x10000005, c.byref(header),
                                           c.byref(size), c.sizeof(header))
        if result != c.sizeof(header) or not header.device or header.kind not in (0, 1):
            self.unknown += 1
        else:
            # Bound the event lifetime to this batch. Reject buffered events
            # from before the overlap using GetTickCount time, including wrap.
            age = (c.windll.kernel32.GetTickCount() - msg.time) & 0xffffffff
            now = time.monotonic()
            self.received.append((now - (age + 16) / 1000, now, header.kind))

    def __exit__(self, *args):
        try:
            if self.received is not None:
                iso.require(self.devices(1, None))
        finally:
            super().__exit__(*args)

    def summary(self, start, end):
        result = super().summary(start, end)
        counts = None
        if self.received is not None:
            counts = {key: sum(t == kind and start <= a <= b <= end for a, b, t in self.received)
                      for kind, key in enumerate(('mouse', 'keyboard'))}
            self.received.clear()
        result.update(deviceEventsDuringOverlap=counts, unclassifiedEvents=self.unknown)
        return result


def exercise(exe, sha, seconds, interval, receipt):
    if not (math.isfinite(interval) and interval > 0 and math.isfinite(seconds) and seconds >= 0):
        raise ValueError('invalid timing')
    start = time.monotonic()
    due = start
    complete = True
    with receipt.open('x', encoding='utf-8') as stream:
        while True:
            while time.monotonic() < due:
                time.sleep(min(1., max(0., due - time.monotonic())))
                if receipt.with_suffix(".stop").exists():
                    return 2
            if receipt.with_suffix(".stop").exists():
                return 2
            try:
                row = iso.run(exe, sha, monitor_type=DeviceMonitor)
            except Exception as error:
                row = dict(status='FAILED', error=type(error).__name__)
            now = time.monotonic()
            row.update(observedUtc=datetime.now(timezone.utc).isoformat(),
                       elapsedSeconds=round(now - start, 2))
            print(json.dumps(row), file=stream, flush=True)
            if row['status'] == 'FAILED':
                return 1
            complete &= row['status'] == 'VERIFIED'
            if now - start >= seconds:
                return 0 if complete else 2
            due = min(start + seconds, max(now, due + interval))


def percentiles(values):
    """Nearest-rank percentiles in milliseconds, including slow successes."""
    ordered = sorted(values)
    if not ordered:
        return None
    return dict(p50=ordered[math.ceil(len(ordered) * .50) - 1],
                p95=ordered[math.ceil(len(ordered) * .95) - 1], maximum=ordered[-1])


def summarize(lines):
    # Never echo a receipt, an unexpected field, or timestamps. An incomplete
    # final line and older receipts without process evidence stay in the count.
    total = met = 0
    batches = []
    paths = {name: [] for name in iso.TASKS}
    for line in lines:
        total += 1
        try:
            row = json.loads(line)
            timing = row["latency"]
            ns = timing["totalNs"]
            iso.require(row["status"] == "VERIFIED" and set(row["effectsVerified"]) == set(iso.TASKS)
                        and row["requestOverlapMs"] > 0 and timing["processSamples"] > 0
                        and type(ns) is int and ns > 0)
            hit = ns <= 5_000_000_000
            iso.require(timing["local5s"] == ("MET" if hit else "MISSED"))
            values = [timing["paths"][name]["durationMs"] for name in paths]
            iso.require(all(type(ms) in (int, float) and math.isfinite(ms)
                            and 0 <= ms <= round(ns / 1e6, 3) for ms in values))
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
            continue
        met += hit
        batches.append(round(ns / 1e6, 3))
        for name, value in zip(paths, values):
            paths[name].append(value)
    return dict(recorded=total, met5s=met, missed5s=len(batches) - met,
                unverified=total - len(batches), allRecordedMet=bool(total and met == total),
                localBatchMs=percentiles(batches), pathMs={name: percentiles(v) for name, v in paths.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    if sys.argv[1:2] == ["--summary"]:
        parser.add_argument("--summary", type=Path, required=True)
        with parser.parse_args().summary.open("rb") as source:
            summary = summarize(source)
        print(json.dumps(summary))
        raise SystemExit(0 if summary["allRecordedMet"] else 2)
    parser.add_argument('exe', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('receipt', type=Path)
    parser.add_argument('--seconds', type=float, required=True)
    parser.add_argument('--interval', type=float, required=True)
    args = parser.parse_args()
    raise SystemExit(exercise(args.exe.resolve(strict=True), args.sha256.lower(), args.seconds,
                              args.interval, args.receipt))
