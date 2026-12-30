"""Cross-process synthetic Windows capture. Never target a personal window."""
import base64
import zlib
import json
from pathlib import Path
import subprocess
import sys
import time
from threading import Timer
from contextlib import ExitStack
from statistics import median


def first_rgb(frame):
    png = base64.b64decode(frame["png"])
    assert png.startswith(b"\x89PNG") and png[24:26] == bytes([8, 2])
    offset = 8
    compressed = bytearray()
    while offset < len(png):
        size = int.from_bytes(png[offset:offset + 4], "big")
        if png[offset + 4:offset + 8] == b"IDAT":
            compressed.extend(png[offset + 8:offset + 8 + size])
        offset += 12 + size
    # Every standard PNG filter predicts zero for the first pixel of row zero.
    return zlib.decompress(compressed)[1:4]


def main():
    exe = Path(sys.argv[1]).resolve()
    fixture = Path(sys.argv[2]).resolve()
    with ExitStack() as stack:
        def start(*args):
            p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            def close():
                if p.poll() is None:
                    p.kill()
                p.wait()
            stack.callback(close)
            return p

        f = start(fixture)
        hwnd = int(f.stdout.readline())
        def set_value(i):
            f.stdin.write(("%d\n" % i).encode())
            f.stdin.flush()
            assert int(f.stdout.readline()) == i

        def watch(*extra):
            return start(exe, "watch", str(hwnd), str(f.pid), "16", *extra)

        def read(p):
            return json.loads(p.stdout.readline())

        bad = start(exe, "watch", str(hwnd), "0", "16")
        assert read(bad)["reason"] == "TARGET_MISMATCH"
        assert bad.wait() == 1
        p = watch("png")
        first = read(p)
        assert first["type"] == "frame", first
        assert first_rgb(first) == bytes([0, 80, 100]), first_rgb(first)
        observed = [first["png"]]
        samples = []
        time.sleep(.16)
        for i in range(1, 11):
            t = time.perf_counter()
            set_value(i)
            item = read(p)
            samples.append(round((time.perf_counter() - t) * 1000, 2))
            assert item["seq"] == i + 1 and item["png"] not in observed
            assert first_rgb(item) == bytes([i, 80, 100]), first_rgb(item)
            observed.append(item["png"])
        # Stop draining the pipe to exercise the latest-only slot.
        for i in range(11, 29):
            set_value(i)
            time.sleep(.05)
        p.stdin.write(b"stop\n")
        p.stdin.flush()
        while True:
            end = read(p)
            if end["type"] == "end":
                break
        assert p.wait() == 0 and end["reason"] == "STOPPED"
        assert end["samples"] > end["changes"] and end["replaced"] > 0, end
        print(first["width"], first["height"], "latency_ms", samples, "median", median(samples), "summary", end, flush=True)
        q = watch()
        assert read(q)["png"] is None
        q.stdin.close()
        assert read(q)["reason"] == "STOPPED" and q.wait() == 0
        q = watch()
        assert read(q)["png"] is None
        f.stdin.close()
        assert f.wait() == 0
        lost = read(q)
        assert lost["reason"] in ("TARGET_LOST", "TARGET_UNAVAILABLE", "CAPTURE_FAILED"), lost
        assert q.wait() == 1
        print("PASS metadata, EOF, binding, target loss", lost["reason"])


        # Use physical pixels for an odd-sized bottom edge and two far-apart changes.
        f = start(fixture, "hd")
        hwnd = int(f.stdout.readline())
        p = watch("tiles")
        first = read(p)
        assert first["png"] and first["baseSeq"] == 0
        assert (first["width"], first["height"]) == (1920, 1080), (first["width"], first["height"])
        last = first["seq"]
        for i in range(1, 7):
            set_value(i)
            item = read(p)
            assert item["baseSeq"] == last and item["seq"] == last + 1
            last = item["seq"]
            assert item["png"] is None
            assert item["metrics"]["rect"] == [0, 1024, 1920, 56]
            assert abs(item["metrics"]["ratio"] - 2 / 135) < 1e-8
            patches = {(t["x"], t["y"]): t for t in item["tiles"]}
            assert set(patches) == {(0, 1024), (1792, 1024)}
            for x in (0, 1792):
                tile = patches[x, 1024]
                raw = base64.b64decode(tile["png"])
                assert raw[16:24] == bytes.fromhex("0000008000000038")
                assert first_rgb(tile) == bytes([0, 0, 128])
                if x == (0 if i % 2 else 1792):
                    assert tile["png"] != patches[1792-x, 1024]["png"]
        # Stall the reader. A sequence gap must be followed by a standalone PNG.
        for i in range(20, 36):
            set_value(i)
            time.sleep(.08)
        time.sleep(.25)
        # Drain the pending keyframe before requesting stop.
        Timer(1.0, p.stdin.close).start()
        gaps = 0
        while True:
            item = read(p)
            if item["type"] == "end":
                break
            assert item["seq"] > last
            if item["seq"] > last + 1:
                gaps += 1
                assert item["png"] and item["baseSeq"] == 0
            if not item["png"]:
                assert item["baseSeq"] == last
            last = item["seq"]
        assert p.wait() == 0 and item["patchFrames"] >= 6
        assert item["replaced"] > 0 and gaps > 0, item
        print("tiles", item, "observed gaps", gaps)
        p = watch("tiles")
        assert read(p)["png"]
        set_value(50)
        while True:
            resized = read(p)
            if resized["width"] != 1920:
                break
        assert resized["width"] == 641 and resized["height"] == 361
        assert resized["png"] and resized["baseSeq"] == 0
        p.stdin.close()
        while read(p)["type"] != "end":
            pass
        assert p.wait() == 0
        f.stdin.close()
        assert f.wait() == 0
        print("PASS 1080p edge tiles, delayed reader and resize")


if __name__ == "__main__":
    main()
