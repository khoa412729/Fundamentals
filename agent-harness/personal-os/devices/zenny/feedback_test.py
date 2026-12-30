"""Cross-check a native checkbox using UIA, application events and streamed pixels."""
from contextlib import ExitStack
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import time

from watch_test import first_rgb


def main():
    exe, fixture = map(Path, sys.argv[1:])
    with ExitStack() as cleanup:
        def start(*args):
            p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            cleanup.callback(p.wait)
            cleanup.callback(p.kill)
            return p

        def request(p, line):
            p.stdin.write((line + "\n").encode())
            p.stdin.flush()
            return json.loads(p.stdout.readline())

        f = start(fixture, "uia")
        root, box = (str(int(f.stdout.readline())) for _ in range(2))
        pid = str(f.pid)
        watch = start(exe, "watch", root, pid, "16", "png")
        initial = json.loads(watch.stdout.readline())
        assert first_rgb(initial) == bytes([0, 80, 100])
        wrong = start(exe, "uia", root, "0")
        assert request(wrong, "ensure " + box + " On 500")["status"] == "TARGET_MISMATCH"
        wrong.stdin.close()
        assert wrong.wait() == 0
        client = start(exe, "uia", root, pid)
        listing = request(client, "controls")
        assert listing["status"] == "OBSERVED" and listing["missing"] == 0
        candidates = [x for x in listing["controls"] if x["role"] == "ControlType.CheckBox"]
        assert len(candidates) == 1 and str(candidates[0]["hwnd"]) == box
        assert candidates[0]["enabled"] and candidates[0]["state"] == "Off"
        before = request(client, "read " + box)
        print("initial", before, flush=True)
        assert before["after"] == "Off" and before["role"] == "ControlType.CheckBox"
        assert request(client, "ensure 0 On 500")["status"] == "TARGET_MISMATCH"
        assert request(client, "ensure " + root + " On 500")["status"] == "UNSUPPORTED"
        assert request(f, "disable") == 0
        disabled = request(client, "ensure " + box + " On 500")
        assert disabled["status"] == "DISABLED" and not disabled["attempted"], disabled
        assert request(f, "enable") == 0
        stale = request(client, "ensure " + box + " On 100 On")
        assert stale["status"] == "STALE" and not stale["attempted"]
        assert request(f, "hold") == 0
        held = request(client, "ensure " + box + " On 100 Off")
        assert held["status"] == "RECONCILE" and held["attempted"], held
        assert request(f, "release") == 0
        instant = request(client, "wait " + box + " Off 0")
        assert instant["status"] == "OBSERVED" and instant["reads"] == 1 and not instant["hookActive"]
        timeout = request(client, "wait " + box + " On 180")
        assert timeout["status"] == "TIMEOUT" and timeout["waitElapsedMs"] >= 180, timeout
        assert not timeout["attempted"] and request(f, "count") == 0
        assert request(f, "hints") == 0
        hinted = request(client, "wait " + box + " On 750")
        assert request(f, "silent") == 0
        assert hinted["hookActive"] and hinted["stateEvents"] > 0, hinted
        assert hinted["status"] == "TIMEOUT" and hinted["after"] == "Off", hinted
        assert not hinted["attempted"] and hinted["reads"] > 2, hinted
        print("explicit WinEvent hints", hinted, flush=True)
        observer = start(exe, "uia", root, pid)
        assert request(observer, "read " + box)["after"] == "Off"
        observer.stdin.write(("wait " + box + " On 3000\n").encode())
        observer.stdin.flush()
        time.sleep(.15)
        delays, effects = [], []
        seq = initial["seq"]
        focus = clipboard = intermediate = 0
        for i in range(1, 21):
            desired = "On" if i % 2 else "Off"
            line = "ensure " + box + " " + desired + " 1500"
            start_time = time.perf_counter()
            result = request(client, line)
            effects.append(round((time.perf_counter() - start_time) * 1000, 2))
            if result["status"] != "VERIFIED":
                print("event count", request(f, "count"), request(client, "read " + box), flush=True)
            assert result["status"] == "VERIFIED" and result["attempted"], result
            assert result["after"] == desired and result["before"] != desired
            if i == 1:
                observed = json.loads(observer.stdout.readline())
                assert observed["status"] == "OBSERVED" and observed["after"] == "On", observed
                assert not observed["attempted"] and observed["reads"] >= 1
                print("peer observation", observed, flush=True)
                observer.stdin.close()
                assert observer.wait(timeout=10) == 0
            focus += int(result["foregroundEndpointsEqual"])
            clipboard += int(result["clipboardSequenceEqual"])
            while True:
                image = json.loads(watch.stdout.readline())
                assert image["seq"] > seq
                seq = image["seq"]
                if first_rgb(image) == bytes([220 if i % 2 else 0, 80, 100]):
                    break
                intermediate += 1
            delays.append(round((time.perf_counter() - start_time) * 1000, 2))
            repeat = request(client, line)
            assert repeat["status"] == "ALREADY_MATCHES" and not repeat["attempted"]
            assert request(f, "count") == i
        print("PASS effects=20 repeats=20 focus_equal", focus, "clipboard_equal", clipboard,
              "intermediate", intermediate, "method", result["method"], "semantic_ms", median(effects), "combined_ms", median(delays),
              "p95", sorted(delays)[18], "max", max(delays), flush=True)
        watch.stdin.close()
        assert watch.wait(timeout=10) == 0
        f.stdin.close()
        assert f.wait(timeout=10) == 0
        assert request(client, "ensure " + box + " On 500")["status"] == "TARGET_MISMATCH"
        client.stdin.close()
        assert client.wait(timeout=10) == 0


if __name__ == "__main__":
    main()
