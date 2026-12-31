"""Cross-check native list operations against the offscreen WinForms application."""
from contextlib import ExitStack
import json
import subprocess
import sys


def main():
    exe, fixture = sys.argv[1:]
    with ExitStack() as stack:
        def start(*args):
            p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            stack.callback(p.wait)
            stack.callback(p.kill)
            return p

        def request(p, command):
            p.stdin.write((command + "\n").encode())
            p.stdin.flush()
            return json.loads(p.stdout.readline())

        app = start(fixture, "list")
        root, box, multi = (str(int(app.stdout.readline())) for _ in range(3))
        client = start(exe, "uia", root, str(app.pid))
        wrong = start(exe, "uia", root, "0")
        assert request(wrong, "select " + box + " -1 1")["status"] == "TARGET_MISMATCH"
        assert request(client, "list " + multi)["status"] == "UNSUPPORTED"
        assert request(client, "list " + root)["status"] == "UNSUPPORTED"

        def check(command, status, attempted=False):
            result = request(client, command.replace("@", box))
            assert result["status"] == status and result["attempted"] == attempted, result
            if result.get("count") is not None:
                assert result["count"] == 200
                assert request(app, "inspect") == [result["selected"], result["top"]], result
            return result

        initial = check("list @", "OBSERVED")
        assert [initial["selected"], initial["top"]] == [-1, 0]
        check("select @ -1 200", "INVALID_REQUEST")
        check("scroll @ 0 -1", "INVALID_REQUEST")
        check("select @ 0 50", "STALE")
        request(app, "disable")
        check("select @ -1 50", "DISABLED")
        request(app, "enable")
        scroll = check("scroll @ 0 60", "VERIFIED", True)
        assert scroll["top"] == 60 and scroll["selected"] == -1
        check("scroll @ 0 70", "STALE")
        check("scroll @ 60 60", "ALREADY_MATCHES")
        selected = check("select @ -1 61", "VERIFIED", True)
        assert selected["selected"] == 61
        check("select @ 61 61", "ALREADY_MATCHES")
        check("select @ -1 0", "STALE")
        final = check("select @ 61 140", "VERIFIED", True)
        assert final["selected"] == 140
        print("list scroll", scroll, "select", final, flush=True)
        mcp = start(exe, "mcp")
        request(mcp, json.dumps(dict(jsonrpc="2.0", method="initialize", id=1,
            params=dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="list", version="1")))))
        mcp.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        fields = dict(root=root, pid=str(app.pid), hwnd=box)
        steps = [dict(name="zenny_list", arguments=fields),
                 dict(name="zenny_scroll", arguments=dict(fields, expected=str(final["top"]), desired="10")),
                 dict(name="zenny_select", arguments=dict(fields, expected="140", desired="11"))]
        reply = request(mcp, json.dumps(dict(jsonrpc="2.0", id=2, method="tools/call",
            params=dict(name="zenny_batch", arguments=dict(steps=steps)))))["result"]
        assert not reply["isError"], reply
        assert request(app, "inspect") == [11, 10]
        mcp.stdin.close()
        assert mcp.wait(timeout=10) == 0
        app.stdin.close()
        assert app.wait(timeout=10) == 0
        check("list @", "TARGET_MISMATCH")
        for p in (client, wrong):
            p.stdin.close()
            assert p.wait(timeout=10) == 0


if __name__ == "__main__":
    main()
