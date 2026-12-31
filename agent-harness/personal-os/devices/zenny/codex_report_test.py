"""Opt-in Windows check of a trusted existing Office bundle via Codex CLI.

Use an independently pinned EXE and source. No model turn, persistent
registration, report generation or retry. Requires app-server tool calls.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import tempfile
import threading
import time


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def isolated_home():
    home = tempfile.mkdtemp(prefix="ZennyClient-")
    try:
        yield home
    finally:
        # A child can briefly retain a Windows working directory after
        # app-server exits. Only retry sharing violations in our own temp.
        deadline = time.monotonic() + 10
        while True:
            try:
                shutil.rmtree(home)
                break
            except OSError as exc:
                if getattr(exc, "winerror", None) != 32 or time.monotonic() >= deadline:
                    raise
                time.sleep(.1)


def client(process):
    inbox = queue.Queue()

    def read():
        try:
            for line in process.stdout:
                inbox.put(json.loads(line))
        finally:
            inbox.put(None)

    threading.Thread(target=read, daemon=True).start()

    def request(idx, method, **params):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if idx:
            msg["id"] = idx
        process.stdin.write((json.dumps(msg) + "\n").encode())
        process.stdin.flush()
        if not idx:
            return
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            reply = inbox.get(timeout=max(.01, deadline - time.monotonic()))
            require(isinstance(reply, dict), "Client closed")
            if "method" in reply:
                require("id" not in reply, "Unexpected client request")
                continue
            require(reply.get("id") == idx and "result" in reply, method + " failed")
            return reply["result"]
        raise TimeoutError(method)

    return request


def inspect(rpc, home, exe, fields):
    rpc(1, "initialize", clientInfo=dict(name="zenny_report", version="1"),
        capabilities=dict(experimentalApi=True))
    rpc(None, "initialized")
    config = {"mcp_servers": {"zenny": {"command": str(exe), "args": ["mcp"]}}}
    tid = rpc(2, "thread/start", cwd=home, ephemeral=True, config=config)["thread"]["id"]
    servers = rpc(3, "mcpServerStatus/list", serverName="zenny", threadId=tid,
                  detail="toolsAndAuthOnly")["data"]
    require(len(servers) == 1 and servers[0]["name"] == "zenny", "Ambiguous server")
    tools = servers[0]["tools"]
    require({"zenny_status", "zenny_inspect_bundle"} <= set(tools), "Missing tools")

    def tool(idx, name, args):
        result = rpc(idx, "mcpServer/tool/call", server="zenny", tool=name,
                     arguments=args, threadId=tid)
        require(not result.get("isError"), "Tool failed")
        return json.loads(result["content"][0]["text"])

    status = tool(4, "zenny_status", {})
    report = tool(5, "zenny_inspect_bundle", fields)
    require(report["status"] == "VERIFIED" and
            all(report[key] == "MATCH" for key in ("html", "pdf", "docx", "xlsx")),
            "Incomplete report")
    return dict(version=status["version"], tools=len(tools), status="VERIFIED")


def run(args):
    exe = args.exe.resolve(strict=True)
    src = args.source.resolve(strict=True)
    root = args.directory.resolve(strict=True)
    require(sha(exe) == args.exe_pin and sha(src) == args.source_pin, "Pin mismatch")
    cmd = shutil.which("codex.cmd") or shutil.which("codex.exe")
    require(cmd is not None, "Codex CLI required")
    fields = dict(source=str(src), directory=str(root), sha256=args.source_pin, format="office")
    with isolated_home() as home:
        with subprocess.Popen([cmd, "app-server", "--stdio"], cwd=home,
                              env=dict(os.environ, CODEX_HOME=home),
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as process:
            try:
                result = inspect(client(process), home, exe, fields)
            finally:
                process.stdin.close()
                try:
                    code = process.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    process.kill()
                    raise
                require(code == 0, "Client exit")
    require(sha(exe) == args.exe_pin and sha(src) == args.source_pin, "Changed inputs")
    for ext in ("pdf", "docx", "xlsx"):
        file = root / ("report." + ext)
        require(sha(file) == (root / (file.name + ".sha256")).read_text(), "Digest mismatch")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("exe_pin")
    parser.add_argument("source", type=Path)
    parser.add_argument("source_pin")
    parser.add_argument("directory", type=Path)
    print(json.dumps(run(parser.parse_args())))
