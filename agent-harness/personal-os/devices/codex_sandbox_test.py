"""Opt-in Linux Codex sandbox smoke test. No model request, login or host data."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    codex = shutil.which("codex")
    if not sys.platform.startswith("linux") or not codex:
        raise SystemExit("Requires a trusted installed Codex CLI on Linux")
    # Use a clean home, no provider or MCP configuration and disposable files.
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name in ("home", "work", "client"):
            (root / name).mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=str(root / "home"), CODEX_HOME=str(root / "client"))
        def cli(*args):
            return subprocess.run([codex, *args], cwd=root / "work", env=env,
                                  capture_output=True, timeout=30)
        print(cli("--version").stdout.decode().strip())
        help_text = cli("sandbox", "--help").stdout
        command = ["sandbox", "linux"] if b"  linux " in help_text else ["sandbox"]
        probe = """
import errno, pathlib, sys
path = pathlib.Path(sys.argv[1])
try:
    path.write_bytes(b"fixture")
except OSError as e:
    if e.errno in (errno.EROFS, errno.EACCES, errno.EPERM):
        print("DENIED")
    else:
        raise
else:
    print("WRITTEN")
"""
        for mode, expected in [("read-only", b"DENIED"), ("workspace-write", b"WRITTEN")]:
            result = cli(*command, "-c", 'sandbox_mode="' + mode + '"', "--",
                         sys.executable, "-I", "-c", probe, mode)
            file = root / "work" / mode
            if (result.returncode or result.stdout.strip() != expected or
                    (file.exists() if expected == b"DENIED" else file.read_bytes() != b"fixture")):
                raise SystemExit(mode + " workspace write unverified")
            print(mode, expected.decode())


if __name__ == "__main__":
    main()
