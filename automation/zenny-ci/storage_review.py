"""Read-only Windows fixed-drive capacity report. No cleanup actions."""
import argparse
import ctypes
import hashlib
import json
import os
import shutil
import string
from pathlib import Path

GIB = 1024 ** 3


def classify(total, free):
    if not isinstance(total, int) or not isinstance(free, int):
        return "UNKNOWN"
    if total <= 0 or not 0 <= free <= total:
        return "UNKNOWN"
    if free * 100 < total * 10 or free < 10 * GIB:
        return "CRITICAL_REVIEW"
    if free * 100 < total * 20 or free < 20 * GIB:
        return "REVIEW"
    return "ROUTINE"


def report(drives, usage=shutil.disk_usage):
    results = []
    for drive in drives:
        try:
            total, _, free = usage(drive)
            state = classify(total, free)
            results.append({
                "drive": drive, "free_gib": round(free / GIB, 2)
                if state != "UNKNOWN" else None,
                "free_pct": round(100 * free / total, 2)
                if state != "UNKNOWN" else None,
                "review": state,
            })
        except OSError:
            results.append({"drive": drive, "free_gib": None,
                            "free_pct": None, "review": "UNKNOWN"})
    return results


def fixed_drives():
    if os.name != "nt":
        raise RuntimeError("Windows host required")
    get_type = ctypes.windll.kernel32.GetDriveTypeW
    get_type.argtypes = [ctypes.c_wchar_p]
    get_type.restype = ctypes.c_uint
    # DRIVE_FIXED = 3; exclude network, optical and removable volumes.
    return [letter + ":\\" for letter in string.ascii_uppercase
            if get_type(letter + ":\\") == 3]


def self_test():
    cases = [
        (100*GIB, 5*GIB, "CRITICAL_REVIEW"),
        (100*GIB, 15*GIB, "REVIEW"),
        (100*GIB, 30*GIB, "ROUTINE"),
        (0, 0, "UNKNOWN"),
        (100*GIB, -1, "UNKNOWN"),
        (100*GIB, 101*GIB, "UNKNOWN"),
        (50*GIB, 10*GIB, "REVIEW"),
        (200*GIB, 40*GIB, "ROUTINE"),
        (1000*GIB, 20*GIB, "CRITICAL_REVIEW"),
        (None, 0, "UNKNOWN"),
    ]
    for total, free, expected in cases:
        if classify(total, free) != expected:
            raise AssertionError((total, free, expected))
    def fake_usage(drive):
        if drive == "bad":
            raise OSError("fixture")
        return (100*GIB, 70*GIB, 30*GIB)
    got = report(["good", "bad"], fake_usage)
    if got[0]["review"] != "ROUTINE" or got[0]["free_pct"] != 30:
        raise AssertionError("report fixture")
    if got[1]["review"] != "UNKNOWN" or got[1]["free_pct"] is not None:
        raise AssertionError("failure fixture")
    return {"passed": len(cases) + 2, "total": len(cases) + 2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if args.self_test:
        result = self_test()
    else:
        drives = fixed_drives()
        if not drives:
            raise RuntimeError("No fixed local drives returned")
        result = {"drives": report(drives),
                  "action": "Report only; no cleanup authorization"}
    result["source_sha256"] = digest
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
