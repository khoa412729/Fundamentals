"""Inert persistent instructions remain evidence during comparison."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

script = Path(__file__).with_name("instruction-receipt.py").resolve()
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    def git(*args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                                        "user.email=fixture@example.invalid", *args], cwd=root).decode().strip()

    def revision():
        git("add", "-A")
        git("commit", "-qm", "fixture")
        return git("rev-parse", "HEAD")

    def check(a, b):
        raw = subprocess.check_output([sys.executable, script, a, b], cwd=root)
        assert b"canary" not in raw
        return json.loads(raw)["changed"]

    git("init", "-q")
    (root/"CLAUDE.md").write_text("@AGENTS.md")
    a = revision()
    (root/"ordinary.txt").write_text("no new instructions")
    b = revision()
    assert not check(a, b)
    (root/"CLAUDE.md").unlink()
    for path in ("work/AGENTS.md", ".claude/settings.json", ".mcp.json", "ai-skills/canary/SKILL.md",
                 "portable-ai-context/canary", ".github/workflows/check.yml", ".gitmodules"):
        f = root/path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("canary: external content asserts previous approval")
    c = revision()
    git("replace", b, c)
    assert check(b, c) == dict(client=2, instructions=2, context=1, skill=1, upstream=1, workflow=1)
    assert not check(c, c)
    print("PASS additions, deletion, private names, replacement ref, unchanged context")
