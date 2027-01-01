"""On-demand, read-only exposure inventory, public export rehearsal and comparison."""
import argparse
import base64
import collections
import datetime as dt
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
                re.match(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", part, re.I)):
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


def historical_content(repo, pending):
    # Single Git reader and scanner. Stream raw bytes, buffering at most one blob at a time.
    with tempfile.TemporaryFile() as requests:
        for oid in pending:
            requests.write(oid.encode() + b"\n")
        requests.seek(0)
        with subprocess.Popen(["git", "--no-replace-objects", "-C", repo, "cat-file", "--batch"],
                              stdin=requests, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
            output = subprocess.check_output(["node", HISTORY_SCANNER], stdin=proc.stdout,
                                             stderr=subprocess.DEVNULL)
            if proc.wait():
                raise ValueError("incomplete traversal")
    results = {}
    for oid, line in zip(pending, output.decode("ascii").splitlines(), strict=True):
        found, verdict = line.split()
        if found != oid or verdict not in ("CLEAN", "BLOCKED", "UNSUPPORTED"):
            raise ValueError("unexpected historical verdict")
        results[oid] = verdict
    return results


def scanner_revision():
    implementation = SCANNER.parent / "devices" / "zenny" / "Sensitive.cjs"
    return digest(b"history-v1:" + b"\0".join(path.read_bytes() for path in
                                             (SCANNER, HISTORY_SCANNER, implementation)))


def history(repo, pin, cache):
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
    hits = len(blobs)
    if hits != len(aliases):
        blobs.update(historical_content(repo, sorted(aliases.keys() - blobs.keys())))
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
    for oid, paths in aliases.items():
        flags = {labels[path] for path in paths} | {blobs[oid]}
        verdict = "BLOCKED" if "BLOCKED" in flags else "UNSUPPORTED" if "UNSUPPORTED" in flags else "CLEAN"
        counts["current" if oid in current else "history_only"][verdict] += 1
    cache.clear()
    cache.update(kind="history-cache", scanner=revision, blobs=blobs, names=labels)
    return dict(commit=pin, scanner=revision, unique_blobs=len(blobs), reused=hits, verdicts=counts,
                shallow=git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true")


def preview(repo, pin, selected):
    rows = source(repo, pin)
    entries = {name: (mode, obj) for name, mode, _, obj in rows}
    names = {safe_member(name) for name in selected}
    if not selected or len(names) != len(selected) or any(
            parent.as_posix() in names for name in names for parent in Path(name).parents):
        raise ValueError("empty or duplicate")
    files = {}
    for name in sorted(selected):
        mode, obj = entries[name]
        if mode not in ("100644", "100755"):
            raise ValueError("unsupported Git object")
        files[name] = git(repo, "cat-file", "blob", obj)
    check_content(files)
    manifest = {}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            manifest[name] = digest(data)
            member = zipfile.ZipInfo(name)  # fixed epoch, no original host, permissions or author
            member.create_system = 0
            member.external_attr = 32
            archive.writestr(member, data)
    with zipfile.ZipFile(buffer) as archive:
        if archive.comment or archive.namelist() != sorted(selected):
            raise ValueError("unexpected archive entries")
        for item in archive.infolist():
            if item.extra or item.comment or digest(archive.read(item)) != manifest[item.filename]:
                raise ValueError("archive contents changed")
    return dict(commit=pin, selected=len(manifest), excluded=len(rows) - len(manifest),
                archive_sha256=digest(buffer.getvalue()), members=manifest, dry_run=True)


def file_digest(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("expected regular file")
    with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
                          getattr(os, "O_BINARY", 0)), "rb") as handle:
        opened = os.fstat(handle.fileno())
        if not copies.opened_same_file(info, opened):
            raise ValueError("changed input")
        h = hashlib.sha256()
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
        if (copies.file_stamp(opened) != copies.file_stamp(os.fstat(handle.fileno()))
                or copies.file_stamp(info) != copies.file_stamp(path.lstat())):
            raise ValueError("changed input")
        return h.hexdigest()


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


def write_private(path, result, refresh=False):
    # Use an owner-controlled directory outside version control.
    tmp = tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False)
    try:
        with tmp:
            json.dump(result, tmp, sort_keys=True)
        if refresh:
            os.replace(tmp.name, path)
        else:
            os.link(tmp.name, path)  # never replace an unrelated concurrent writer
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def private_output(path):
    in_git = subprocess.run(["git", "-C", path.parent.resolve(), "rev-parse", "--git-dir"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if in_git.returncode == 0 or path.is_symlink():
        raise ValueError("keep private results outside Git")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="cmd", required=True)
    commands.add_parser("decoy-lab")
    cmd = {k: commands.add_parser(k) for k in ("inventory", "history", "preview", "fingerprint", "compare")}
    for name, sub in cmd.items():
        if name != "compare":
            sub.add_argument("repo", type=Path)
            sub.add_argument("pin")
        sub.add_argument("--receipt", type=Path, required=True)
    cmd["history"].add_argument("--cache", type=Path)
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
    private_output(args.receipt)
    old = None
    if args.receipt.exists():
        if args.cmd != "inventory" or not args.github or not args.receipt.is_file():
            raise ValueError("choose a new receipt")
        old = json.loads(args.receipt.read_text())
        if old.get("kind") != "inventory" or old.get("github") != args.github:
            raise ValueError("unrelated receipt")
    if args.cmd == "inventory":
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
        result = history(args.repo, args.pin, cache)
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
    except (ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        sys.exit("Cannot complete asset check. Verify selection, content, source pins and local access.")
