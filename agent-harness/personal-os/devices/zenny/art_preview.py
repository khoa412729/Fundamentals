"""Replay a generated Godot job using a trusted executable and current templates.

For the installed worker the host passes verified template text in expected.
The source command reads its own distribution. Never execute an edited project.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

PRESET = '''[preset.0]
name="Windows Desktop"
platform="Windows Desktop"
runnable=true
export_filter="all_resources"
include_filter="flight.json"
exclude_filter=""
script_export_mode=0

[preset.0.options]
binary_format/architecture="x86_64"
binary_format/embed_pck=false
application/modify_resources=false
'''


def preview(godot, job, out, capture=False, export_pack=False, export_windows=False, expected=None):
    godot, job, out = map(Path, (godot, job, out))
    if not godot.is_absolute() or not godot.is_file():
        raise ValueError("Provide the trusted absolute Godot executable path")
    receipt = json.loads((job / "done.json").read_bytes())
    if (receipt["backend"] != "GODOT_PROJECT" or receipt["status"] != "EXPORTED"
            or receipt["job"] != job.name or
            hashlib.sha256((job / "plan.json").read_bytes()).hexdigest() != receipt["plan"]):
        raise ValueError("Expected a completed Godot project with a matching plan")
    files = receipt["files"]
    harbor = "harbor.gd" in files
    code = {"project.godot"}
    code.update(("harbor.gd", "harbor.tscn", "harbor_test.gd") if harbor else
                ("flight.gd", "flight.tscn", "flight_test.gd", "sky.gdshader"))
    required = code | {"flight.json", "impact.wav", "relay.wav"}
    if not harbor and "ship.png" in files:
        required.add("ship.png")
    if set(files) != required:
        raise ValueError("Unexpected Godot project manifest")
    if expected is None:
        source = Path(__file__).resolve().parent / "play_study"
        expected = {k: (source / k).read_text(encoding="utf-8-sig") for k in code}
        if harbor:
            expected["project.godot"] = expected["project.godot"].replace(
                "Cinder Reef", "Night Ferry").replace("flight.tscn", "harbor.tscn")
    out = out.absolute()
    out.mkdir(parents=True)
    work = out / "project"
    work.mkdir()
    for key in required:
        raw = (job / "project" / key).read_bytes()
        if hashlib.sha256(raw).hexdigest() != files[key]:
            raise ValueError(f"Job dependency changed: {key}")
        if key in code:
            if raw.decode("utf-8-sig").replace("\r\n", "\n") != expected[key].replace("\r\n", "\n"):
                raise ValueError(f"Reconcile template before replay: {key}")
            raw = expected[key].encode("utf-8")
        with (work / key).open("xb") as target:
            target.write(raw)
    report = dict(job=job.name, plan=receipt["plan"], output=str(out),
                  test="harbor-all-levels" if harbor else "flight-steering", files={})

    def run(label, *args, marker=""):
        cmd = [str(godot), "--path", str(work), "--audio-driver", "Dummy", *args]
        proc = subprocess.run(cmd, cwd=out, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
        with (out / (label + ".log")).open("xb") as log:
            log.write(proc.stdout)
        output = proc.stdout.decode("utf-8", errors="replace")
        if proc.returncode or "ERROR:" in output or marker not in output:
            raise RuntimeError(f"Check {label}.log in {out}")
        return output

    def artifact(name):
        path = out / name
        if not path.stat().st_size:
            raise ValueError(f"Empty {name}")
        with path.open("rb") as f:
            report["files"][name] = hashlib.file_digest(f, "sha256").hexdigest()

    imported = run("import", "--headless", "--import")
    report["engine"] = next((line for line in imported.splitlines() if "Godot Engine" in line), "")
    script = "res://harbor_test.gd" if harbor else "res://flight_test.gd"
    marker = "Harbor passed" if harbor else "Pilot passed"
    replay = ["--fixed-fps", "60", "--script", script, "--", "--preview"]
    if export_pack or export_windows:
        (work / "export_presets.cfg").write_text(PRESET, encoding="utf-8")
        if export_windows:
            run("export", "--headless", "--export-release", "Windows Desktop", str(out / "ferry.exe"))
            artifact("ferry.exe")
        else:
            run("export", "--headless", "--export-pack", "Windows Desktop", str(out / "ferry.pck"))
        artifact("ferry.pck")
        run("pack", "--headless", "--main-pack", str(out / "ferry.pck"), *replay, marker=marker)
        report["packReplay"] = True
    if capture:
        run("capture", "--position", "-32000,-32000", *replay, "--capture", marker=marker)
        if harbor:
            stages = json.loads((work / "flight.json").read_bytes())["levels"]
            frames = ["embark"] + [f"{p}-{i}" for i in range(len(stages)) for p in ("crossing", "port")]
        else:
            frames = ["launch", "pilot"]
        for name in frames:
            filename = name + ".png"
            (work / filename).rename(out / filename)
            artifact(filename)
        report.update(preview=frames[1] + ".png", previewKind="godot-gameplay")
    else:
        run("replay", "--headless", *replay, marker=marker)
    with (out / "play.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("godot", "job", "out"):
        parser.add_argument(field, type=Path)
    for option in ("--capture", "--export-pack", "--export-windows"):
        parser.add_argument(option, action="store_true")
    print(json.dumps(preview(**vars(parser.parse_args()))))
