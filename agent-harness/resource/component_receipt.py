"""On-demand component and build evidence for a trusted local Git store."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def digest(body):
    return hashlib.sha256(body).hexdigest()


def selected(path):
    return (path.endswith((b"package-lock.json", b".gradle", b".gradle.kts", b".jar",
                           b".aar", b".so", b"gradle-wrapper.properties", b"package.json"))
            or path.startswith(b".github/workflows/") or b"/vendor/" in b"/" + path)


def parse_components(path, data):
    if path.endswith(b"package-lock.json"):
        packages = json.loads(data)["packages"]
        for key, item in packages.items():
            if key:
                name = item.get("name", key.rsplit("node_modules/", 1)[-1])
                version = item.get("version")
                integrity = item.get("integrity", "")
                yield dict(ecosystem="npm", name=name, version=version,
                           integrity=bool(re.fullmatch(r"sha512-[a-zA-Z0-9+/]{86}==", integrity)),
                           installScript=item.get("hasInstallScript") is True,
                           registry=item.get("resolved", "").startswith("https://registry.npmjs.org/"))
    elif path.endswith((b".gradle", b".gradle.kts")):
        for group, version in re.findall(
                r'''(?m)^\s*(?:\w*[iI]mplementation|api|classpath|compileOnly|runtimeOnly)\s*\(?\s*["']([\w.-]+:[\w.-]+):([\w.+-]+)["']''',
                data.decode()):
            yield dict(ecosystem="Maven", name=group, version=version)
    elif path.startswith(b".github/workflows/"):
        for name, version in re.findall(
                r'''(?m)^\s*(?:-\s*)?uses:\s*["']?([\w./-]+)@([\w./-]+)''', data.decode()):
            yield dict(ecosystem="GitHub Actions", name=name, version=version,
                       pinned=bool(re.fullmatch("[a-f0-9]{40}", version)))
        for line in data.decode().splitlines():
            if re.search(r"\bnpm\s+install\b", line):
                for name, version in re.findall(r"\s((?:@[\w.-]+/)?[\w.-]+)@([0-9][\w.-]*)", line):
                    yield dict(ecosystem="npm", name=name, version=version, integrity=False)
    else:
        yield dict(ecosystem="file", name=os.fsdecode(path), version=None)


def components(tree, blob):
    cache = {}
    for path, info in tree.items():
        if not selected(path):
            continue
        mode, _, oid = info.split()
        if mode not in (b"100644", b"100755"):
            raise ValueError("indirect component")
        key = (oid, path) if not path.endswith(b"package-lock.json") else (oid, b"npm")
        if key not in cache:
            body = blob(oid)
            cache[key] = digest(body), list(parse_components(path, body))
        sha, parsed = cache[key]
        for row in parsed:
            yield dict(row, sourceSha256=sha)


def findings(rows, advisories):
    observed = {}
    for row in rows:
        observed.setdefault((row["ecosystem"], row["name"]), set()).add(row["version"])
    matches = set()
    unresolved = set()
    for record in advisories:
        if record.get("withdrawn"):
            continue
        for item in record["affected"]:
            key = (item["package"]["ecosystem"], item["package"]["name"])
            for version in observed.get(key, ()):
                if version and version in item.get("versions", []):
                    matches.add(record["id"])
                elif item.get("ranges") or not item.get("versions") or not version:
                    unresolved.add(record["id"])
    return sorted(matches), sorted(unresolved - matches)


def github_signature(repo, commit):
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*", repo):
        raise ValueError("expected owner/repo")
    try:
        payload = json.loads(subprocess.check_output([
            "gh", "api", "--hostname", "github.com", f"repos/{repo}/commits/{commit}",
            "--jq", "{sha, verified:.commit.verification.verified}"],
            stderr=subprocess.DEVNULL, timeout=30))
        if payload["sha"] == commit:
            return "VERIFIED" if payload["verified"] is True else "UNVERIFIED"
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        pass
    return "UNKNOWN"


def file_digest(path):
    sha = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            sha.update(block)
    return sha.hexdigest()


def trace(commit, built, installed, pid, sha256, signer):
    if not re.fullmatch(r"[1-9][0-9]*", pid) or not re.fullmatch("[a-f0-9]{64}", sha256):
        raise ValueError("invalid trace")
    if signer:
        key_file, key_sha, signature = signer
        key = Path(key_file).read_bytes()
        if digest(key) != key_sha:
            return "CONFLICT"
        with tempfile.TemporaryDirectory() as private:
            pinned = Path(private) / "publisher.pem"
            pinned.write_bytes(key)
            # The detached signature binds both source and artifact, independently of installation.
            result = subprocess.run(["openssl", "dgst", "-sha256", "-verify", pinned,
                                     "-signature", signature],
                                    input=f"{commit} {sha256}\n".encode(), capture_output=True)
            if result.returncode:
                return "CONFLICT"
    live = Path(f"/proc/{pid}/exe")
    if Path(installed).is_symlink() or not live.samefile(installed):
        return "CONFLICT"
    if any(file_digest(file) != sha256 for file in (built, installed, live)):
        return "CONFLICT"
    return "MATCH" if live.samefile(installed) else "CONFLICT"


def inventory(snapshot, blob, args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("--base")
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--github", metavar="OWNER/REPO")
    parser.add_argument("--advisories", type=Path)
    parser.add_argument("--trace", nargs=4, metavar=("BUILT", "INSTALLED", "PID", "SHA256"))
    parser.add_argument("--signer", nargs=3, metavar=("PUBLIC_KEY", "KEY_SHA256", "SIGNATURE"))
    options = parser.parse_args(args)
    tree = snapshot(options.commit)
    rows = list(components(tree, blob))
    report = dict(commit=options.commit, inputs=sum(map(selected, tree)),
                  records=Counter(row["ecosystem"] for row in rows),
                  mutableActions=sum(row.get("pinned") is False for row in rows),
                  missingIntegrity=sum(row.get("integrity") is False for row in rows),
                  nonRegistry=sum(row.get("registry") is False for row in rows),
                  installScripts=sum(bool(row.get("installScript")) for row in rows),
                  advisories="UNKNOWN", publisher="UNKNOWN", commitSignature="UNKNOWN",
                  trace="UNKNOWN", transitiveCoverage="PARTIAL")
    if options.base:
        base = snapshot(options.base)
        report.update(base=options.base, changedInputs=sum(selected(path) and base.get(path) != tree.get(path)
                                                        for path in base.keys() | tree.keys()))
    if options.github:
        report["commitSignature"] = github_signature(options.github, options.commit)
    if options.advisories:
        raw = options.advisories.read_bytes()
        matched, unknown = findings(rows, json.loads(raw))
        report["advisories"] = dict(feedSha256=digest(raw), matched=len(matched), unresolved=len(unknown))
        if options.details:
            report["advisories"].update(ids=matched, unresolvedIds=unknown)
    if options.details:
        report["components"] = rows
    if options.signer and not options.trace:
        raise ValueError("missing trace")
    if options.trace:
        report["trace"] = trace(options.commit, *options.trace, options.signer)
        if options.signer and report["trace"] == "MATCH":
            report["publisher"] = "PINNED_KEY"
    return report
