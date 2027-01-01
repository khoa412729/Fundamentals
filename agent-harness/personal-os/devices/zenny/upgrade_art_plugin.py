"""Replace a known 1.2.0 Zenny Art pair, or restore it from a private backup."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent
PARTS = {"art_plan.py": "art_plan.py", "__init__.py": "art_krita.py"}
# Git blobs at 417f441, with LF line endings. Preserve the actual Windows bytes.
PRIOR = {
    "art_plan.py": "b8e210f25a49f17708a95b1438e2e1fe1adab9a789e5c5d642ac6a3c440d7939",
    "__init__.py": "c9b793f05aee690b65599266ac6e29122d6aed8c3e8b351210208778044a30c9",
}


def read_pair(directory):
    if directory.resolve() != directory.absolute():
        raise ValueError("Resolve any plugin or backup directory redirects first")
    pair = {}
    for name in PARTS:
        path = directory / name
        if path.resolve() != path.absolute():
            raise ValueError("Unexpected redirected plugin file")
        pair[name] = path.read_bytes()
    return pair


def verified_prior(pair):
    for name, expected in PRIOR.items():
        if hashlib.sha256(pair[name].replace(b"\r\n", b"\n")).hexdigest() != expected:
            raise ValueError("Unrecognized prior " + name + ". Preserve this installation.")


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(data)
            f.close()
            os.replace(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()


def update(directory, backup, rollback=False):
    current = read_pair(directory)
    release = {name: (SOURCE / source).read_bytes() for name, source in PARTS.items()}
    if rollback:
        prior = read_pair(backup)
        verified_prior(prior)
        # An interruption may have left one file on the prior revision.
        if any(current[name] not in (release[name], prior[name]) for name in PARTS):
            raise ValueError("Unknown plugin change. Preserve both copies.")
        target = prior
    else:
        if current == release:
            return "Already current"
        verified_prior(current)
        backup.mkdir()
        for name, data in current.items():
            with (backup / name).open("xb") as stream:
                stream.write(data)
        if current != read_pair(backup):
            raise ValueError("Backup failed verification")
        target = release
    replaced = []
    try:
        for name in PARTS:
            if current[name] != target[name]:
                if read_pair(directory)[name] != current[name]:
                    raise ValueError("Plugin changed during update")
                replace(directory / name, target[name])
                replaced.append(name)
        if read_pair(directory) != target:
            raise ValueError("Plugin readback failed")
    except Exception:
        for name in reversed(replaced):
            if read_pair(directory)[name] == target[name]:
                replace(directory / name, current[name])
        raise
    return "Prior pair restored" if rollback else "Plugin pair updated"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["upgrade", "rollback"])
    parser.add_argument("backup", type=Path, help="private directory, fresh on upgrade")
    args = parser.parse_args()
    profile = Path(os.environ["APPDATA"]) / "krita" / "pykrita" / "zenny_art"
    tasklist = Path(os.environ["SystemRoot"]) / "System32" / "tasklist.exe"
    if b"krita.exe" in subprocess.check_output([str(tasklist), "/FI", "IMAGENAME eq krita.exe"]).lower():
        parser.error("Krita is running. Preserve open work and close it before replacing the plugin.")
    print(update(profile, args.backup, args.action == "rollback"))
