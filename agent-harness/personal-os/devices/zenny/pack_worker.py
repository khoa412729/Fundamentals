"""Publish a verified, versioned Harness worker beside an existing worker.

Usage: python -I -B -S pack_worker.py SOURCE_DIR PARENT_SHA CHILD_SHA BACKEND_SHA
Append --engine-map PLAN.json PLAN_SHA to include explicit, reviewed engine
dependencies. Use --check instead for a read-only check of a worker directory
and its own three pins. No reviewed code is imported or started.

The plan's "files" maps absolute manifest-pinned source paths to their exact
basenames inside the worker's engine directory. Optional "dispatcher" and
"overrides" entries identify independently reviewed code adaptations:
{"files":{"/source/queue.py":"queue.py"},
 "dispatcher":{"path":"/review/dispatcher.py","sha256":"..."},
 "overrides":{"/source/queue.py":{"path":"/review/queue.py","sha256":"..."}}}
Optional "extras" maps InputFixture.exe to its reviewed path and SHA-256.
Optional "evidence" lists reviewed parent-only files for archival outside
the engine path. Select only non-secret code and static resources. Check session
and journal routing separately. No existing state directory is copied.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


PARENT, CHILD, BACKEND = FILES = ("manifest.json", "child-manifest.json", "child_backend.py")


class Conflict(Exception):
    """Fixed error labels only. Do not include paths or manifest data in output."""


def sha(value):
    return hashlib.sha256(value).hexdigest()


def pin(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", value):
        raise Conflict("INVALID_PIN")
    return value.lower()


def regular(path, directory=False):
    if not path.is_absolute() or ".." in path.parts:
        raise Conflict("ABSOLUTE_PATH_REQUIRED")
    if os.name == "nt" and (not re.fullmatch("[a-zA-Z]:", path.drive) or ":" in str(path)[2:]
                            or any(part.endswith((" ", ".")) for part in path.parts[1:])):
        raise Conflict("INVALID_LOCAL_PATH")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Conflict("INDIRECT_PATH")
    if not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode):
        raise Conflict("FILE_TYPE")
    return info


def checked(path, expected, retain=False):
    before = regular(path)
    with path.open("rb") as source:
        if not os.path.samestat(before, os.fstat(source.fileno())):
            raise Conflict("FILE_CHANGED")
        if retain:
            data = source.read()
            actual = sha(data)
        else:
            digest = hashlib.sha256()
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
            actual = digest.hexdigest()
    if actual != expected or not os.path.samestat(before, regular(path)):
        raise Conflict("PIN_MISMATCH")
    if retain:
        return data


def unique(items):
    table = dict(items)
    if len(table) != len(items):
        raise Conflict("DUPLICATE_KEY")
    return table


def verify_manifest(data, pending=None):
    record = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    pins = record.get("pins") if isinstance(record, dict) else None
    if not isinstance(pins, dict) or not pins:
        raise Conflict("MISSING_PINS")
    seen = set()
    for key, digest in pins.items():
        dependency = Path(key)
        if dependency in seen:
            raise Conflict("DUPLICATE_PATH")
        seen.add(dependency)
        if pending is not None and dependency in pending:
            if pending[dependency] != pin(digest):
                raise Conflict("RELOCATED_PIN")
        else:
            checked(dependency, pin(digest))
    return record


def members(text, start):
    """Locate string tokens in an already validated object without reformatting it."""
    decoder = json.JSONDecoder()
    pos = start + 1
    while True:
        pos = re.compile(r"\s*").match(text, pos).end()
        if text[pos] == "}":
            break
        key, end = decoder.raw_decode(text, pos)
        value_start = re.compile(r"\s*:\s*").match(text, end).end()
        _, value_end = decoder.raw_decode(text, value_start)
        yield key, pos, end, value_start, value_end
        pos = re.compile(r"\s*,?").match(text, value_end).end()


def relocate(data, record, changes_by_path, child_paths=None, extra=None):
    # Preserve the BOM, line endings, key order and unrelated evidence. Only
    # patch selected keys and, for adapted code, their corresponding values.
    text = data.decode("utf-8")
    changes = []
    for field, _, _, start, _ in members(text, text.index("{")):
        if field == "pins":
            for key, left, right, vstart, vend in members(text, start):
                if Path(key) in changes_by_path:
                    target, digest = changes_by_path[Path(key)]
                    changes.append((left, right, json.dumps(str(target))))
                    if pin(record["pins"][key]) != digest:
                        changes.append((vstart, vend, json.dumps(digest)))
            if extra:
                target, digest = extra
                changes.append((vend, vend, "," + json.dumps(str(target)) + ":" + json.dumps(digest)))
        elif child_paths and field in ("evidence", "owner_draft_recovery_candidate") and isinstance(record[field], dict):
            for key, _, _, left, right in members(text, start):
                if key == "old_manifest" and record[field][key] == str(child_paths[0]):
                    changes.append((left, right, json.dumps(str(child_paths[1]))))
    for left, right, replacement in reversed(changes):
        text = text[:left] + replacement + text[right:]
    return text.encode("utf-8")


def reviewed_file(entry, suffix=".py"):
    if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
        raise Conflict("INVALID_REPLACEMENT")
    source = Path(entry["path"])
    if source.suffix.lower() != suffix:
        raise Conflict("INVALID_REPLACEMENT")
    return checked(source, pin(entry["sha256"]), True)


def engine_files(raw, records, source, target, backend):
    plan = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(plan, dict) or set(plan) - {"files", "dispatcher", "overrides", "extras", "evidence"}:
        raise Conflict("INVALID_PLAN")
    selected = plan.get("files")
    overrides = plan.get("overrides", {})
    if (not isinstance(selected, dict) or not selected or not isinstance(overrides, dict)
            or overrides.keys() - selected.keys()):
        raise Conflict("INVALID_SELECTION")
    known = {Path(name): pin(digest) for record in records for name, digest in record["pins"].items()}
    output = {}
    moves = {}
    names = set()
    for key, relative in selected.items():
        path = Path(key)
        if (path not in known or path == source / BACKEND or path in moves or
                path.suffix.lower() not in (".py", ".exe", ".cs", ".json") or
                (key in overrides and path.suffix.lower() != ".py")):
            raise Conflict("INVALID_ENGINE_SOURCE")
        if (relative != path.name or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", relative) or
                re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?:\..*)?", relative, re.I)):
            raise Conflict("INVALID_ENGINE_PATH")
        if relative.casefold() in names:
            raise Conflict("DUPLICATE_DESTINATION")
        names.add(relative.casefold())
        destination = Path("engine") / relative
        data = (reviewed_file(overrides[key]) if key in overrides
                else checked(path, known[path], True))
        output[destination] = data
        moves[path] = (target / destination, sha(data))
    if "dispatcher" in plan:
        backend = reviewed_file(plan["dispatcher"])
    extra = None
    if "extras" in plan:
        extras = plan["extras"]
        name = "InputFixture.exe"
        if not isinstance(extras, dict) or set(extras) != {name} or name.casefold() in names:
            raise Conflict("INVALID_EXTRA")
        data = reviewed_file(extras[name], ".exe")
        destination = Path("engine") / name
        output[destination] = data
        extra = target / destination, sha(data)
    if "evidence" in plan:
        evidence_files(plan, records, target, output, moves)
    return output, moves, backend, extra


def evidence_files(plan, records, target, output, moves):
    """Snapshot an explicit set of historical parent pins outside the import path.

    They are still verified on every dispatch. No parent code runs here. Never
    select a child input, a journal directory or a path supplied by a receipt.
    """
    paths = plan["evidence"]
    if not isinstance(paths, list) or not paths:
        raise Conflict("INVALID_EVIDENCE")
    parent = {Path(name): pin(digest) for name, digest in records[0]["pins"].items()}
    child = set(map(Path, records[1]["pins"]))
    for number, name in enumerate(paths):
        if not isinstance(name, str):
            raise Conflict("INVALID_EVIDENCE")
        path = Path(name)
        if path not in parent or path in child or path in moves:
            raise Conflict("INVALID_EVIDENCE")
        relative = Path("evidence") / f"{number:04d}.bin"
        output[relative] = checked(path, parent[path], True)
        moves[path] = (target / relative, parent[path])


def share_session_receipts(engine):
    """The unelevated launcher must read the admin's immediate status files.

    On recent Windows Python, temporary directories grant OWNER RIGHTS.
    An elevated file can be owned by Administrators instead of the user.
    Add only the creating SID, read-only, files one level deep. Never grant
    a group, change an existing package or make a session directory writable.
    """
    if os.name != "nt" or not (engine / "admin_v37_candidate.py").is_file():
        return
    regular(engine, directory=True)
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = r"""
$ErrorActionPreference = 'Stop'
$user = [Security.Principal.WindowsIdentity]::GetCurrent().User
$folder = [IO.DirectoryInfo]::new([Environment]::CurrentDirectory)
if ($folder.Name -ne 'engine') { exit 11 }
# Write only the DACL. Reapplying a whole security descriptor, including
# group/owner, can require unrelated privileges in a hosted Windows runner.
$acl = $folder.GetAccessControl([Security.AccessControl.AccessControlSections]::Access)
$scope = [Security.AccessControl.PropagationFlags]::InheritOnly -bor [Security.AccessControl.PropagationFlags]::NoPropagateInherit
$rule = [Security.AccessControl.FileSystemAccessRule]::new($user,
    [Security.AccessControl.FileSystemRights]::Read,
    [Security.AccessControl.InheritanceFlags]::ObjectInherit, $scope,
    [Security.AccessControl.AccessControlType]::Allow)
$acl.AddAccessRule($rule)
$folder.SetAccessControl($acl)
$rules = $folder.GetAccessControl().GetAccessRules($true,$false,[Security.Principal.SecurityIdentifier])
if (!($rules | Where-Object { $_.IdentityReference -eq $user -and
    $_.AccessControlType -eq 'Allow' -and ($_.InheritanceFlags -band [Security.AccessControl.InheritanceFlags]::ObjectInherit) -and
    ($_.FileSystemRights -band 1) })) { exit 12 }
"""
    result = subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-Command", script],
                            cwd=engine, capture_output=True)
    if result.returncode:
        raise Conflict("SESSION_RECEIPT_ACL_" + str(result.returncode))


def publish(stage, target):
    # A POSIX rename can silently replace an existing empty directory.
    # Windows rename already has no-replace semantics. Use the same on Linux.
    if os.name == "nt":
        stage.rename(target)
    elif sys.platform == "linux":
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(target), 1):
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
    else:
        raise Conflict("NO_EXCLUSIVE_RENAME")


# Keep in sync with Device.CheckEngine. These are observed as directory
# entries only. Never open, hash, rewrite or copy live session data.
STATE = {".json", ".jsonl", ".log", ".txt", ".tmp", ".lock", ".bak", ".pid",
         ".csv", ".tsv", ".png", ".bmp", ".jpg", ".jpeg", ".webp", ".db",
         ".sqlite", ".sqlite3", ".pending", ".partial", ".done", ".ready",
         ".lease", ".marker", ".sha256", ".md", ".bin", ".flag", ".part",
         ".docx", ".xlsx", ".pptx", ".pdf", ".rtf", ".zip"}


def check_state(path):
    stack = [path]
    while stack:
        item = stack.pop()
        try:
            directory = stat.S_ISDIR(item.lstat().st_mode)
            info = regular(item, directory)
        except FileNotFoundError:
            continue  # Transient state disappeared. Pinned files are checked separately.
        name = item.name.lower()
        if name == "__pycache__" or name.endswith((".local", ".deps.json", ".runtimeconfig.json")):
            raise Conflict("UNEXPECTED_CONTENTS")
        if directory:
            # Only descend into potential packages. Never scan arbitrary
            # generated documents in output directories like apps-job-*.
            if "-" not in name:
                try:
                    stack.extend(item.iterdir())
                except FileNotFoundError:
                    pass
        elif info.st_nlink != 1 or (item.suffix.lower() not in STATE and name not in {"stop", "ready"}):
            raise Conflict("UNEXPECTED_CONTENTS")


def verify_set(folder, expected, running=False):
    # Reject extra contents outside the engine. A previously run engine can
    # contain journals, checked by metadata alone without following links.
    children = {}
    for name in expected:
        while name != Path("."):
            children.setdefault(name.parent, set()).add(name.name)
            name = name.parent
    for name, entries in children.items():
        regular(folder / name, directory=True)
        actual = {entry.name for entry in (folder / name).iterdir()}
        if entries - actual or (actual - entries and not (running and name == Path("engine"))):
            raise Conflict("UNEXPECTED_CONTENTS")
        for entry in actual - entries:
            check_state(folder / name / entry)
    for name, digest in expected.items():
        if regular(folder / name).st_nlink != 1:
            raise Conflict("LINKED_COMPONENT")
        checked(folder / name, digest)


def snapshots(source, pins):
    regular(source, directory=True)
    # Verify all three files before using any manifest-provided paths.
    files = [checked(source / name, digest, True) for name, digest in zip(FILES, pins)]
    records = [verify_manifest(data) for data in files[:2]]
    refs = [value for name, value in records[1]["pins"].items() if Path(name) == source / BACKEND]
    if len(refs) != 1 or pin(refs[0]) != pins[2]:
        raise Conflict("BACKEND_BINDING")
    return files, records


def coverage(folder, records):
    counts = {}
    for label, record in zip(("parent", "child"), records):
        paths = [Path(name) for name in record["pins"]]
        outside = [p for p in paths if folder not in p.parents]
        counts[label] = dict(total=len(paths), external=len(outside),
                             externalPython=sum(p.suffix.lower() == ".py" for p in outside))
    return counts


def inspect_worker(folder, parent_sha, child_sha, backend_sha):
    folder = Path(folder)
    pins = tuple(map(pin, (parent_sha, child_sha, backend_sha)))
    _, records = snapshots(folder, pins)
    if folder.name.startswith("ZennyHarness.Worker-"):
        expected = dict(zip(map(Path, FILES), pins))
        for record in records:
            for key, digest in record["pins"].items():
                if folder in Path(key).parents:
                    expected[Path(key).relative_to(folder)] = pin(digest)
        verify_set(folder, expected, running=True)
    return dict(status="VERIFIED", dependencies=coverage(folder, records))


def pack(source, parent_sha, child_sha, backend_sha, plan=None, plan_sha=None):
    source = Path(source)
    pins = tuple(map(pin, (parent_sha, child_sha, backend_sha)))
    identity = " ".join(pins)
    if plan is not None:
        identity += " engine-v1 " + pin(plan_sha)
    worker_id = sha(identity.encode("ascii"))
    target = source.parent / ("ZennyHarness.Worker-" + worker_id)
    (parent, child, backend), records = snapshots(source, pins)
    output, moves, extra = {}, {}, None
    if plan is not None:
        raw = checked(Path(plan), pin(plan_sha), True)
        output, moves, backend, extra = engine_files(raw, records, source, target, backend)
    moves[source / BACKEND] = (target / BACKEND, sha(backend))
    if plan is not None:
        parent = relocate(parent, records[0], moves)
    child = relocate(child, records[1], moves, (source / CHILD, target / CHILD), extra)
    output.update(zip(map(Path, FILES), (parent, child, backend)))
    expected = {name: sha(data) for name, data in output.items()}
    installed = tuple(expected[Path(name)] for name in FILES)
    pending = {target / name: digest for name, digest in expected.items()}
    for data in (parent, child):
        verify_manifest(data, pending)
    if not os.path.lexists(target):
        with tempfile.TemporaryDirectory(prefix=".zh-worker-", dir=source.parent) as directory:
            stage = Path(directory)
            for name, data in output.items():
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            if plan is not None:
                share_session_receipts(stage / "engine")
            verify_set(stage, expected)
            try:
                publish(stage, target)
            except FileExistsError:
                pass  # A concurrent publisher must have produced the exact same set.
    verify_set(target, expected, running=True)
    final = [verify_manifest(data) for data in (parent, child)]
    if pin(final[1]["pins"].get(str(target / BACKEND))) != installed[2]:
        raise Conflict("RELOCATED_BACKEND")
    result = dict(status="VERIFIED", workerId=worker_id, runtimePins=" ".join(installed))
    if plan is not None:
        result.update(engineFiles=sum(name.parent == Path("engine") for name in output),
                      evidenceFiles=sum(name.parent == Path("evidence") for name in output),
                      dependencies=coverage(target, final))
    return result


if __name__ == "__main__":
    try:
        if len(sys.argv) == 5:
            result = pack(*sys.argv[1:])
        elif len(sys.argv) == 6 and sys.argv[5] == "--check":
            result = inspect_worker(*sys.argv[1:5])
        elif len(sys.argv) == 8 and sys.argv[5] == "--engine-map":
            result = pack(*sys.argv[1:5], *sys.argv[6:])
        else:
            raise Conflict("USAGE")
        print(json.dumps(result))
    except (Conflict, ValueError, OSError, RecursionError, TypeError) as exc:
        print(json.dumps(dict(status="FAILED", error=str(exc) if isinstance(exc, Conflict) else type(exc).__name__)))
        sys.exit(1)
