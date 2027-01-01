"""Compare activation inputs between independently selected Git commits, without checkout."""
from collections import Counter
import hashlib
import json
import os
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
    # Review workspace activation surfaces as data, even on machines
    # where the corresponding IDE or package manager is not installed.
    if (b".devcontainer" in parts or b".vscode" in parts or
            parts[-1] in (b"devcontainer.json", b".envrc", b".gitattributes",
                          b".npmrc", b".yarnrc.yml", b"package.json", b"pyproject.toml",
                          b"setup.py", b"build.gradle", b"build.gradle.kts") or
            parts[-1].endswith(b".code-workspace")):
        return "workspace"
    if parts[0] == b"ai-skills" or parts[-1] == b"skill.md":
        return "skill"
    if parts[0] == b"portable-ai-context":
        return "context"
    if path.startswith(b".github/workflows/"):
        return "workflow"
    return None


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args],
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1"),
                                   stderr=subprocess.DEVNULL)


def blob(oid):
    body = git("cat-file", "blob", oid.decode())
    if hashlib.sha1(b"blob %d\0" % len(body) + body).hexdigest() != oid.decode():
        raise ValueError("Git object mismatch")
    return body


def snapshot(commit):
    if not PIN.fullmatch(commit):
        raise ValueError("expected full GitHub commit")
    if git("cat-file", "-t", commit) != b"commit\n":
        raise ValueError("expected commit")
    tree = git("ls-tree", "-rz", commit)
    result = {}
    for raw in tree.split(b"\0"):
        if not raw:
            continue
        info, path = raw.split(b"\t", 1)
        result[path] = info
    return result


def manifest(commit):
    result = {}
    for path, info in snapshot(commit).items():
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
        if sys.argv[1:] == ["contact"]:
            from contact_review import review
            result = review(sys.stdin.buffer.read())
        elif sys.argv[1:2] == ["inventory"]:
            from component_receipt import inventory
            result = inventory(snapshot, blob, sys.argv[2:])
        elif sys.argv[1:2] == ["isolate"]:
            from isolated_review import isolate
            result = isolate(snapshot, group, blob, sys.argv[2:])
        else:
            result = compare(*sys.argv[1:])
    except (TypeError, ValueError, OSError, KeyError, AttributeError, RecursionError, subprocess.SubprocessError):
        sys.exit("Unable to verify inputs or complete isolated operation")
    print(json.dumps(result, sort_keys=True))
    if result.get("exit", 0) or result.get("trace") == "CONFLICT":
        sys.exit(1)
