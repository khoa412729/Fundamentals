"""Opt-in Windows check of one scoped dry Art job per client.

Use a reviewed installed EXE with its independent pin and the bristle study.
Codex uses an ephemeral app-server thread without model calls. --claude adds
one signed-in Claude Code turn. Keep Art jobs and scope claims for inspection.
No persistent client configuration. Never print prompts, responses or IDs.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import zlib

from codex_report_test import client, isolated_home, require, sha


TOOL = "zenny_art_run"
# Pin the fixture after checkout line-ending normalization, and raw unfiltered
# RGB scanlines including filter bytes. The compressed PNG can vary with zlib.
STUDY = "4172e1d5a6a252fd6dfcc4217322517052a6056209b5a6b1dd1890da39f281f8"
PIXELS = "43407b57fc9322216bbd5a849cf4ecc308f194c75a4abc72bbb973853dc2a5e4"


def check_pixels(path):
    data = path.read_bytes()
    require(data.startswith(b"\x89PNG\r\n\x1a\n"), "PNG signature")
    # The embedded dry simulator emits IHDR, one IDAT, then IEND.
    index = 8
    for name in (b"IHDR", b"IDAT", b"IEND"):
        size, kind = struct.unpack_from(">I4s", data, index)
        block = data[index+8:index+8+size]
        crc, = struct.unpack_from(">I", data, index+8+size)
        require(name == kind and zlib.crc32(kind+block) == crc, "PNG chunk")
        if name == b"IHDR":
            require(struct.unpack(">IIBBBBB", block) == (480, 300, 8, 2, 0, 0, 0), "PNG geometry")
        if name == b"IDAT":
            raw = zlib.decompress(block)
            require(hashlib.sha256(raw).hexdigest() == PIXELS, "Dry simulator pixel mismatch")
        index += 12+size
    require(index == len(data), "Extra PNG data")


def codex(server, root, folder):
    cmd = shutil.which("codex.cmd") or shutil.which("codex.exe")
    require(cmd, "Codex unavailable")
    with subprocess.Popen([cmd, "app-server", "--stdio"], cwd=root,
                          env=dict(os.environ, CODEX_HOME=str(root)), stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        try:
            rpc = client(proc)
            rpc(1, "initialize", clientInfo=dict(name="zenny_scoped", version="1"),
                capabilities=dict(experimentalApi=True))
            rpc(None, "initialized")
            tid = rpc(2, "thread/start", cwd=str(root), ephemeral=True,
                      config={"mcp_servers": {"zenny": server}})["thread"]["id"]
            item, = rpc(3, "mcpServerStatus/list", serverName="zenny", threadId=tid,
                        detail="toolsAndAuthOnly")["data"]
            require(item["name"] == "zenny" and list(item["tools"]) == [TOOL], "Wrong scope")
            require(not (folder / "claimed").exists(), "Discovery started a job")
            for index in (4, 5):
                reply = rpc(index, "mcpServer/tool/call", server="zenny", tool=TOOL, arguments={}, threadId=tid)
                row = json.loads(reply["content"][0]["text"])
                image = folder / "final.png"
                if index == 4:
                    require(not reply.get("isError") and row["status"] == "EXPORTED", "Export failed")
                    receipt = row
                    evidence = (sha(image), image.stat().st_mtime_ns)
                else:
                    require(reply.get("isError") and row["status"] == "RECONCILE", "Replay not refused")
                    require(evidence == (sha(image), image.stat().st_mtime_ns), "Repeated write")
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise
    require(proc.returncode == 0, "Codex process failed")
    return receipt


def token_counts(result):
    # The final usage is cumulative. Never add overlapping assistant events.
    usage = result.get("usage") or {}
    fields = {"input_tokens": "inputTokens", "output_tokens": "outputTokens",
              "cache_creation_input_tokens": "cacheCreationInputTokens",
              "cache_read_input_tokens": "cacheReadInputTokens"}
    numbers = {k: usage[k] for k in fields if type(usage.get(k)) is int}
    models = list((result.get("modelUsage") or {}).values())
    for key, name in fields.items():
        if key not in numbers and models and all(type(m.get(name)) is int for m in models):
            numbers[key] = sum(m[name] for m in models)
    return numbers


def claude_reply(events, metrics):
    final = next((e for e in reversed(events) if e.get("type") == "result"), {})
    metrics["tokens"] = token_counts(final)
    blocks = [b for e in events if e.get("type") in ("assistant", "user")
              for b in e.get("message", {}).get("content", []) if isinstance(b, dict)]
    calls = [b for b in blocks if b.get("type") == "tool_use"]
    metrics["calls"] = len(calls)
    require(len(calls) == 1 and calls[0]["name"] == "mcp__zenny__" + TOOL and calls[0]["input"] == {},
            "Wrong call")
    reply, = [b for b in blocks if b.get("type") == "tool_result" and b["tool_use_id"] == calls[0]["id"]]
    require(final and not final.get("is_error") and not reply.get("is_error"), "Turn failed")
    content = reply["content"]
    if isinstance(content, list):
        content, = [b["text"] for b in content if b.get("type") == "text"]
    return json.loads(content)


def claude(server, root, metrics):
    cmd = shutil.which("claude.exe")
    require(cmd, "Claude unavailable")
    config = root / "server.json"
    config.write_text(json.dumps({"mcpServers": {"zenny": server}}), encoding="utf-8")
    tool = "mcp__zenny__" + TOOL
    prompt = ("Call " + tool + " exactly once with no arguments. It runs one pre-approved synthetic "
              "dry brush test in a new local job, without GUI input. Report only its status.")
    proc = subprocess.run([cmd, "-p", prompt, "--strict-mcp-config", "--mcp-config", str(config),
                           "--tools", "", "--allowedTools", tool, "--no-session-persistence",
                           "--no-chrome", "--setting-sources", "", "--output-format", "stream-json",
                           "--verbose"], stdin=subprocess.DEVNULL, capture_output=True,
                          env=dict(os.environ, ENABLE_TOOL_SEARCH="false"), cwd=root, timeout=150)
    events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith(b"{")]
    row = claude_reply(events, metrics)
    require(proc.returncode == 0, "Claude process failed")
    return row


def check(args, use_claude, metrics):
    exe = args.exe.resolve(strict=True)
    pin = args.pin.lower()
    study = Path(__file__).resolve().with_name("studies") / "bristle.json"
    require(hashlib.sha256(study.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == STUDY, "Unknown study")
    study_pin = sha(study)

    def art(*fields):
        require(sha(exe) == pin, "Unexpected EXE")
        p = subprocess.run([exe, "art", *fields], capture_output=True, timeout=30)
        require(p.returncode == 0, "Art CLI failure")
        return json.loads(p.stdout)

    metrics["phase"] = "plan"
    require(art("doctor")["PHYSICAL_PAINT"] == "PIN_MATCH", "Missing bound interpreter")
    job = art("plan", study, study_pin)["job"]
    require(re.fullmatch("[0-9a-f]{32}", job), "Bad job")
    base = Path(os.environ["LOCALAPPDATA"]) / "ZennyHarnessArt"
    folder = base / job
    intent = folder / "intent.json"
    intent_pin = sha(intent)
    require(sha(folder / "plan.json") == study_pin and art("status", job)["status"] == "PLANNED", "Bad plan")
    # Claims must outlive a disconnected client and its disposable configuration.
    binding = base / (job + ".scope.json")
    with binding.open("xb") as f:
        f.write(json.dumps(["art", "run", job, intent_pin]).encode())
    digest = sha(binding)
    server = dict(command=str(exe), args=["mcp-scoped", str(binding), digest])
    metrics["phase"] = "client"
    with isolated_home() as home:
        root = Path(home).resolve()
        require(sha(exe) == pin, "Changed EXE")
        reply = claude(server, root, metrics) if use_claude else codex(server, root, folder)
    metrics["phase"] = "readback"
    verified = art("export", job)
    done = json.loads((folder / "done.json").read_bytes())
    png = folder / "final.png"
    for row in (reply, done, verified):
        require(row["status"] == "EXPORTED" and row["job"] == job and row["png"] == sha(png) and
                row["strokes"] == 202 and row["total"] == 202, "Mismatch")
    require(verified["backend"] == "PHYSICAL_PAINT" and verified["plan"] == study_pin and
            verified["journal"] == sha(folder / "journal.jsonl") and sha(intent) == intent_pin and
            sha(binding) == digest and sha(exe) == pin, "Changed evidence")
    check_pixels(png)
    metrics.update(status="VERIFIED", strokes=202, pixels=480*300)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("pin")
    parser.add_argument("--claude", action="store_true")
    args = parser.parse_args()
    for use_claude in ([False, True] if args.claude else [False]):
        metrics = dict(client="claude" if use_claude else "codex-app-server", status="UNVERIFIED", phase="inputs")
        try:
            check(args, use_claude, metrics)
        except Exception as exc:
            # No raw exception, client output, identifier, path, prompt or account.
            metrics["error"] = type(exc).__name__
            print(json.dumps(metrics), flush=True)
            return 1
        print(json.dumps(metrics), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
