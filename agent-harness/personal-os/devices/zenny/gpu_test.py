"""One-shot WGC hardware capture of the synthetic, non-activating test window."""
import ctypes
import json
import subprocess
import sys
import time

from watch_test import first_rgb


def main():
    exe, fixture = sys.argv[1:3]
    with subprocess.Popen([fixture, "gpu"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as f:
        try:
            hwnd = str(int(f.stdout.readline()))

            # Fully off-screen windows may be uncomposed (all black). Use only
            # our tiny fixture, bottom of Z order, SWP_NOACTIVATE.
            user = ctypes.windll.user32
            user.SetThreadDpiAwarenessContext(-4)
            assert user.SetWindowPos(int(hwnd), 1, 0, 0, 320, 180, 16)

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
            with subprocess.Popen([exe, "gpu", hwnd, str(f.pid), "3"], stdout=subprocess.PIPE) as live:
                for seq, red in enumerate((7, 3, 9), 1):
                    if seq > 1:
                        f.stdin.write(("%d\n" % red).encode())
                        f.stdin.flush()
                        assert int(f.stdout.readline()) == red
                    frame = json.loads(live.stdout.readline())
                    assert frame["status"] == "CAPTURED" and frame["seq"] == seq, frame["status"]
                    assert first_rgb(frame) == bytes([red, 80, 100])
                    print("gpu frame", seq, *(round(frame[k], 2) for k in
                          ("setupMs", "captureMs", "readbackMs", "encodeMs")), flush=True)
                assert live.wait(timeout=10) == 0
            messages = [
                dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18",
                    capabilities={}, clientInfo=dict(name="gpu", version="1"))),
                dict(method="notifications/initialized"),
                dict(id=2, method="tools/call", params=dict(name="zenny_gpu",
                    arguments=dict(root=hwnd, pid=str(f.pid))))]
            wire = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
            replies = subprocess.check_output([exe, "mcp"], input=wire.encode(), timeout=20)
            meta, image = json.loads(replies.splitlines()[-1])["result"]["content"]
            assert json.loads(meta["text"])["status"] == "CAPTURED"
            assert first_rgb(dict(png=image["data"])) == bytes([9, 80, 100])
            print("PASS hardware MCP pixels")
            with subprocess.Popen([exe, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as client:
                def send(message):
                    client.stdin.write((json.dumps(dict(jsonrpc="2.0", **message)) + "\n").encode())
                    client.stdin.flush()

                def call(name, fields, error=False):
                    send(dict(id=3, method="tools/call", params=dict(name="zenny_gpu_" + name, arguments=fields)))
                    result = json.loads(client.stdout.readline())["result"]
                    assert result["isError"] == error
                    info, *images = result["content"]
                    return json.loads(info["text"]), images

                send(messages[0])
                assert "result" in json.loads(client.stdout.readline())
                send(messages[1])
                target = dict(root=hwnd, pid=str(f.pid))
                first, images = call("open", target)
                assert first_rgb(dict(png=images[0]["data"])) == bytes([9, 80, 100])
                query = dict(target, token=first["token"], waitMs="90")
                same, images = call("next", query)
                assert same["status"] == "UNCHANGED" and not images
                assert call("next", dict(query, pid="0"), True)[0]["status"] == "TARGET_MISMATCH"
                started = time.perf_counter()
                f.stdin.write(b"5\n")
                f.stdin.flush()
                assert int(f.stdout.readline()) == 5
                changed, images = call("next", dict(query, waitMs="2500"))
                elapsed = (time.perf_counter() - started) * 1000
                assert first_rgb(dict(png=images[0]["data"])) == bytes([5, 80, 100])
                assert changed["setupMs"] == 0 and changed["token"] != first["token"]
                latest, images = call("next", dict(query, token="", waitMs="0"))
                assert latest["token"] == changed["token"] and len(images) == 1
                assert call("close", {})[0]["status"] == "CLOSED"
                assert call("next", query, True)[0]["status"] == "OPEN_REQUIRED"
                call("open", target)
                client.stdin.close()
                assert client.wait(timeout=10) == 0
                print("PASS GPU MCP warm change ms", round(elapsed, 2), "age", changed["ageMs"], flush=True)
            f.stdin.write(b"100\n")
            f.stdin.flush()
            assert int(f.stdout.readline()) == 100
            time.sleep(.15)
            with subprocess.Popen([exe, "gpu", hwnd, str(f.pid), "3", "tiles"],
                                  stdout=subprocess.PIPE) as live:
                full = json.loads(live.stdout.readline())
                assert full["baseSeq"] == 0 and first_rgb(full) == bytes([100, 80, 100])
                for seq in (2, 3):
                    red = 99 + seq
                    f.stdin.write(("%d\n" % red).encode())
                    f.stdin.flush()
                    assert int(f.stdout.readline()) == red
                    patch = json.loads(live.stdout.readline())
                    assert patch["seq"] == seq and patch["baseSeq"] == seq - 1
                    assert patch["png"] is None and patch["metrics"]["rect"] == [0, 0, 128, 128]
                    tile, = patch["tiles"]
                    assert tile["x"] == tile["y"] == 0 and first_rgb(tile) == bytes([red, 80, 100])
                    print("GPU tile base64 chars", len(full["png"]), len(tile["png"]),
                          "compare/encode ms", patch["compareMs"], patch["encodeMs"])
                assert live.wait(timeout=10) == 0
            for command in (b"stop\n", b""):
                with subprocess.Popen([exe, "gpu", hwnd, str(f.pid), "live", "tiles"],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE) as live:
                    first = json.loads(live.stdout.readline())
                    assert first["baseSeq"] == 0 and first["seq"] == 1
                    if command:
                        # Keep the session idle past the finite-mode timeout.
                        time.sleep(3.15)
                        assert live.poll() is None
                        live.stdin.write(b"key\n")
                        live.stdin.flush()
                        time.sleep(.1)
                        f.stdin.write(b"103\n")
                        f.stdin.flush()
                        assert int(f.stdout.readline()) == 103
                        key = json.loads(live.stdout.readline())
                        assert key["baseSeq"] == 0 and key["seq"] == 2 and key["png"]
                        live.stdin.write(command)
                    live.stdin.close()
                    assert live.wait(timeout=10) == 0
                    rows = [json.loads(line) for line in live.stdout]
                    assert rows[-1]["status"] == "STOPPED"
                    assert rows[-1]["sent"] == first["seq"] + len(rows) - 1 + int(bool(command))
                    if command:
                        # A key request may be served before or after the repaint.
                        assert first_rgb(key) in (bytes([102, 80, 100]), bytes([103, 80, 100]))
                    print("PASS live", "stop" if command else "EOF", rows[-1])
        finally:
            f.stdin.close()
            if f.wait(timeout=5) != 0:
                raise RuntimeError("fixture failed")


if __name__ == "__main__":
    main()
