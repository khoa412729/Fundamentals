"""Compare activation inputs between independently selected Git commits, without checkout."""
from collections import Counter
import json
import re
import subprocess
import sys

PIN = re.compile(r"[0-9a-f]{40}")


def group(path, mode):
    parts = path.lower().split(b"/")
    if mode == b"160000" or parts[-1] == b".gitmodules":
        return "upstream"
    if parts[-1] in (b"agents.md", b"agents.override.md", b"claude.md", b"gemini.md"):
        return "instructions"
    if (parts[-1] in (b".mcp.json", b"mcp.json", b"plugin.json") or
            any(x in (b".claude", b".claude-plugin", b".codex", b".gemini", b".agents") for x in parts)):
        return "client"
    if parts[0] == b"ai-skills" or parts[-1] == b"skill.md":
        return "skill"
    if parts[0] == b"portable-ai-context":
        return "context"
    if path.startswith(b".github/workflows/"):
        return "workflow"
    return None


def manifest(commit):
    if not PIN.fullmatch(commit):
        raise ValueError("expected full GitHub commit")
    git = ["git", "--no-replace-objects"]
    if subprocess.check_output(git + ["cat-file", "-t", commit], stderr=subprocess.DEVNULL) != b"commit\n":
        raise ValueError("expected commit")
    tree = subprocess.check_output(git + ["ls-tree", "-rz", commit], stderr=subprocess.DEVNULL)
    result = {}
    for raw in tree.split(b"\0"):
        if not raw:
            continue
        info, path = raw.split(b"\t", 1)
        kind = group(path, info.split()[0])
        if kind:
            result[path] = kind, info
    return result


def compare(previous, candidate):
    old, new = manifest(previous), manifest(candidate)
    changed = Counter()
    for path in old.keys() | new.keys():
        if old.get(path) != new.get(path):
            for kind in {table[path][0] for table in (old, new) if path in table}:
                changed[kind] += 1
    return dict(base=previous, candidate=candidate, changed=changed,
                state="REVIEW_DELTA" if changed else "UNCHANGED")


if __name__ == "__main__":
    try:
        result = compare(*sys.argv[1:])
    except (TypeError, ValueError, OSError, subprocess.SubprocessError):
        sys.exit("Cannot verify both commits locally")
    print(json.dumps(result, sort_keys=True))
