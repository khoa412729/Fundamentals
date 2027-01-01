"""On-demand inventory, public export rehearsal and private local recovery."""
import argparse
import base64
import collections
import datetime as dt
import errno
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
import zipfile


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


copies = sibling("git-copy-receipt")
instructions = sibling("instruction-receipt")
SCANNER = Path(__file__).resolve().parents[1] / "personal-os" / "sensitive.mjs"
SHA256 = re.compile("[0-9a-f]{64}")
UNKNOWN = "unknown"


def git(repo, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", repo, *args],
                                   stderr=subprocess.DEVNULL)


def source(repo, pin):
    if not instructions.PIN.fullmatch(pin) or git(repo, "cat-file", "-t", pin) != b"commit\n":
        raise ValueError("expected original commit")
    commit, _, _, rows = copies.source_manifest(repo, pin, "", summary=True)
    if commit != pin:
        raise ValueError("revision mismatch")
    return rows


def inventory(repo, pin, audience):
    rows = source(repo, pin)
    groups = collections.Counter()
    licenses = 0
    surfaces = collections.Counter()
    for path, mode, *_ in rows:
        suffix = Path(path).suffix.lower()
        if mode in ("120000", "160000"):
            surfaces["references"] += 1
        elif suffix in {".cs", ".kt", ".py", ".sh", ".mjs", ".js", ".ts", ".tsx", ".ps1", ".java", ".c", ".cpp"}:
            surfaces["source"] += 1
        elif suffix in {".md", ".rst", ".txt", ".pdf", ".docx"}:
            surfaces["documents"] += 1
        elif suffix in {".yaml", ".yml", ".toml", ".json", ".xml", ".csv"}:
            surfaces["config_or_data"] += 1
        else:
            surfaces["other"] += 1
        group = instructions.group(os.fsencode(path), mode.encode())
        if group:
            groups[group] += 1
        if re.search(r"(^|/|[-_])(license|licence|copying|notice)([.\-_]|$)", path, re.I):
            licenses += 1
    # Include historical removals, even when no current path references them.
    removed = git(repo, "log", "--no-ext-diff", "--no-textconv", "--diff-filter=D",
                  "--name-only", "--format=", "-z", "--no-renames", pin)
    historic = set(removed.split(b"\0")) - {b""} - {os.fsencode(r[0]) for r in rows}
    return dict(commit=pin, intended=audience, entries=len(rows), activation=groups,
                removed_paths=len(historic), removed_activation=sum(
                    instructions.group(name, b"") is not None for name in historic),
                surfaces=surfaces, notice_candidates=licenses, history_commits=int(git(repo, "rev-list", "--count", pin)),
                shallow=git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true")


def api(repo, endpoint, projection):
    # Keep identities, tokens, URLs and names out of the Python process and receipts.
    pagination = ["--paginate"] if "per_page=100" in endpoint else []
    raw = subprocess.check_output(["gh", "api", "--hostname", "github.com", "--method", "GET",
                                   *pagination, "repos/" + repo + endpoint, "--jq", projection],
                                  stderr=subprocess.DEVNULL, timeout=60)
    return [json.loads(line) for line in raw.splitlines()]


def observe(repo, request=api):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_][a-zA-Z0-9_.-]*", repo):
        raise ValueError("invalid repository")
    observations = {}
    # Count only what the authenticated reader can see. A denied page invalidates the total.
    queries = {
        "settings": ("", "{visibility, forks:.forks_count, license:.license.spdx_id}"),
        "main": ("/branches/main", "{commit:.commit.sha}"),
        "releases": ("/releases?per_page=100",
                     "{visible:length,drafts:([.[]|select(.draft)]|length),assets:([.[].assets[]]|length)}"),
        "artifacts": ("/actions/artifacts?per_page=1", "{visible:.total_count}"),
        "collaborators": ("/collaborators?per_page=100",
                          "map(.role_name)|group_by(.)|map({(.[0]):length})|add // {}"),
        "teams": ("/teams?per_page=100", "map(.permission)|group_by(.)|map({(.[0]):length})|add // {}"),
        "views": ("/traffic/views", ".views | map({timestamp,count,uniques})"),
        "clones": ("/traffic/clones", ".clones | map({timestamp,count,uniques})"),
    }
    for key, (path, projection) in queries.items():
        try:
            pages = request(repo, path, projection)
            if not pages:
                raise ValueError("no data")
            if key in ("releases", "artifacts", "collaborators", "teams"):
                totals = collections.Counter()
                for page in pages:
                    totals.update(page)
                observations[key] = dict(totals)
            else:
                observations[key], = pages
        except (ValueError, TypeError, OSError, subprocess.SubprocessError):
            observations[key] = UNKNOWN
    return observations


def traffic(previous, fresh, today):
    # GitHub returns rolling daily snapshots. Replace even a partial day's count on refresh.
    days = {}
    for kind in ("views", "clones"):
        rows = fresh[kind]
        samples = list(previous.get(kind, {}).values()) + ([] if rows == UNKNOWN else rows)
        days[kind] = {}
        for row in samples:
            day = dt.datetime.strptime(row["timestamp"], "%Y-%m-%dT00:00:00Z").date()
            if 0 <= (today - day).days < 14:
                days[kind][day.isoformat()] = {k: row[k] for k in ("timestamp", "count", "uniques")}
    return days


def survey(repo, pin, audience, github=None, previous=None):
    result = inventory(repo, pin, audience)
    result.update(github=github, observed=dt.datetime.now(dt.timezone.utc).isoformat())
    if github:
        remote = observe(github)
        settings = remote["settings"]
        visibility = settings["visibility"] if settings != UNKNOWN else UNKNOWN
        result["exposure_review"] = (UNKNOWN if visibility == UNKNOWN
                                     else visibility == "public" and audience != "public")
        result["main_matches"] = remote["main"]["commit"] == pin if remote["main"] != UNKNOWN else UNKNOWN
        result["traffic_access"] = {k: remote[k] != UNKNOWN for k in ("views", "clones")}
        prior = previous or {}
        if prior.get("github", github) != github:
            raise ValueError("another repository")
        today = dt.date.fromisoformat(result["observed"][:10])
        result["traffic"] = traffic(prior.get("traffic", {}), remote, today)
        grants = {k: v for k, v in prior.get("grants", {}).items()
                  if 0 <= (today - dt.date.fromisoformat(k)).days < 14}
        grants[today.isoformat()] = {k: remote[k] for k in ("teams", "collaborators")}
        result["grants"] = grants
        result["remote"] = {k: v for k, v in remote.items() if k not in ("views", "clones")}
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_member(name):
    for part in name.split("/"):
        if (not part or part.startswith(".") or part.endswith((" ", ".")) or
                re.search(r'[\\:<>?"|*\x00-\x1f\x7f]', part) or
                re.match(r"^(con|prn|aux|nul|conin\$|conout\$|com\d|lpt\d) *(\.|$)",
                         unicodedata.normalize("NFKC", part), re.I)):
            raise ValueError("non-portable archive name")
    return unicodedata.normalize("NFC", name).casefold()


def scan(files):
    # One invocation for the selection. Neither bytes nor names are process arguments.
    payload = [{"name": name, "base64": base64.b64encode(data).decode("ascii")} for name, data in files.items()]
    result = subprocess.check_output(["node", SCANNER, "--batch"], input=json.dumps(payload).encode(),
                                     stderr=subprocess.DEVNULL)
    verdicts = json.loads(result)
    if (not isinstance(verdicts, list) or len(verdicts) != len(payload)
            or any(v not in ("CLEAN", "BLOCKED", "UNSUPPORTED") for v in verdicts)):
        raise ValueError("invalid scanner result")
    return verdicts


def check_content(files):
    if any(v != "CLEAN" for v in scan(files)):
        raise ValueError("sensitive or unsupported input")


def history_index(repo, pin):
    # -m includes merge-only edits. Disable rename detection to see every new alias.
    raw = git(repo, "log", "--no-ext-diff", "--no-textconv", "--no-renames", "--no-abbrev",
              "--raw", "-m", "--root", "--format=", "-z", "--diff-filter=AMT", pin)
    fields = raw.split(b"\0")
    aliases = collections.defaultdict(set)
    names = {}
    for header, name in zip(fields[:-1:2], fields[1::2], strict=True):
        _, mode, _, oid, _ = header.split()
        if mode == b"160000":
            continue  # external gitlink
        key = digest(name)
        aliases[oid.decode()].add(key)
        names[key] = name.decode("utf-8", "replace")
    return aliases, names


HISTORY_SCANNER = Path(__file__).with_name("history-scan.mjs")


REASONS = {"BLOCKED": {"credential_pattern", "restricted_or_identifier", "reserved_address_only",
                       "address_pattern", "other_label_or_mixed"},
           "UNSUPPORTED": {"image", "archive", "document", "font", "media", "compiled", "unknown"}}


def historical_content(repo, pending, details=None):
    # Single Git reader and scanner. Stream raw bytes, buffering at most one blob at a time.
    with tempfile.TemporaryFile() as requests:
        for oid in pending:
            requests.write(oid.encode() + b"\n")
        requests.seek(0)
        with subprocess.Popen(["git", "--no-replace-objects", "-C", repo, "cat-file", "--batch"],
                              stdin=requests, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
            command = ["node", HISTORY_SCANNER] + ([] if details is None else ["--triage"])
            output = subprocess.check_output(command, stdin=proc.stdout,
                                             stderr=subprocess.DEVNULL)
            if proc.wait():
                raise ValueError("incomplete traversal")
    results = {}
    for oid, line in zip(pending, output.decode("ascii").splitlines(), strict=True):
        found, verdict, *reason = line.split()
        if details is not None:
            if len(reason) != 1 or reason[0] not in REASONS.get(verdict, {"none"}):
                raise ValueError("unexpected triage result")
            details[oid] = reason[0]
        elif reason:
            raise ValueError("unexpected historical result")
        if found != oid or verdict not in ("CLEAN", "BLOCKED", "UNSUPPORTED"):
            raise ValueError("unexpected historical verdict")
        results[oid] = verdict
    return results


def scanner_revision():
    implementation = SCANNER.parent / "devices" / "zenny" / "Sensitive.cjs"
    return digest(b"history-v1:" + b"\0".join(path.read_bytes() for path in
                                             (SCANNER, HISTORY_SCANNER, implementation)))


def history(repo, pin, cache, *, triage=False):
    current = {obj for _, _, kind, obj in source(repo, pin) if kind == "blob"}
    aliases, names = history_index(repo, pin)
    if not current.issubset(aliases):
        raise ValueError("missing pinned blob")
    revision = scanner_revision()
    if cache.get("scanner") != revision:
        cache.clear()
    previous = cache.get("blobs", {})
    blobs = {oid: previous[oid] for oid in aliases
             if previous.get(oid) in ("CLEAN", "BLOCKED", "UNSUPPORTED")}
    details = {} if triage else None
    pending = aliases.keys() - blobs.keys()
    if triage:
        pending.update(oid for oid, status in blobs.items() if status != "CLEAN")
    hits = len(aliases) - len(pending)
    if pending:
        blobs.update(historical_content(repo, sorted(pending), details))
    # Separate file names from content so a rename to a sensitive name cannot reuse a clean verdict.
    old_names = cache.get("names", {})
    labels = {key: old_names[key] for key in names
              if old_names.get(key) in ("CLEAN", "BLOCKED", "UNSUPPORTED")}
    missing = dict.fromkeys((names[k] for k in names.keys() - labels.keys()), b"")
    if missing:
        statuses = dict(zip(missing, scan(missing), strict=True))
        labels.update({k: statuses[names[k]] for k in names.keys() - labels.keys()})
    if scanner_revision() != revision:
        raise ValueError("scanner changed")
    counts = {"current": collections.Counter(), "history_only": collections.Counter()}
    groups = {scope: {key: collections.Counter() for key in (*REASONS, "blocked_provenance")}
              for scope in counts}
    fixture = re.compile(r"(?:^|[/._-])(?:tests?|fixtures?|samples?|examples?|spec)(?:[/._-]|$)", re.I)
    for oid, paths in aliases.items():
        flags = {labels[path] for path in paths} | {blobs[oid]}
        verdict = "BLOCKED" if "BLOCKED" in flags else "UNSUPPORTED" if "UNSUPPORTED" in flags else "CLEAN"
        scope = "current" if oid in current else "history_only"
        counts[scope][verdict] += 1
        if triage and verdict != "CLEAN":
            reason = details[oid] if blobs[oid] == verdict else "name_signal"
            groups[scope][verdict][reason] += 1
            if verdict == "BLOCKED":
                marked = sum(bool(fixture.search(names[k])) for k in paths)
                origin = "all_test_named" if marked == len(paths) else "mixed_alias" if marked else "other"
                groups[scope]["blocked_provenance"][origin] += 1
    cache.clear()
    cache.update(kind="history-cache", scanner=revision, blobs=blobs, names=labels)
    return dict(**({"triage": groups, "publication_authorized": False} if triage else {}),
                commit=pin, scanner=revision, unique_blobs=len(blobs), reused=hits, verdicts=counts,
                shallow=git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true")


def validate_names(selected):
    names = {safe_member(name) for name in selected}
    if not selected or len(names) != len(selected) or any(
            parent.as_posix() in names for name in names for parent in Path(name).parents):
        raise ValueError("empty or duplicate")


def selected_blobs(repo, pin, selected):
    validate_names(selected)
    rows = source(repo, pin)
    entries = {name: (mode, obj) for name, mode, _, obj in rows}
    files = {}
    for name in sorted(selected):
        mode, obj = entries[name]
        if mode not in ("100644", "100755"):
            raise ValueError("unsupported Git object")
        files[name] = git(repo, "cat-file", "blob", obj)
    return files, len(rows) - len(files)


def package_files(files, comment=b""):
    manifest = {}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.comment = comment
        for name, data in sorted(files.items()):
            manifest[name] = digest(data)
            member = zipfile.ZipInfo(name)  # fixed epoch, no original host, permissions or author
            member.create_system = 0
            member.external_attr = 32
            archive.writestr(member, data)
    with zipfile.ZipFile(buffer) as archive:
        if archive.comment != comment or archive.namelist() != sorted(files):
            raise ValueError("unexpected archive entries")
        for item in archive.infolist():
            if item.extra or item.comment or digest(archive.read(item)) != manifest[item.filename]:
                raise ValueError("archive contents changed")
    return buffer.getvalue(), manifest


def preview(repo, pin, selected):
    files, excluded = selected_blobs(repo, pin, selected)
    check_content(files)
    raw, manifest = package_files(files)
    return dict(commit=pin, selected=len(files), excluded=excluded,
                archive_sha256=digest(raw), members=manifest, dry_run=True)


def reparse(info):
    return getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT


def read_regular(path, *, contents=False):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or reparse(info):
        raise ValueError("expected regular file")
    with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
                          getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)), "rb") as handle:
        opened = os.fstat(handle.fileno())
        if not copies.opened_same_file(info, opened):
            raise ValueError("changed input")
        if contents:
            data = handle.read()
        else:
            h = hashlib.sha256()
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                h.update(block)
        if (copies.file_stamp(opened) != copies.file_stamp(os.fstat(handle.fileno()))
                or copies.file_stamp(info) != copies.file_stamp(path.lstat())):
            raise ValueError("changed input")
        return (data, copies.file_stamp(info)) if contents else h.hexdigest()


def file_digest(path):
    return read_regular(path)


def fingerprint(repo, pin, release, artifact, expected, source_path=None):
    entries = {name: (mode, obj) for name, mode, _, obj in source(repo, pin)}
    actual = file_digest(artifact)
    if not SHA256.fullmatch(expected) or expected != actual:
        raise ValueError("artifact differs from reviewed digest")
    if source_path:
        mode, obj = entries[source_path]
        if mode not in ("100644", "100755") or digest(git(repo, "cat-file", "blob", obj)) != actual:
            raise ValueError("source mismatch")
    return dict(commit=pin, release=release, artifact_sha256=actual, verified_source_path=source_path,
                publisher=UNKNOWN, build_link=UNKNOWN)


def compare(receipt, sample):
    known = list(receipt.get("members", {}).items())
    for key in ("artifact_sha256", "archive_sha256"):
        if key in receipt:
            known.append((key, receipt[key]))
    if not known or any(not SHA256.fullmatch(value) for _, value in known):
        raise ValueError("invalid comparison receipt")
    actual = file_digest(sample)
    matches = [key for key, value in known if value == actual]
    return dict(commit=receipt["commit"], sample_sha256=actual, matching_entries=matches,
                result="review" if matches else "no_exact_match")


def decoy_lab():
    # A local resource and dummy token with no receiver, permissions or real identity.
    token = b"synthetic-test-only::asset-marker"
    with tempfile.TemporaryDirectory() as folder:
        resource = Path(folder) / "fixture.txt"
        resource.write_bytes(b"Local test data " + token)
        events = [("preview", resource.read_bytes()[:64]),
                  ("scanner", resource.read_bytes().split()[-1]),
                  ("test-copy", resource.read_bytes()), ("ordinary", b"unrelated sample")]
    matches = [origin for origin, sample in events if token in sample]
    return dict(events=len(events), matches=len(matches), test_copy="test-copy" in matches,
                false_positives=sum(label in matches for label in ("preview", "scanner", "ordinary")))


def create_private(path, data):
    flags = os.O_CREAT | os.O_WRONLY | os.O_EXCL | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())


def write_private(path, result, refresh=False):
    # Use an owner-controlled directory outside version control.
    data = result if isinstance(result, bytes) else json.dumps(result, sort_keys=True).encode()
    tmp = tempfile.NamedTemporaryFile("wb", dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        if refresh:
            os.replace(tmp.name, path)
        elif os.name == "nt":
            os.rename(tmp.name, path)  # On Windows, fails if the destination exists.
        else:
            try:
                os.link(tmp.name, path)  # never replace an unrelated concurrent writer
            except OSError as error:
                if error.errno not in (errno.EPERM, errno.EOPNOTSUPP):
                    raise
                # Removable media without hard links. Never consume an interrupted copy without its pin.
                create_private(path, data)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def private_output(path):
    in_git = subprocess.run(["git", "-C", path.parent.resolve(), "rev-parse", "--git-dir"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if in_git.returncode == 0 or path.is_symlink():
        raise ValueError("keep private results outside Git")


def local_path(path, *, outside_git=False):
    """Use a caller-controlled parent with no linked or reparse components."""
    path = path.absolute()
    if ".." in path.parts or (os.name == "nt" and (
            not re.fullmatch("[A-Za-z]:", path.drive) or ":" in str(path)[2:])):
        raise ValueError("unsafe local path")
    for parent in reversed(path.parents):
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or reparse(info):
            raise ValueError("unsafe directory")
        if outside_git and os.path.lexists(parent / ".git"):
            raise ValueError("use an independent location")
    return path


def local_selection(root, names):
    validate_names(names)
    files, stamps = {}, {}
    for name in names:
        path = local_path(root / name)
        if path.lstat().st_nlink != 1:
            raise ValueError("linked input")
        files[name], stamps[name] = read_regular(path, contents=True)
    for name in names:
        if stamps[name] != copies.file_stamp(local_path(root / name).lstat()):
            raise ValueError("changed during capture")
    return files


def check_snapshot(files, documents):
    # Opaque documents need independent byte pins. Never override a BLOCKED signal.
    for (name, data), verdict in zip(files.items(), scan(files), strict=True):
        if name not in documents:
            if verdict != "CLEAN":
                raise ValueError("sensitive or unsupported input")
            continue
        if verdict != "UNSUPPORTED" or documents[name] != digest(data):
            raise ValueError("unreviewed document")
        suffix = Path(name).suffix.lower()
        if suffix == ".pdf":
            if not data.startswith(b"%PDF-"):
                raise ValueError("expected PDF")
        else:
            entry = {".docx": "word/document.xml", ".xlsx": "xl/workbook.xml"}[suffix]
            with zipfile.ZipFile(io.BytesIO(data)) as package:
                package.getinfo(entry)


def office_preflight(document, expected, xml_budget=None):
    path = local_path(document)
    if not SHA256.fullmatch(expected) or path.suffix.lower() not in (".docx", ".xlsx"):
        raise ValueError("unsupported input")
    data, stamp = read_regular(path, contents=True)
    if digest(data) != expected:
        raise ValueError("document changed")
    result = sibling("office_preflight").inspect(data, path.suffix.lower(), xml_budget)
    if copies.file_stamp(local_path(path).lstat()) != stamp:
        raise ValueError("changed during inspection")
    return dict(result, document_sha256=expected)


def backup(root, paths, documents, archive, pin=None):
    archive = local_path(archive, outside_git=True)
    if os.path.lexists(archive):
        raise FileExistsError()
    captured = dt.datetime.now(dt.timezone.utc).isoformat()
    names = list(paths) + [name for name, _ in documents]
    if pin is None:
        files = local_selection(root, names)
    else:
        files, _ = selected_blobs(root, pin, names)
    check_snapshot(files, dict(documents))
    meta = dict(format="selected-v1", commit=pin, captured=captured, opaque=len(documents))
    raw, _ = package_files(files, json.dumps(meta, sort_keys=True).encode("ascii"))
    expected = digest(raw)
    write_private(archive, raw)
    if file_digest(archive) != expected:
        raise ValueError("backup changed")
    return dict(**meta, archive_sha256=expected, selected=len(files), bytes=len(raw),
                clock="local_unverified", independent_copy=UNKNOWN, encrypted=False)


def open_backup(archive, expected):
    # Require a separately retained pin and check the exact bytes before parsing any ZIP data.
    if not SHA256.fullmatch(expected):
        raise ValueError("missing independent pin")
    raw, _ = read_regular(local_path(archive), contents=True)
    if digest(raw) != expected:
        raise ValueError("wrong backup")
    with zipfile.ZipFile(io.BytesIO(raw)) as package:
        meta = json.loads(package.comment)
        if (set(meta) != {"format", "commit", "captured", "opaque"} or meta["format"] != "selected-v1"
                or (meta["commit"] is not None and not instructions.PIN.fullmatch(meta["commit"]))
                or type(meta["opaque"]) is not int or not 0 <= meta["opaque"] <= len(package.infolist())):
            raise ValueError("unexpected metadata")
        captured = dt.datetime.fromisoformat(meta["captured"])
        age = (dt.datetime.now(dt.timezone.utc) - captured).total_seconds()
        validate_names(package.namelist())
        contents = {}
        for entry in package.infolist():
            if (entry.filename != entry.orig_filename or entry.external_attr != 32 or entry.extra
                    or entry.comment or entry.create_system != 0 or entry.flag_bits & ~0x800
                    or entry.compress_type != zipfile.ZIP_STORED or entry.compress_size != entry.file_size):
                raise ValueError("unexpected member")
            contents[entry.filename] = package.read(entry)
    return dict(selected=len(contents), opaque=meta["opaque"], clock="local_unverified",
                age_seconds=int(age) if age >= 0 else UNKNOWN), contents


def verify_tree(root, files):
    """Confirm bytes, membership and regular-file types, including after a lost acknowledgement."""
    local_path(root / "probe", outside_git=True)
    files_left = set(files)
    dirs_left = {parent.as_posix() for name in files for parent in Path(name).parents if parent != Path(".")}

    def fail(error):
        raise error

    for current, dirs, children in os.walk(root, onerror=fail):
        for directory in dirs:
            child = Path(current) / directory
            info = child.lstat()
            if not stat.S_ISDIR(info.st_mode) or reparse(info):
                raise ValueError("linked destination")
            dirs_left.remove(child.relative_to(root).as_posix())
        for name in children:
            child = Path(current) / name
            key = child.relative_to(root).as_posix()
            files_left.remove(key)
            if child.lstat().st_nlink != 1 or file_digest(local_path(child)) != digest(files[key]):
                raise ValueError("changed output")
    if files_left or dirs_left:
        raise ValueError("missing output")


def restore(archive, expected, destination=None, *, verify_only=False):
    result, files = open_backup(archive, expected)
    if destination is None:
        if not verify_only:
            raise ValueError("missing destination")
        return dict(**result, status="archive_verified")
    root = local_path(destination, outside_git=True)
    if not verify_only:
        # Reserve the new directory exclusively. Leave interrupted work for reconciliation.
        root.mkdir(mode=0o700)
        for name, data in files.items():
            target = root / name
            for parent in reversed(Path(name).parents):
                if parent != Path("."):
                    local_path(root / parent).mkdir(mode=0o700, exist_ok=True)
            create_private(local_path(target), data)
    verify_tree(root, files)
    return dict(**result, status="tree_verified")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. See --help.\n")


def main():
    p = Parser(description=__doc__)
    commands = p.add_subparsers(dest="cmd", required=True)
    commands.add_parser("decoy-lab")
    office = commands.add_parser("office", help="review DOCX or XLSX metadata locally without activation")
    office.add_argument("document", type=Path)
    office.add_argument("--expected", required=True, help="reviewed SHA-256 of the exact document")
    office.add_argument("--xml-budget", type=int, help="optional total expanded XML bytes")
    office.add_argument("--receipt", required=True, type=Path)
    save = commands.add_parser("backup", help="save a selection to a new private ZIP")
    save.add_argument("root", type=Path)
    save.add_argument("paths", nargs="*")
    save.add_argument("--pin", help="use original blobs from this full Git commit instead of local edits")
    save.add_argument("--document", nargs=2, metavar=("NAME", "SHA256"), action="append", default=[])
    save.add_argument("--archive", type=Path, required=True)
    save.add_argument("--receipt", type=Path, required=True)
    for mode in ("restore", "verify-backup"):
        load = commands.add_parser(mode)
        load.add_argument("archive", type=Path)
        load.add_argument("--expected", required=True, help="independently retained ZIP SHA-256")
        load.add_argument("--destination", type=Path, required=mode == "restore")
    cmd = {k: commands.add_parser(k) for k in ("inventory", "history", "preview", "fingerprint", "compare")}
    for name, sub in cmd.items():
        if name != "compare":
            sub.add_argument("repo", type=Path)
            sub.add_argument("pin")
        sub.add_argument("--receipt", type=Path, required=True)
    cmd["history"].add_argument("--cache", type=Path)
    cmd["history"].add_argument("--triage", action="store_true",
                                help="count signal and format hints privately without clearing findings")
    cmd["inventory"].add_argument("--github")
    cmd["inventory"].add_argument("--audience", choices=["private", "internal", "public", "mixed", UNKNOWN],
                                  default=UNKNOWN)
    cmd["preview"].add_argument("paths", nargs="+")
    cmd["fingerprint"].add_argument("release")
    cmd["fingerprint"].add_argument("artifact", type=Path)
    cmd["fingerprint"].add_argument("expected")
    cmd["fingerprint"].add_argument("--source-path")
    cmd["compare"].add_argument("reference", type=Path)
    cmd["compare"].add_argument("sample", type=Path)
    args = p.parse_args()
    if args.cmd == "decoy-lab":
        print(json.dumps(decoy_lab()))
        return
    if args.cmd in ("verify-backup", "restore"):
        started = time.monotonic()
        result = restore(args.archive, args.expected, args.destination, verify_only=args.cmd == "verify-backup")
        print(json.dumps(dict(**result, elapsed_seconds=round(time.monotonic() - started, 4))))
        return
    if args.cmd == "office":
        local_path(args.receipt, outside_git=True)
        private_output(args.receipt)
        if os.path.lexists(args.receipt):
            raise FileExistsError()
    elif args.cmd == "backup":
        os.environ["GIT_NO_LAZY_FETCH"] = "1"
        local_path(args.receipt, outside_git=True)
        if args.receipt.absolute() == args.archive.absolute():
            raise ValueError("separate backup and receipt")
        if os.path.lexists(args.receipt):
            raise FileExistsError()
    else:
        private_output(args.receipt)
    old = None
    if args.receipt.exists():
        if args.cmd != "inventory" or not args.github or not args.receipt.is_file():
            raise ValueError("choose a new receipt")
        old = json.loads(args.receipt.read_text())
        if old.get("kind") != "inventory" or old.get("github") != args.github:
            raise ValueError("unrelated receipt")
    if args.cmd == "office":
        result = office_preflight(args.document, args.expected, args.xml_budget)
    elif args.cmd == "backup":
        result = backup(args.root, args.paths, args.document, args.archive, args.pin)
    elif args.cmd == "inventory":
        result = survey(args.repo, args.pin, args.audience, args.github, old)
    elif args.cmd == "history":
        os.environ["GIT_NO_LAZY_FETCH"] = "1"
        cache = {}
        if args.cache:
            private_output(args.cache)
            if args.cache.resolve() == args.receipt.resolve():
                raise ValueError("separate cache and receipt")
            refresh = args.cache.exists()
            if refresh:
                cache = json.loads(args.cache.read_text())
                if cache.get("kind") != "history-cache":
                    raise ValueError("unrelated cache")
        result = history(args.repo, args.pin, cache, triage=args.triage)
        if args.cache:
            write_private(args.cache, cache, refresh)
    elif args.cmd == "preview":
        result = preview(args.repo, args.pin, args.paths)
    elif args.cmd == "fingerprint":
        result = fingerprint(args.repo, args.pin, args.release, args.artifact, args.expected, args.source_path)
    else:
        result = compare(json.loads(args.reference.read_text()), args.sample)
    result["kind"] = args.cmd
    write_private(args.receipt, result, refresh=old is not None)
    print("Private receipt updated. Review locally before any action.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError,
            zipfile.BadZipFile, zipfile.LargeZipFile, OverflowError, RecursionError):
        sys.exit("Cannot complete asset check. Verify selection, content, source pins and local access.")
