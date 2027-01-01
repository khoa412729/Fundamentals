"""Copy and audit old checkpoint evidence offline, never put it in a live queue.

Pass the original session directory and a fresh history destination. Use
--inspect alone on the archive after migration. Reports omit job identifiers,
paths, payloads, and document text. Keep the archive private on the device.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile


def require(condition):
    if not condition:
        raise ValueError("Check source records and destination")


def regular(path, directory=False):
    entry = path.lstat()
    require((stat.S_ISDIR if directory else stat.S_ISREG)(entry.st_mode))
    require(not getattr(entry, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def read(path):
    regular(path.parent, True)
    regular(path)
    raw = path.read_bytes()
    return json.loads(raw, object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()


def scan(source, dest=None, archived=False):
    regular(source, True)
    states = Counter()
    pins = {}
    count = 0

    def record(path, expected=None):
        key = path.relative_to(source).as_posix()
        obj, digest = read(path)
        require(type(obj) is dict and (expected is None or expected == digest))
        if key not in pins and dest is not None:
            out = dest / key
            out.parent.mkdir(exist_ok=True)
            with path.open('rb') as a, out.open('xb') as b:
                shutil.copyfileobj(a, b)
        pins[key] = digest
        return obj

    for folder in sorted(source.iterdir()):
        if not folder.name.startswith("workflow-"):
            continue
        regular(folder, True)
        require(re.fullmatch(r'workflow-[0-9a-f]{32}', folder.name))
        state = record(folder / "state.json")
        if state.get("controller") is not None:
            require(state["controller"] == "v37-restricted" and type(state["recipe_sha256"]) is str)
            record(folder / "recipe.json", state["recipe_sha256"])
        stages = state["stages"]
        require(type(stages) is list)
        verified = True
        for stage in stages:
            key = stage["job_id"]
            require(re.fullmatch("[a-f0-9]{32}", key))
            # Derive the path from a validated ID. Never follow stored paths.
            path = source / ("apps-job-" + key) / "dispatch-isolated-receipt.json"
            require(type(stage["receipt_sha256"]) is str)
            record(path, stage["receipt_sha256"])
            verified &= stage["status"] == "VERIFIED"
            count += 1
        status = state["status"]
        if status == "COMPLETE" and stages and verified:
            states["recordedComplete"] += 1
        elif status == "PLAN_REQUIRED" and not stages:
            states["noRecordedStage"] += 1
        else:
            states["uncertainNoReplay"] += 1
    require(states)
    if archived:
        index, _ = read(source / 'inventory.json')
        require(pins == index)
    return pins, dict(workflows=sum(states.values()), states=dict(states), matchedStageReceipts=count)


def archive(source, target):
    regular(target.parent, True)
    require(source.resolve() != target.resolve() and source.resolve() not in target.resolve().parents)
    if os.path.lexists(target):
        old = scan(target, archived=True)
        require(old == scan(source))
        return old[1]
    stage = Path(tempfile.mkdtemp(dir=target.parent, prefix=".checkpoint-"))
    try:
        index, result = scan(source, stage)
        (stage / 'inventory.json').write_text(json.dumps(index, sort_keys=True), encoding='utf-8')
        require(scan(stage, archived=True) == scan(source) == (index, result))
        require(not os.path.lexists(target))
        stage.rename(target)
        return result
    finally:
        if stage.exists():
            shutil.rmtree(stage)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument('--from-session', type=Path)
    options.add_argument('--inspect', action='store_true')
    args = parser.parse_args()
    try:
        report = (scan(args.archive, archived=True)[1] if args.inspect
                  else archive(args.from_session, args.archive))
    except (OSError, KeyError, ValueError, TypeError, AttributeError, RecursionError):
        print(json.dumps(dict(status="UNVERIFIED")))
        raise SystemExit(1)
    print(json.dumps(dict(status="ARCHIVE_VERIFIED", **report)))
