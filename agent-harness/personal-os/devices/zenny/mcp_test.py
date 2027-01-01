"""Exercise actual stdio, native effects and reconnect without model calls."""
from contextlib import ExitStack
import base64
import struct
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def main():
    exe, fixture = map(Path, sys.argv[1:])
    version = json.loads(subprocess.check_output([exe, "native-status"], timeout=10))["version"]
    with ExitStack() as cleanup:
        def start(*args):
            p = subprocess.Popen(args, stdin=-1, stdout=-1)
            cleanup.callback(p.wait)
            cleanup.callback(p.kill)
            return p

        def send(method, params, rid=None):
            msg = dict(jsonrpc="2.0", method=method, params=params)
            if rid is not None:
                msg["id"] = rid
            client.stdin.write((json.dumps(msg, ensure_ascii=False) + "\n").encode())
            client.stdin.flush()

        def rpc(method, params, rid="test"):
            send(method, params, rid)
            msg = json.loads(client.stdout.readline())
            assert msg["id"] == rid and msg["jsonrpc"] == "2.0"
            return msg

        def connect():
            nonlocal client
            client = start(exe, "mcp")
            assert rpc("tools/list", {})["error"]["code"] == -32600
            init = rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                       clientInfo=dict(name="test", version="1")), 0)["result"]
            assert init["protocolVersion"] == "2025-06-18"
            assert init["serverInfo"] == {"name": "zenny-harness", "version": version}
            send("notifications/initialized", {})
            assert rpc("ping", {})["result"] == {}

        def tool(name, args, failed=False):
            r = rpc("tools/call", dict(name="zenny_"+name, arguments=args))["result"]
            assert r["isError"] == failed, r
            return json.loads(r["content"][0]["text"])

        client = None
        connect()
        tools = rpc("tools/list", {})["result"]["tools"]
        assert len(tools) == len({t["name"] for t in tools}) == 55
        assert {"zenny_art_inspect","zenny_art_produce","zenny_art_revise","zenny_art_status","zenny_art_reuse"} <= {t["name"] for t in tools}
        assert {"zenny_art_study","zenny_art_layers","zenny_art_soundtrack"} <= {t["name"] for t in tools}
        assert any(t["name"] == "zenny_art_related" for t in tools)
        assert tool("art_guide", {"topic": "direction"})["role"] == "advisory"
        assert "results" in tool("art_recall", {"query": "test-placeholder"})
        assert any(t["name"] == "zenny_material_export" for t in tools)
        for name in ("zenny_child_status", "zenny_child_workflow_start", "zenny_handoff_prepare", "zenny_art_run"):
            assert rpc("tools/call", dict(name=name, arguments={}))["error"]["code"] == -32602
        assert tool("art", {})["fallback"] is False
        assert tool("status", {})["nativeCopy"]
        assert rpc("tools/call", dict(name="missing"))["error"]["code"] == -32602
        client.stdin.write(b"{\n")
        client.stdin.flush()
        assert json.loads(client.stdout.readline())["error"]["code"] == -32700
        root = Path(cleanup.enter_context(tempfile.TemporaryDirectory()))
        src, dst = root / "Ti\u1ebfng.txt", root / "Vi\u1ec7t.txt"
        src.write_bytes(b"local synthetic evidence")
        args = dict(source=str(src), target=str(dst))
        # A notification is not a tool invocation.
        send("tools/call", dict(name="zenny_copy", arguments=args))
        rpc("ping", {})
        assert not dst.exists()
        send("tools/call", dict(name="zenny_copy", arguments=args), 1)
        deadline = time.monotonic()+10
        while time.monotonic() < deadline:
            try:
                if dst.read_bytes() == src.read_bytes():
                    break
            except (FileNotFoundError, PermissionError):
                pass
            time.sleep(.01)
        assert dst.read_bytes() == src.read_bytes()
        client.kill()
        client.wait()
        connect()
        assert tool("copy", args)["status"] == "ALREADY_MATCHES"
        src.write_bytes(b"different")
        assert tool("copy", args, True)["status"] == "UNVERIFIED"
        assert dst.read_bytes() == b"local synthetic evidence"
        f = start(fixture, "uia")
        window, child = [str(int(f.stdout.readline())) for _ in range(2)]
        target = dict(root=window, pid=str(f.pid))
        controls = tool("controls", target)["controls"]
        assert any(str(x["hwnd"]) == child for x in controls)
        target["hwnd"] = child
        assert tool("read", target)["after"] == "Off"
        wait = dict(target, desired="On", waitMs="35")
        timeout = tool("wait", wait, True)
        assert timeout["status"] == "TIMEOUT" and timeout["after"] == "Off"
        wait["waitMs"] = "1500"
        send("tools/call", dict(name="zenny_wait", arguments=wait), 72)
        time.sleep(.10)
        action = dict(target, expected="Off", desired="On", waitMs="1500")
        observer = client
        connect()
        assert tool("toggle", action)["status"] == "VERIFIED"
        peer, client = client, observer
        observed = json.loads(client.stdout.readline())
        assert observed["id"] == 72 and not observed["result"]["isError"]
        state = json.loads(observed["result"]["content"][0]["text"])
        assert state["after"] == "On" and not state["attempted"]
        print("wait", state["reads"], state["waitElapsedMs"])
        peer.stdin.close()
        assert peer.wait(timeout=10) == 0
        assert tool("toggle", action, True)["status"] == "STALE"
        assert tool("read", target)["after"] == "On"
        f.stdin.write(b"count\n")
        f.stdin.flush()
        assert int(f.stdout.readline()) == 1
        f.stdin.close()
        assert f.wait(timeout=10) == 0
        assert tool("read", target, True)["status"] == "TARGET_MISMATCH"
        assert tool("wait", wait, True)["status"] == "TARGET_MISMATCH"
        import ctypes
        host = start(sys.executable, "-B", Path(__file__).with_name("text_test.py"), "--host")
        root, edit, locked, secret, *_ = json.loads(host.stdout.readline())
        field = dict(root=str(root), pid=str(host.pid), hwnd=str(edit), desired="Ti\u1ebfng Vi\u1ec7t \U0001f331")
        write = dict(field, expected="", waitMs="1000")
        assert tool("matches", field)["status"] == "DIFFERENT"
        result = tool("text", write)
        assert result["status"] == "VERIFIED" and field["desired"] not in str(result)
        assert tool("matches", field)["status"] == "MATCH"
        assert tool("text", dict(write, desired="other"), True)["status"] == "STALE"
        assert tool("text", dict(write, hwnd=str(locked)), True)["status"] == "READ_ONLY"
        assert tool("matches", dict(field, hwnd=str(secret)), True)["status"] == "PASSWORD_FIELD"
        buf = ctypes.create_unicode_buffer(128)
        ctypes.windll.user32.SendMessageW(ctypes.c_void_p(edit), 13, len(buf), buf)
        assert buf.value == field["desired"]
        restore = dict(write, expected=field["desired"], desired="")
        steps = [dict(name="zenny_text", arguments=restore),
                 dict(name="zenny_matches", arguments=dict(field, desired="")),
                 dict(name="zenny_text", arguments=write)]
        done = tool("batch", dict(steps=steps))
        assert [x["status"] for x in done["results"]] == ["VERIFIED", "MATCH", "VERIFIED"]
        stopped = tool("batch", dict(steps=[steps[0], steps[0], steps[2]]), True)
        assert stopped["remaining"] == 1 and stopped["results"][1]["status"] == "STALE"
        assert tool("matches", dict(field, desired=""))["status"] == "MATCH"
        from watch_test import first_rgb
        visual = start(fixture)
        area = dict(root=visual.stdout.readline().decode().strip(), pid=str(visual.pid))
        def image_call(name, args, red):
            reply = rpc("tools/call", dict(name="zenny_"+name, arguments=args))["result"]
            assert not reply["isError"]
            info, image = reply["content"]
            assert image["type"] == "image" and image["mimeType"] == "image/png"
            assert first_rgb(dict(png=image["data"])) == bytes([red, 80, 100])
            meta = json.loads(info["text"])
            png = base64.b64decode(image["data"])
            assert struct.unpack(">II", png[16:24]) == (meta["width"], meta["height"])
            meta["pngBytes"] = len(png)
            return meta
        assert tool("frame", dict(area, pid="0"), True)["status"] == "TARGET_MISMATCH"
        first = image_call("frame", area, 0)
        small = image_call("preview", dict(area, maxEdge="80"), 0)
        assert (small["width"], small["height"]) == (80, 45), small
        assert (small["sourceWidth"], small["sourceHeight"]) == (first["width"], first["height"])
        print("preview", small["sourceWidth"], small["sourceHeight"], first["pngBytes"], small["pngBytes"])
        assert image_call("preview", dict(area, maxEdge=str(max(first["width"], first["height"]) + 1)), 0)["token"] == first["token"]
        query = dict(area, token=first["token"], waitMs="90", intervalMs="15")
        same = rpc("tools/call", dict(name="zenny_changes", arguments=query))["result"]
        assert len(same["content"]) == 1 and not same["isError"]
        stable = json.loads(same["content"][0]["text"])
        assert stable["status"] == "UNCHANGED" and stable["token"] == first["token"]
        client.stdin.close()
        assert client.wait(timeout=10) == 0
        connect()
        assert tool("changes", query)["status"] == "UNCHANGED"
        from threading import Timer
        def change():
            visual.stdin.write(b"17\n")
            visual.stdin.flush()
        timer = Timer(.15, change)
        timer.start()
        query["waitMs"] = "3000"
        changed = image_call("changes", query, 17)
        timer.join()
        assert changed["token"] != first["token"]
        assert int(visual.stdout.readline()) == 17
        print("visual samples, elapsedMs", changed["samples"], changed["elapsedMs"])
        visual.stdin.close()
        assert visual.wait(timeout=10) == 0
        assert tool("frame", area, True)["status"] == "TARGET_MISMATCH"
        client.stdin.close()
        assert client.wait(timeout=10) == 0
        print("PASS stdio, no notification effects, reconnect, copy, checkbox, stale and lost target")


if __name__ == "__main__":
    main()
