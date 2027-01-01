"""Windows integration test. Uses the two trusted WinGet examples in fresh private jobs."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(result, expected):
    assert result["status"] == "VERIFIED" and result["exitCode"] == 0, result
    assert result["verified"] == len(expected)
    files = {f["name"]: f for f in result["files"]}
    assert set(files) == expected
    folder = Path(result["output"])
    assert {p.name for p in folder.iterdir()} == expected
    for name, item in files.items():
        file = folder / name
        assert file.stat().st_size == item["bytes"] and digest(file) == item["sha256"]
        if name.endswith(".png"):
            data = file.read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n"
            assert data[16:24] == (1024).to_bytes(4, "big") * 2
    assert json.loads((folder.parent / "result.json").read_bytes()) == result
    print(json.dumps(result), flush=True)


def main(exe, examples):
    metal, brick = [examples / (n + ".ptex") for n in ("metal_pattern_2", "bricks")]
    def cli(*args, code=0):
        p = subprocess.run([exe, "art", *args], capture_output=True, timeout=330)
        assert p.returncode == code, (p.returncode, p.stdout, p.stderr)
        return json.loads(p.stdout)
    assert cli("doctor")["MATERIAL_MAKER_18"] == "PIN_MATCH"
    bad = cli("material", metal, "0"*64, "godot", "1024", "vulkan", code=1)
    assert bad["status"] == "FAILED" and "pid" not in bad
    result = cli("material", metal, digest(metal), "godot", "1024", "vulkan")
    check(result, {"metal_pattern_2.tres", "metal_pattern_2_normal.png"})

    args = dict(source=str(brick), sha256=digest(brick), target="godot", size="1024", driver="d3d12")
    calls = [
        ("initialize", dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="material-test", version="1"))),
        ("notifications/initialized", {}),
        ("tools/list", {}),
        ("tools/call", dict(name="zenny_art", arguments={})),
        ("tools/call", dict(name="zenny_material_export", arguments=dict(args, driver="bad"))),
        ("tools/call", dict(name="zenny_material_export", arguments=dict(args, sha256="0"*64))),
        ("tools/call", dict(name="zenny_material_export", arguments=args)),
    ]
    requests = [dict(jsonrpc="2.0", id=i, method=m, params=p) for i, (m,p) in enumerate(calls)]
    del requests[1]["id"]
    payload = "".join(json.dumps(q)+"\n" for q in requests).encode()
    out = subprocess.check_output([exe,"mcp"], input=payload, timeout=350)
    replies = {row["id"]:row for row in map(json.loads, out.splitlines())}
    assert "zenny_material_export" in {item["name"] for item in replies[2]["result"]["tools"]}
    assert json.loads(replies[3]["result"]["content"][0]["text"])["MATERIAL_MAKER_18"] == "PIN_MATCH"
    assert replies[4]["error"]["code"] == -32602
    assert replies[5]["result"]["isError"]
    assert not replies[6]["result"]["isError"]
    check(json.loads(replies[6]["result"]["content"][0]["text"]),
          {"bricks.tres", "bricks_albedo.png", "bricks_normal.png", "bricks_orm.png", "bricks_heightmap.png"})


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
