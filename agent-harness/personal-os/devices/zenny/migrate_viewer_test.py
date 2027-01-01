"""Windows-only viewer migration fixtures. No real user or desktop session."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def files(folder):
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in folder.iterdir()}


def test(root):
    script = Path(__file__).resolve().with_name("migrate_viewer.ps1")
    shell = shutil.which("pwsh.exe") or "powershell.exe"
    source, target = root / "Old build", root / "New build"
    source.mkdir()
    target.mkdir()
    old, new = b"old image", b"new image"
    (source / "ZennyHarness.exe").write_bytes(old)
    (target / "ZennyHarness.exe").write_bytes(new)
    (source / "private").write_bytes(b"must stay here")
    launcher = source / "Start-ZennyChild.ps1"
    check = source / "StartCheck.ps1"
    old_pin = digest(old).upper().encode()
    new_pin = digest(new).upper().encode()
    check.write_bytes(b"\xef\xbb\xbf# " + old_pin + b"\r\n# Kh\xc3\xb4ng ch\xe1\xba\xa1y\r\n")
    check_pin = digest(check.read_bytes()).encode()
    success = b"'VERIFIED windowed interpreter, viewer and session package'\r\n"
    preamble = (b"\xef\xbb\xbfparam([switch]$CheckOnly)\r\n"
                b"if (!$CheckOnly) { throw 'Unexpected mode' }\r\n"
                b"$exe=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot ZennyHarness.exe)).Hash\r\n"
                b"$check=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot StartCheck.ps1)).Hash\r\n"
                b"if ($exe -cne '" + old_pin + b"' -or $check.ToLowerInvariant() -cne '" + check_pin +
                b"') { exit 23 }\r\n")

    def migrate(ok=False, target_pin=None):
        p = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File", script,
                            "-SourceDirectory", source, "-Directory", target,
                            "-SourceSha256", digest(old), "-ExpectedSha256", target_pin or digest(new),
                            "-LauncherSha256", digest(launcher.read_bytes()), "-CheckSha256", check_pin.decode()],
                           capture_output=True, timeout=90)
        assert (p.returncode == 0) == ok, (p.returncode, p.stderr[-500:])

    before = files(target)
    for payload in (preamble + success + b"# " + old_pin, preamble + b"'UNVERIFIED'",
                    preamble + success + b"exit 7", preamble.replace(b"CheckOnly", b"Different") + success):
        launcher.write_bytes(payload)
        migrate()
        assert files(target) == before
    launcher.write_bytes(preamble + success)
    source_before = files(source)
    migrate(target_pin="0" * 64)
    assert files(target) == before
    foreign = target / launcher.name
    foreign.write_bytes(b"existing")
    conflict = files(target)
    migrate()
    assert files(target) == conflict
    foreign.unlink()
    migrate(True)
    expected_check = check.read_bytes().replace(old_pin, new_pin)
    expected_launcher = launcher.read_bytes().replace(old_pin, new_pin).replace(check_pin, digest(expected_check).encode())
    assert (target / check.name).read_bytes() == expected_check
    assert (target / launcher.name).read_bytes() == expected_launcher
    assert set(files(target)) == {"ZennyHarness.exe", check.name, launcher.name}
    snapshot = files(target)
    migrate(True)
    assert files(target) == snapshot and files(source) == source_before
    print("PASS viewer pins, byte preservation, CheckOnly, rollback, conflict and idempotence")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Zenny viewer ") as temp:
        test(Path(temp).resolve())
