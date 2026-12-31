"""Verify selection on disposable, non-input desktop objects."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    exe, fixture = sys.argv[1:3]

    def run(*args):
        p = subprocess.run([exe, "desktop", *args], timeout=25, stdout=subprocess.PIPE)
        row = json.loads(p.stdout)
        assert p.returncode == 0 and row["status"] == "VERIFIED", row
        evidence = row["evidence"]
        if args[0] == "fonts":
            assert evidence["count"] == len(evidence["fonts"]) >= 2
            assert all(evidence["fonts"])
        elif args[0] == "font":
            assert evidence["after"] == evidence["desired"] and evidence["selectedFont"] == args[1], row
        else:
            assert evidence["before"] != evidence["desired"] == evidence["after"], row
        assert evidence["app"].lower() == ("fixture.exe" if args[0] == "fixture" else "charmap.exe")
        if args[0] != "fonts":
            print(row, flush=True)
        return evidence

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        a, b = [x.result() for x in [pool.submit(run, "fixture", fixture) for _ in range(2)]]
        assert a["desktop"] != b["desktop"] and a["pid"] != b["pid"]
    if "--require-charmap" in sys.argv or (Path(os.environ["SystemRoot"]) / "System32/charmap.exe").exists():
        run("charmap")
        inventory = run("fonts")
        index = 1 if inventory["before"] == 0 else 0
        selected = run("font", inventory["fonts"][index])
        assert selected["after"] == index
        missing = subprocess.run([exe, "desktop", "font", "Zenny-not-an-installed-font-680c0ff2"],
                                 timeout=25, stdout=subprocess.PIPE)
        assert missing.returncode != 0 and json.loads(missing.stdout)["status"] == "FAILED"
    else:
        print("SKIP Character Map absent")


if __name__ == "__main__":
    main()
