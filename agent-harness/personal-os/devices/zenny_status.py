"""Compact read-only evidence for the existing Windows agent. No input or restart."""
import argparse
import json
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import time


def probe(agent, *args):
    try:
        result = subprocess.run([sys.executable, str(agent), *args],
                                capture_output=True, check=True)
        data = json.loads(result.stdout)
        return data if isinstance(data, dict) else {}
    except (OSError, subprocess.CalledProcessError, ValueError):
        return {}


def summary(parent, child):
    # A successful status command can describe a stopped or stale worker.
    state = child.get("state")
    state = state if isinstance(state, dict) else {}
    health = state.get("health")
    health = health if isinstance(health, dict) else {}
    verified = child.get("status") == "VERIFIED"
    live = state.get("live")
    mode = health.get("state")
    worker = "UNVERIFIED"
    if verified and live is False:
        worker = "OFFLINE"
    elif verified and live is True and mode == "READY":
        worker = "LIVE_READY_REPORTED"
    elif verified and live is True:
        worker = "LIVE_HEALTH_UNCONFIRMED"
    pins = parent.get("verified_pins")
    return dict(parent_verified=parent.get("status") == "VERIFIED",
                pins=pins if type(pins) is int else None,
                child_query_verified=verified, worker=worker,
                stopped_reported=verified and mode == "STOPPED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", type=Path, help="deployed Zenny agent.py")
    args = parser.parse_args()
    start = time.monotonic()
    result = summary(probe(args.agent, "status"), probe(args.agent, "child", "status"))
    # Static layout hints only. Do not import or launch the backend.
    sandbox = args.agent.resolve().parent.parent.parent / "Sandbox"
    legacy = sandbox / "zalo-cloud-v11"
    result["v28_layout"] = {
        "runtime_file": (sandbox / "zenny-universal-runtime-candidate-v28" / "runtime.py").is_file(),
        "desktop_probe_file": (legacy / "probe_desktop_lifecycle_v14.py").is_file(),
        "continuity_file": (legacy / "zalo_worker_continuity_v14.py").is_file(),
        "win32_modules_found": all(importlib.util.find_spec(name) is not None
                                   for name in ("win32process", "win32event", "win32con")),
    }
    result["commands_found"] = [name for name in
                                ("git", "gh", "node", "python", "powershell", "pwsh",
                                 "dotnet", "codex", "claude", "cmake", "adb")
                                if shutil.which(name)]
    result["elapsed_ms"] = round(1000 * (time.monotonic() - start))
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
