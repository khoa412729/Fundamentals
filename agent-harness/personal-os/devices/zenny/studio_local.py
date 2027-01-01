"""One-shot Zenny Art Studio client for the installed Desktop Commander Local.
No remote connection, new registration, server or automatic retry.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile


def checked(binding, name):
    path = Path(binding[name]["path"])
    if not path.is_absolute() or not path.is_file():
        raise ValueError("Missing local " + name)
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != binding[name]["sha256"]:
            raise ValueError("Reconcile changed local " + name)
    return path


class Commander:
    def __init__(self, process):
        self.process = process
        self.sequence = 0

    def send(self, method, params, notify=False):
        message = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            self.sequence += 1
            message["id"] = self.sequence
        self.process.stdin.write((json.dumps(message) + "\n").encode())
        self.process.stdin.flush()
        if notify:
            return
        for line in self.process.stdout:
            reply = json.loads(line)
            if "id" not in reply and "method" in reply:
                continue
            if reply.get("id") != self.sequence or "result" not in reply:
                raise RuntimeError("Unexpected local MCP response to " + method)
            return reply["result"]
        raise RuntimeError("Local MCP disconnected during " + method)

    def connect(self):
        result = self.send("initialize", dict(protocolVersion="2025-06-18",
                           capabilities={}, clientInfo=dict(name="zenny-studio", version="1.5.0")))
        self.send("notifications/initialized", {}, True)
        names = set()
        params = {}
        while True:
            page = self.send("tools/list", params)
            names.update(tool["name"] for tool in page["tools"])
            if not page.get("nextCursor"):
                break
            params = {"cursor": page["nextCursor"]}
        if not {"get_file_info", "start_process", "read_process_output"} <= names:
            raise RuntimeError("Local Commander tools unavailable")
        return dict(transport="stdio", server=result["serverInfo"], tools=len(names))

    def call(self, name, **args):
        reply = self.send("tools/call", dict(name=name, arguments=args))
        if reply.get("isError"):
            raise RuntimeError("Local Commander failed: " + name)
        return "\n".join(x["text"] for x in reply["content"] if x["type"] == "text")


def quote(path):
    # Only installation and temporary paths go into PowerShell. CLI data stays in JSON.
    value = str(path)
    if any(c in value for c in "\r\n\"‘’‚‛"):
        raise ValueError("Unsupported local path quoting")
    return "'" + value.replace("'", "''") + "'"


def art(dc, exe, pin, args):
    if not args or args[0].casefold() == "edit":
        raise ValueError("Use the interactive local desktop for art edit")
    with tempfile.TemporaryDirectory(prefix="zenny-studio-") as folder:
        request = Path(folder, "input.json")
        output = Path(folder, "result.json")
        request.write_text(json.dumps(args), encoding="ascii")
        command = (
            "$ErrorActionPreference='Stop';$z=" + quote(exe) + ";"
            "if((Get-FileHash -LiteralPath $z).Hash -ne '" + pin + "'){throw 'Changed Harness'};"
            "$items=@(Get-Content -Raw -LiteralPath " + quote(request) + "|ConvertFrom-Json);"
            "& $z art @items | Out-File -Encoding utf8 -LiteralPath " + quote(output) + ";"
            "Write-Output ('ZennyExit='+$LASTEXITCODE)"
        )
        result = dc.call("start_process", command=command, shell="powershell.exe", timeout_ms=3000)
        pid = re.search(r"PID\s+(\d+)", result)
        while not (done := re.search(r"ZennyExit=(-?\d+)", result)):
            if not pid or re.search(
                    r"finished execution|Process completed|not found|exit code|no active session|invalid pid", result, re.I):
                raise RuntimeError("Unconfirmed local operation. Check job or process before retry: " +
                                   (pid[1] if pid else "no PID"))
            result = dc.call("read_process_output", pid=int(pid[1]), timeout_ms=3000)
        if done[1] != "0":
            raise RuntimeError("Harness exit " + done[1] + ". Check job before retry.")
        return json.loads(output.read_text(encoding="utf-8-sig"))


def workflow(run, args):
    if args[:1] != ["render"]:
        return run(args)
    planned = run(["study", *args[1:]])
    job = planned.get("job", "")
    if planned.get("status") != "PLANNED" or not re.fullmatch("[0-9a-f]{32}", job):
        raise ValueError("Check study result before running")
    print(json.dumps(dict(job=job, intentSha256=planned["intentSha256"])), file=sys.stderr, flush=True)
    completed = run(["run", job])
    if completed.get("status") != "EXPORTED" or completed.get("job") != job:
        raise RuntimeError("Check art status " + job)
    exported = run(["export", job])
    if exported.get("job") != job or exported.get("status") != "EXPORTED":
        raise RuntimeError("Check export " + job)
    return exported


def main(args):
    profile = Path(os.environ["LOCALAPPDATA"], "ZennyHarnessArt", "studio-local.json")
    binding = json.loads(profile.read_text(encoding="utf-8-sig"))
    if socket.gethostname().casefold() != binding["host"].casefold():
        raise ValueError("Wrong device")
    node, entry, exe = (checked(binding, key) for key in ("node", "entry", "exe"))
    with subprocess.Popen([node, entry], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          cwd=entry.parent) as proc:
        try:
            dc = Commander(proc)
            info = dc.connect()
            metadata = dc.call("get_file_info", path=str(exe))
            if not re.search(r"size:\s*\d", metadata, re.I):
                raise RuntimeError("Local Commander could not inspect Harness")
            print(json.dumps(info), file=sys.stderr, flush=True)
            result = workflow(lambda parts: art(dc, exe, binding["exe"]["sha256"], parts), args)
            print(json.dumps(result), flush=True)
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.terminate()


if __name__ == "__main__":
    main(sys.argv[1:])
