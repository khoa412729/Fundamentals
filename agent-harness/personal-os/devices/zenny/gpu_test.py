"""One-shot WGC hardware capture of the synthetic, offscreen test window."""
import json
import subprocess
import sys
import time

from watch_test import first_rgb


def main():
    exe, fixture = sys.argv[1:3]
    with subprocess.Popen([fixture], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as f:
        try:
            hwnd = str(int(f.stdout.readline()))

            def capture(pid):
                p = subprocess.run([exe, "gpu", hwnd, str(pid)], stdout=subprocess.PIPE, timeout=15)
                row = json.loads(p.stdout)
                assert p.returncode == (0 if row["status"] == "CAPTURED" else 1), p.returncode
                return row

            assert capture(f.pid + 1) == {"status": "TARGET_MISMATCH"}
            for red in (0, 7):
                f.stdin.write(("%d\n" % red).encode())
                f.stdin.flush()
                assert int(f.stdout.readline()) == red
                time.sleep(.15)
                row = capture(f.pid)
                if (not red and "--require" not in sys.argv and row["status"] == "FAILED"
                        and row.get("stage") in ("hardware", "activation", "window", "capture")
                        and row["code"] & 0xffffffff in (0x887A0004, 0x80040154, 0x80070005, 0x80070032)):
                    print("SKIP hardware or capture unavailable", row)
                    return
                assert row["status"] == "CAPTURED", row.get("code", row["status"])
                actual = first_rgb(row)
                del row["png"]
                print(row, "pixel", list(actual), flush=True)
                assert actual == bytes([red, 80, 100]), actual
                assert row["width"] > 0 and row["height"] > 0
                assert all(row[k] >= 0 for k in ("setupMs", "captureMs", "readbackMs", "encodeMs"))
        finally:
            f.stdin.close()
            if f.wait(timeout=5) != 0:
                raise RuntimeError("fixture failed")


if __name__ == "__main__":
    main()
