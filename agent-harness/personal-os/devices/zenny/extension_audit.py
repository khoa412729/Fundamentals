"""Summarize only static Chromium manifest declarations at explicit Extensions roots."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from runtime_audit import regular, unique

CAPABILITIES = ("nativeMessaging", "downloads", "proxy", "cookies", "debugger", "management",
                "scripting", "webRequest", "clipboardRead", "clipboardWrite", "tabs", "activeTab")
STORES = {"https://clients2.google.com/service/update2/crx": "chrome",
          "https://edge.microsoft.com/extensionwebstorebase/v1/crx": "edge"}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def strings(obj, key):
    values = obj.get(key, [])
    if not isinstance(values, list) or not all(isinstance(s, str) and s for s in values):
        raise ValueError("unexpected permission list")
    return set(values)


def scope(raw):
    manifest = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(manifest, dict) or manifest.get("manifest_version") not in (2, 3):
        raise ValueError("unsupported schema")
    result = Counter()
    source = manifest.get("update_url")
    if source is not None and not isinstance(source, str):
        raise ValueError("invalid update URL")
    result["update_" + (STORES.get(source, "other") if source else "unspecified")] = 1
    declarations = {}
    for group, prefix in (("required", ""), ("optional", "optional_")):
        permissions = strings(manifest, prefix + "permissions")
        for name in CAPABILITIES:
            if name in permissions:
                result[group + "_" + name] = 1
        # Manifest V2 can mix URL patterns into the API permission list.
        declarations[group] = strings(manifest, prefix + "host_permissions") | {
            v for v in permissions if "://" in v or v == "<all_urls>"}
    declarations["contentScripts"] = set()
    scripts = manifest.get("content_scripts", [])
    if not isinstance(scripts, list):
        raise ValueError("invalid scripts")
    for block in scripts:
        if not isinstance(block, dict) or "matches" not in block:
            raise ValueError("invalid script scope")
        declarations["contentScripts"].update(strings(block, "matches"))
    found = False
    for group, hosts in declarations.items():
        if hosts:
            result[group + "_hosts"] = 1
        if any(p == "<all_urls>" or re.match(r"^(?:\*|[\w+-]+)://\*(?:/|$)", p) for p in hosts):
            result[group + "_allHosts"] = 1
            found = True
        if any(re.match(r"^(?:\*|[\w+-]+)://\*\.", p) for p in hosts):
            result[group + "_subdomains"] = 1
    result["anyAllHosts"] = int(found)
    return result, fingerprint({key: sorted(values) for key, values in declarations.items()})


def manifests(root):
    if root.name.lower() != "extensions":
        raise ValueError("expected Extensions directory")
    regular(root, directory=True)
    for folder in root.iterdir():
        if not re.fullmatch("[a-p]{32}", folder.name):
            continue
        regular(folder, directory=True)
        for version in folder.iterdir():
            if not re.fullmatch(r"\d+(?:\.\d+){0,3}(?:_\d+)?", version.name):
                continue
            regular(version, directory=True)
            yield version / "manifest.json"


def observe(roots):
    counts = Counter()
    raw_hashes, host_hashes = [], []
    failures = 0
    for root in roots:
        try:
            for path in manifests(root):
                try:
                    regular(path)
                    raw = path.read_bytes()
                    rows, host_hash = scope(raw)
                    counts.update(rows)
                    # Include placement only inside the aggregate. Scope swaps between
                    # extensions must remain visible even with identical totals.
                    placement = str(path.parent.parent)
                    raw_hashes.append((placement, hashlib.sha256(raw).hexdigest()))
                    host_hashes.append((placement, host_hash))
                except (OSError, ValueError, RecursionError):
                    failures += 1
        except (OSError, ValueError):
            failures += 1
    state = ("PARTIAL" if raw_hashes else "UNAVAILABLE") if failures else "READ"
    return dict(status=state, roots=len(roots), manifests=len(raw_hashes), errors=failures, counts=counts,
                selection=fingerprint(sorted(map(str, roots))),
                manifestSet=fingerprint(sorted(raw_hashes)), hostSet=fingerprint(sorted(host_hashes)))


def review(selections, baseline=None):
    grouped = {}
    for browser, name in selections:
        grouped.setdefault(browser, set()).add(Path(name))
    report = dict(format=1, activeGrants="UNVERIFIED",
                  browsers={key: observe(roots) for key, roots in grouped.items()})
    if not baseline:
        return report
    report["comparison"] = "UNVERIFIED"
    try:
        name, pin = baseline
        path = Path(name)
        regular(path)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin.lower():
            return report
        prior = json.loads(raw, object_pairs_hook=unique)["extensions"]
        if prior["format"] != report["format"] or prior["browsers"].keys() != grouped.keys():
            return report
        changes = {}
        for browser, now in report["browsers"].items():
            old = prior["browsers"][browser]
            if now["status"] != "READ" or old["status"] != "READ" or old["selection"] != now["selection"]:
                return report
            changes[browser] = {k: now[k] != old[k] for k in ("manifestSet", "hostSet")}
        report["comparison"] = changes
    except (OSError, KeyError, TypeError, ValueError, AttributeError, RecursionError):
        pass
    return report
