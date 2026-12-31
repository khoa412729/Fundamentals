"""Check each semantic transition against a fresh composed frame in one MCP session."""
import ctypes
import json
import statistics
import subprocess
import sys
import time

from watch_test import first_rgb


def main(exe, fixture):
    def start(*args):
        return subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    with start(fixture, "uia") as window, start(exe, "mcp") as client:
        request_id = 0

        def send(method, params, notify=False):
            nonlocal request_id
            request_id += 1
            payload = dict(jsonrpc="2.0", method=method, params=params)
            if not notify:
                payload["id"] = request_id
            client.stdin.write((json.dumps(payload) + "\n").encode())
            client.stdin.flush()
            if not notify:
                reply = json.loads(client.stdout.readline())
                assert reply["id"] == request_id
                return reply["result"]

        def tool(name, args, error=False):
            result = send("tools/call", dict(name="zenny_" + name, arguments=args))
            assert result["isError"] == error, name
            info, *images = result["content"]
            return json.loads(info["text"]), images

        try:
            root, box = [str(int(window.stdout.readline())) for _ in range(2)]
            user = ctypes.windll.user32
            user.SetThreadDpiAwarenessContext(-4)
            assert user.SetWindowPos(int(root), 1, 0, 0, 320, 180, 16)
            send("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                    clientInfo=dict(name="feedback", version="1")))
            send("notifications/initialized", {}, True)
            target = dict(root=root, pid=str(window.pid))
            field = dict(target, hwnd=box)
            assert tool("read", field)[0]["after"] == "Off"
            frame, images = tool("gpu_open", target)
            assert first_rgb(dict(png=images[0]["data"])) == bytes([0, 80, 100])
            samples = []
            for expected, desired, red in [("Off", "On", 220), ("On", "Off", 0)] * 10:
                action = dict(field, expected=expected, desired=desired, waitMs="1500")
                started = time.perf_counter()
                result, _ = tool("toggle", action)
                assert result["status"] == "VERIFIED" and result["after"] == desired
                # UIA can settle before composition. Drain intermediate paints without replay.
                while time.perf_counter() - started < 3:
                    frame, images = tool("gpu_next", dict(target, token=frame["token"], waitMs="500"))
                    if images and first_rgb(dict(png=images[0]["data"])) == bytes([red, 80, 100]):
                        break
                else:
                    raise AssertionError("No matching composed frame")
                samples.append((time.perf_counter() - started) * 1000)
                assert tool("toggle", action, True)[0]["status"] == "STALE"
            assert tool("gpu_close", {})[0]["status"] == "CLOSED"
            window.stdin.write(b"count\n")
            window.stdin.flush()
            assert int(window.stdout.readline()) == len(samples)
            print("PASS 20 UIA transitions + GPU pixels, ms median/p95/max",
                  *(round(x, 2) for x in (statistics.median(samples), sorted(samples)[18], max(samples))))
        finally:
            for process in (client, window):
                process.stdin.close()
                if process.wait(timeout=10):
                    raise RuntimeError("Worker failed")


if __name__ == "__main__":
    main(*sys.argv[1:])
