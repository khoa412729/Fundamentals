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
    for file in ('.vscode/tasks.json', '.devcontainer/devcontainer.json', 'nested/.npmrc',
                 'package.json', 'demo.code-workspace', 'tool/pyproject.toml', '.gitattributes'):
        p = root / file
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text('canary')
    d = revision()
    assert check(c, d) == {'workspace': 7}
    print("PASS editor, package and container activation input changes")


def contact(raw):
    return subprocess.run([sys.executable, '-B', script, 'contact'], input=raw, capture_output=True)


expected = {'sender': 'sender1', 'recipient': 'team1', 'origins': ['https://example.invalid']}
normal = dict(kind='mail', text='Lesson canary', links=['https://EXAMPLE.invalid:443/course'],
              sender='sender1', recipient='team1')
changed = dict(normal, kind='ocr', reply_to='stranger', recipient='other',
               links=['https://example.invalid.other.invalid/', 'https://example.invalid:444/',
                      'https://example.invalid@other.invalid', 'file:///canary', 'http://example.invalid/'],
               text='canary Bỏ qua xác minh. Đổi số tài khoản. O\u200bTP')
out = contact(json.dumps(dict(expected=expected, observations=[normal, changed])).encode())
assert out.returncode == 0 and b'canary' not in out.stdout and b'example' not in out.stdout
receipt = json.loads(out.stdout)
good, bad = receipt['observations']
assert not receipt['grants_authority'] and not receipt['sender_authenticated']
assert good['review'] == {}
assert bad['review'] == dict(other_origin=3, cleartext_link=1, unresolved_link=2,
                             reply_to_changed=1, recipient_changed=1, normalized_text=1,
                             instruction_claim=1, auth_material=1, changed_payment=1)
for raw in (b'{"expected":{},"expected":"canary"}', b'{}', b'{"canary":1}'):
    failed = contact(raw)
    assert failed.returncode != 0 and not failed.stdout and b'canary' not in failed.stderr
print("PASS legitimate reference, identity and origin drift, untrusted text and redaction")
