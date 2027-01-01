"""Opt-in Windows single-tool client handoff on generated data only.

Codex uses its local app-server without a model. --claude adds a signed-in
Claude Code turn with only the bound task tool. No permanent registration.
Use --nonce with a fresh public fixture ID to compare bytes on a second host.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import uuid

from codex_report_test import client, isolated_home, require, sha


def plan_args(source, dest, pin):
    plan = dest.with_suffix(".json")
    plan.write_bytes(json.dumps(dict(operation="copy", source=str(source),
                                     target=str(dest), sha256=pin)).encode())
    return ["mcp-task", str(plan), sha(plan)]


def codex(exe, args, root, dest, pin):
    cmd = shutil.which("codex.cmd") or shutil.which("codex.exe")
    require(cmd, "Codex required")
    config = {"mcp_servers": {"zenny": {"command": str(exe), "args": args}}}
    with subprocess.Popen([cmd, "app-server", "--stdio"], cwd=root,
                          env=dict(os.environ, CODEX_HOME=str(root)),
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as proc:
        try:
            rpc = client(proc)
            rpc(1, "initialize", clientInfo=dict(name="zenny_task", version="1"),
                capabilities=dict(experimentalApi=True))
            rpc(None, "initialized")
            tid = rpc(2, "thread/start", cwd=str(root), ephemeral=True, config=config)["thread"]["id"]
            server, = rpc(3, "mcpServerStatus/list", serverName="zenny", threadId=tid,
                          detail="toolsAndAuthOnly")["data"]
            require(server["name"] == "zenny" and list(server["tools"]) == ["zenny_run_task"],
                    "Expected one bound tool")
            require(not dest.exists(), "Discovery created output")
            for idx, expected in [(4, "VERIFIED"), (5, "RECONCILE")]:
                reply = rpc(idx, "mcpServer/tool/call", server="zenny", tool="zenny_run_task",
                            arguments={}, threadId=tid)
                require(bool(reply.get("isError")) == (idx == 5) and
                        json.loads(reply["content"][0]["text"])["status"] == expected, "Bad reply")
                require(sha(dest) == pin, "Copy mismatch")
                if idx == 4:
                    stamp = dest.stat().st_mtime_ns
                else:
                    require(dest.stat().st_mtime_ns == stamp, "Replay changed file")
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise
    require(proc.returncode == 0, "Codex did not exit cleanly")


def claude(exe, args, root):
    cmd = shutil.which("claude.exe")
    require(cmd, "Claude Code required")
    tool = "mcp__zenny__zenny_run_task"
    config = root / "server.json"
    config.write_text(json.dumps({"mcpServers": {"zenny": {"command": str(exe), "args": args}}}),
                      encoding="utf-8")
    prompt = (f"Run {tool} exactly once with no arguments. "
              "It copies synthetic fixture data in a temporary directory. Report just its status.")
    result = subprocess.run([cmd, "-p", prompt, "--strict-mcp-config", "--mcp-config", str(config),
                             "--tools", "", "--allowedTools", tool, "--no-session-persistence",
                             "--no-chrome", "--setting-sources", "", "--output-format", "stream-json",
                             "--verbose"], stdin=subprocess.DEVNULL, capture_output=True,
                            env=dict(os.environ, ENABLE_TOOL_SEARCH="false"), cwd=root, timeout=120)
    events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith(b"{")]
    blocks = [b for row in events if row.get("type") in ("assistant", "user")
              for b in row["message"]["content"] if isinstance(b, dict)]
    calls = [b for b in blocks if b["type"] == "tool_use"]
    if result.returncode or len(calls) != 1:
        # Summarize locally without echoing config, paths, session IDs or model text.
        init = next((e for e in events if e.get("subtype") == "init"), {})
        reason = (result.stderr.decode(errors="replace") + str(events[-1].get("result", "") if events else "")).lower()
        print(dict(exit=result.returncode, events=len(events), calls=len(calls),
                   toolListed=tool in init.get("tools", []),
                   server=[s.get("status") for s in init.get("mcp_servers", []) if s["name"] == "zenny"],
                   hints=[x for x in ("login", "limit", "auth", "unknown option", "permission",
                                     "not available", "invalid", "error", "credit", "timeout",
                                     "session", "request", "missing", "configuration") if x in reason]))
        if "limit" in reason and not calls:
            raise RuntimeError("Claude reported a limit before invoking the tool")
    require(len(calls) == 1 and calls[0]["name"] == tool and not calls[0]["input"],
            "Expected one bound Claude call")
    replies = [b for b in blocks if b["type"] == "tool_result" and b["tool_use_id"] == calls[0]["id"]]
    require(result.returncode == 0 and len(replies) == 1 and not replies[0].get("is_error")
            and "VERIFIED" in str(replies[0]["content"]), "Claude call not verified")


def run(args):
    exe = args.exe.resolve(strict=True)
    require(sha(exe) == args.pin.lower(), "Unrecognized executable")
    require(re.fullmatch("[0-9a-f]{32}", args.nonce), "Expected a synthetic 32-hex fixture ID")
    body = ("Zenny | POCO | Bàn giao | " + args.nonce).encode()
    with isolated_home() as home:
        folder = Path(home).resolve()
        source, first, second = [folder / (s + ".txt") for s in ("input", "first", "second")]
        source.write_bytes(body)
        pin = sha(source)
        codex(exe, plan_args(source, first, pin), folder, first, pin)
        print("PASS Codex bound copy, readback and duplicate refusal", flush=True)
        last = first
        if args.claude:
            require(sha(exe) == args.pin.lower() and sha(first) == pin, "Changed inputs")
            with isolated_home() as fresh:
                claude(exe, plan_args(first, second, pin), Path(fresh).resolve())
            last = second
        actual = last.read_bytes()
        require(body == actual == source.read_bytes() == first.read_bytes()
                and sha(exe) == args.pin.lower(), "Handoff mismatch")
        print(json.dumps(dict(status="VERIFIED", claude=args.claude, sha256=pin,
                              fixture=base64.b64encode(actual).decode())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("pin")
    parser.add_argument("--nonce", default=uuid.uuid4().hex)
    parser.add_argument("--claude", action="store_true")
    run(parser.parse_args())
