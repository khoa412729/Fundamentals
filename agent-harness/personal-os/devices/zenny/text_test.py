"""Test a real Win32 EDIT under a nonactivating, offscreen native window."""
import base64
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import time
from contextlib import ExitStack


def host():
    u = c.WinDLL("user32", use_last_error=True)
    create = u.CreateWindowExW
    create.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, c.c_int, c.c_int,
                       c.c_int, c.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
    create.restype = w.HWND
    root = create(0x08000080, "STATIC", "", 0x90000000, -30000, -30000, 500, 300,
                  None, None, None, None)
    assert root
    handles = [create(0, "EDIT", "", 0x50000000 | style, 0, 40*i, 450, 35,
                      root, None, None, None)
               for i, style in enumerate((0x80, 0x800, 0x20, 0x04, 0x08000000))]
    assert all(handles)
    print(json.dumps([root] + handles), flush=True)
    msg = w.MSG()
    while u.GetMessageW(c.byref(msg), None, 0, 0) > 0:
        u.TranslateMessage(c.byref(msg))
        u.DispatchMessageW(c.byref(msg))


def encode(text):
    return base64.b64encode(text.encode()).decode() or "-"


def main():
    with ExitStack() as cleanup:
        def start(*args):
            p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            cleanup.callback(p.wait)
            cleanup.callback(p.kill)
            return p

        f = start(sys.executable, "-B", __file__, "--host")
        root, edit, locked, secret, multi, disabled = json.loads(f.stdout.readline())
        exe = Path(sys.argv[1]).resolve()

        def connect():
            return start(exe, "uia", str(root), str(f.pid))

        client = connect()

        def request(line, status):
            client.stdin.write((line + "\n").encode())
            client.stdin.flush()
            data = json.loads(client.stdout.readline())
            assert data["status"] == status, (status, data)
            assert set(data) == {"status", "attempted", "elapsedMs",
                                 "foregroundEndpointsEqual", "clipboardSequenceEqual"}
            assert data["attempted"] == (status == "VERIFIED")
            return data

        def native_value(hwnd):
            # Independent OS readback only on our own synthetic non-password controls.
            buf = c.create_unicode_buffer(8192)
            c.windll.user32.SendMessageW(w.HWND(hwnd), 0x000D, len(buf), buf)
            return buf.value

        request(f"matches {edit} -", "MATCH")
        request(f"text {locked} YQ== 100", "READ_ONLY")
        request(f"text {disabled} YQ== 100", "DISABLED")
        request(f"text {secret} YQ== 100", "PASSWORD_FIELD")
        request(f"matches {secret} -", "PASSWORD_FIELD")
        request(f"text {edit} /w== 100", "INVALID_REQUEST")
        request(f"text {edit} AA== 100", "INVALID_REQUEST")
        request(f"text {edit} YQ== 100 Yg==", "STALE")
        request(f"text 0 YQ== 100", "TARGET_MISMATCH")
        assert native_value(edit) == ""
        prior = "-"
        times = []
        focus = clip = 0
        for i in range(20):
            value = "Ti\u1ebfng Vi\u1ec7t \u0110\u1eb7ng Khoa \U0001f680 e\u0301  " + str(i)
            token = encode(value)
            t = time.perf_counter()
            result = request(f"text {edit} {token} 1000 {prior}", "VERIFIED")
            assert native_value(edit) == value
            times.append(round(1000*(time.perf_counter()-t), 2))
            focus += result["foregroundEndpointsEqual"]
            clip += result["clipboardSequenceEqual"]
            request(f"text {edit} {token} 1000", "ALREADY_MATCHES")
            request(f"matches {edit} {token}", "MATCH")
            request(f"matches {edit} {prior}", "DIFFERENT")
            prior = token
        print("verified=20 median_ms", median(times), "p95", sorted(times)[18],
              "foreground_equal", focus, "clipboard_equal", clip, flush=True)
        request(f"text {edit} YQ== 100 -", "STALE")
        assert native_value(edit) == value
        client.kill()
        client.wait()
        client = connect()
        request(f"text {edit} {prior} 1000", "ALREADY_MATCHES")
        request(f"text {edit} - 1000 {prior}", "VERIFIED")
        assert native_value(edit) == ""
        lines = "one\r\nhai \u0111\u00fang\r\n"
        request(f"text {multi} {encode(lines)} 1000 -", "VERIFIED")
        assert native_value(multi) == lines
        request(f"matches {multi} {encode(lines)} 1000", "MATCH")
        request(f"matches {multi} {encode(lines.rstrip())}", "DIFFERENT")
        long_text = ("\u0110\u1eb9p \U0001f680 " * 500) + "end"
        request(f"text {multi} {encode(long_text)} 1000", "VERIFIED")
        assert native_value(multi) == long_text
        client.stdin.close()
        assert client.wait(timeout=10) == 0
        print("PASS restart, clear, CRLF, privacy, stale state, exact Unicode")


if __name__ == "__main__":
    host() if sys.argv[1] == "--host" else main()
