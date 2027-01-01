"""Generate local, editable Godot flight and traversal projects and Three.js GLB viewers."""
import argparse
import base64
import html
import json
import math
from pathlib import Path
import random
import shutil
import struct
import wave


TEMPLATES = Path(__file__).resolve().parent / "play_study"
GAME_FILES = ("project.godot", "flight.tscn", "flight.gd", "sky.gdshader", "flight_test.gd")
HARBOR_FILES = ("project.godot", "harbor.tscn", "harbor.gd", "harbor_test.gd")
STEPS = dict(U=(0, -1), D=(0, 1), L=(-1, 0), R=(1, 0))
HARBOR = dict(mode="harbor", title="NIGHT FERRY", signal="ffbf5d", danger="ff7044",
              zenith="142540", horizon="25798c", impact_tone=100, relay_tone=370,
              motion=True, levels=[{"name": "Wake", "route": "RRDRRU"}])
DEFAULTS = dict(
    title="CINDER REEF",
    relays=[[425, 253], [826, 376], [1224, 164], [1600, 355], [1980, 200]],
    mines=[[600, 332], [882, 170], [1070, 297], [1360, 206], [1680, 234], [1885, 370]],
    speed=285, acceleration=970, hull=3, seed=5812, frames=1, fps=8,
    shots=[], trail_seconds=.32, impact_hold=.045, impact_tone=125, relay_tone=440,
    signal="63ffe7", danger="ff564b", zenith="24204c", horizon="ffb069",
)


def route_cells(route):
    """Each level carries a linear-time proof, avoiding exhaustive path search."""
    if not isinstance(route, str) or not route:
        raise ValueError("A harbor route needs one or more orthogonal moves")
    cells = {(0, 0): 0}
    x = y = 0
    for i, direction in enumerate(route, 1):
        if direction not in STEPS:
            raise ValueError(f"Move {i} must be U, D, L or R")
        dx, dy = STEPS[direction]
        x, y = x + dx, y + dy
        if (x, y) in cells:
            raise ValueError(f"Move {i} reuses dock {cells[x, y]} at ({x}, {y})")
        cells[x, y] = i
    return cells


def check_route(data):
    # Match flight.gd::_physics_process, place() and the circular ship in flight.tscn.
    right = max(0, *(x for x, y in data["relays"] + data["mines"])) + 130
    for i, (x, y) in enumerate(data["relays"]):
        cx = min(right, max(40, x))
        cy = min(470, max(82, y))
        # Require actual overlap, since exact tangency depends on solver tolerances.
        if math.hypot(cx - x, cy - y) >= 15 + 21:
            raise ValueError(f"relays[{i}] ({x}, {y}) out of reach: move toward ({cx}, {cy}), "
                             "ship and relay centers must approach within 36 px")
        # A mine with a two-pixel larger hit radius can engulf the entire pickup.
        covering = sum(math.hypot(mx - x, my - y) <= 2 for mx, my in data["mines"])
        if covering >= data["hull"]:
            raise ValueError(f"relays[{i}] inside {covering} lethal mine(s): separate the zones")
    spawn = sum(math.hypot(mx - 168, my - 270) < 15 + 23 for mx, my in data["mines"])
    if spawn >= data["hull"]:
        raise ValueError(f"Ship spawns inside {spawn} lethal mine(s): clear (168, 270)")


def settings(overrides):
    if not isinstance(overrides, dict):
        raise ValueError("Expected game settings")
    harbor = overrides.get("mode") == "harbor"
    template = HARBOR if harbor else DEFAULTS
    if set(overrides) - template.keys():
        raise ValueError("Unknown game settings")
    data = {**template, **overrides}
    if not isinstance(data["title"], str) or not data["title"].strip():
        raise ValueError("Missing title")
    for field in ("signal", "danger", "zenith", "horizon"):
        value = data[field]
        if not isinstance(value, str) or len(value) != 6 or any(
                c not in "0123456789abcdefABCDEF" for c in value):
            raise ValueError(field)
    for field in ("impact_tone", "relay_tone"):
        if type(data[field]) not in (float, int) or not 0 < data[field] < math.inf:
            raise ValueError(field)
    if data["impact_tone"] >= 22050 or data["relay_tone"] + 2400 >= 22050:
        raise ValueError("Sweep crosses Nyquist at 44100 Hz")
    if harbor:
        if type(data["motion"]) is not bool or not isinstance(data["levels"], list) or not data["levels"]:
            raise ValueError("Expected motion boolean and nonempty levels")
        for level in data["levels"]:
            if (not isinstance(level, dict) or set(level) != {"name", "route"}
                    or not isinstance(level["name"], str) or not level["name"].strip()):
                raise ValueError("Each level needs a name and route")
            route_cells(level["route"])
        return data
    for field in ("seed", "hull", "frames"):
        if type(data[field]) is not int or (field != "seed" and data[field] <= 0):
            raise ValueError(field)
    for field in ("trail_seconds", "impact_hold"):
        if type(data[field]) not in (float, int) or not 0 <= data[field] < math.inf:
            raise ValueError(field)
    if not isinstance(data["shots"], list):
        raise ValueError("shots")
    previous = -math.inf
    for shot in data["shots"]:
        # World x, velocity lead in seconds, magnification and vertical framing bias.
        if (not isinstance(shot, list) or len(shot) != 4 or not all(
                type(n) in (int, float) and math.isfinite(n) for n in shot)
                or shot[0] <= previous or shot[2] <= 0):
            raise ValueError("shots")
        previous = shot[0]
    for field in ("speed", "acceleration", "fps"):
        if type(data[field]) not in (float, int) or not 0 < data[field] < math.inf:
            raise ValueError(field)
    for field in ("relays", "mines"):
        if not isinstance(data[field], list) or (field == "relays" and not data[field]):
            raise ValueError(field)
        for pair in data[field]:
            if (not isinstance(pair, list) or len(pair) != 2 or
                    not all(type(n) in (int, float) and math.isfinite(n) for n in pair)):
                raise ValueError(field)
    check_route(data)
    return data


def effect(path, impact, tone=None):
    """Dry, nonmusical pickup chirp or impact noise. Keep tails short for layering."""
    rng = random.Random(208)
    rate = 44100
    if tone is None:
        tone = 125 if impact else 440
    filtered = 0.
    frames = bytearray()
    duration = 0.32 if impact else 0.22
    for n in range(round(duration * rate)):
        t = n / rate
        u = t / duration
        envelope = min(1, 600 * t) * (1 - u)**3
        if impact:
            # Initial crack loses treble while the cavity rings at a falling pitch.
            pole = math.exp(-math.tau * (280 + 9300 * (1-u)**7) / rate)
            filtered += (1 - pole) * (rng.uniform(-1, 1) - filtered)
            sample = .55 * math.sin(math.tau * t * tone * (1 - .48 * u)) + .42 * filtered
        else:
            sample = 0.48 * math.sin(math.tau * t * (tone + 1200 * u))
        frames.extend(struct.pack("<h", round(24000 * sample * envelope)))
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", ""))
        output.writeframes(frames)


def game(out, spec=None, sprite=None, sound=None):
    data = settings({} if spec is None else spec)
    harbor = data.get("mode") == "harbor"
    if harbor and sprite is not None:
        raise ValueError("A PNG strip is for flight mode. Harbor uses a 3D boat.")
    if sprite is not None:
        with Path(sprite).open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError("Expected PNG sprite sheet")
            stream.seek(16)
            if struct.unpack(">I", stream.read(4))[0] % data["frames"]:
                raise ValueError("Sprite width must be divisible by frames")
    if sound is not None:
        with wave.open(str(sound), "rb") as stream:
            if not stream.getnframes() or stream.getnchannels() not in (1, 2):
                raise ValueError("Expected mono or stereo PCM WAV")
    out = Path(out)
    out.mkdir(parents=True)
    for name in HARBOR_FILES if harbor else GAME_FILES:
        if harbor and name == "project.godot":
            project = (TEMPLATES / name).read_text(encoding="utf-8-sig")
            project = project.replace("Cinder Reef", "Night Ferry").replace("flight.tscn", "harbor.tscn")
            (out / name).write_text(project, encoding="utf-8")
        else:
            shutil.copyfile(TEMPLATES / name, out / name)
    (out / "flight.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    if sprite is not None:
        shutil.copyfile(sprite, out / "ship.png")
    if sound is not None:
        shutil.copyfile(sound, out / "relay.wav")
    else:
        effect(out / "relay.wav", False, data["relay_tone"])
    effect(out / "impact.wav", True, data["impact_tone"])
    return out / "project.godot"


def check_glb(model):
    with model.open("rb") as stream:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", stream.read(20))
        if ((magic, version, length, kind) != (b"glTF", 2, model.stat().st_size, b"JSON")
                or size > length - 20):
            raise ValueError("Expected GLB 2")
        data = json.loads(stream.read(size))
    unavailable = {"KHR_draco_mesh_compression", "EXT_meshopt_compression",
                   "KHR_meshopt_compression", "KHR_texture_basisu"} & set(data.get("extensionsRequired", []))
    if unavailable:
        raise ValueError(f"Required decoder unavailable offline: {sorted(unavailable)}. "
                         "Export an uncompressed GLB with embedded PNG or JPEG textures.")
    for field in ("buffers", "images"):
        if any("uri" in item and not item["uri"].startswith("data:") for item in data.get(field, [])):
            raise ValueError("Embed all GLB resources")


def portable_viewer(out, files):
    """Single HTML snapshot of the editable project. Keep the Three.js license inside."""
    def encoded(raw):
        return base64.b64encode(raw).decode("ascii")

    imports = {}
    for name in files:
        if not name.endswith(".js"):
            continue
        module = (out / "three" / name).read_text(encoding="utf-8")
        # Relative specifiers do not resolve from data URLs.
        module = module.replace("from './three.core.js'", "from 'three/core'")
        module = module.replace("from '../utils/", "from 'three/addons/utils/")
        key = {"build/three.module.js": "three", "build/three.core.js": "three/core"}.get(
            name, name.replace("examples/jsm/", "three/addons/"))
        imports[key] = "data:text/javascript;base64," + encoded(module.encode())
    page = (out / "index.html").read_text(encoding="utf-8")
    page = page.replace("script-src 'self'", "script-src data:")
    start = page.index(">", page.index('<script type="importmap"')) + 1
    page = page[:start] + json.dumps({"imports": imports}) + page[page.index("</script>", start):]
    notice = html.escape((out / "three/LICENSE").read_text(encoding="utf-8"))
    code = (out / "viewer.js").read_text(encoding="utf-8")
    data = encoded((out / "study.glb").read_bytes())
    code = code.replace("./study.glb", "data:model/gltf-binary;base64," + data)
    page = page.replace('<script type="module" src="./viewer.js"></script>',
                        '<pre hidden>' + notice + '</pre><script type="module">' + code + '</script>')
    path = out / "portable.html"
    path.write_text(page, encoding="utf-8")
    return path


def viewer(out, model, three, portable=False):
    """Use a local trusted three package, including its MIT notice."""
    out, model, three = map(Path, (out, model, three))
    check_glb(model)
    files = ["LICENSE", "build/three.module.js", "examples/jsm/controls/OrbitControls.js",
             "examples/jsm/loaders/GLTFLoader.js", "examples/jsm/utils/BufferGeometryUtils.js"]
    for optional in ("build/three.core.js", "examples/jsm/utils/SkeletonUtils.js"):
        if (three / optional).is_file():
            files.append(optional)
    for name in files:
        if not (three / name).is_file():
            raise FileNotFoundError(three / name)
    out.mkdir(parents=True)
    for name in files:
        target = out / "three" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(three / name, target)
    for name in ("index.html", "viewer.js"):
        shutil.copyfile(TEMPLATES / name, out / name)
    shutil.copyfile(model, out / "study.glb")
    return portable_viewer(out, files) if portable else out / "index.html"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    flight = actions.add_parser("game")
    orbit = actions.add_parser("viewer")
    for command in (flight, orbit):
        command.add_argument("out", type=Path)
    for field in ("--spec", "--sprite", "--sound"):
        flight.add_argument(field, type=Path)
    for field in ("--model", "--three"):
        orbit.add_argument(field, type=Path, required=True)
    orbit.add_argument("--portable", action="store_true", help="Also write a self-contained HTML snapshot")
    args = parser.parse_args()
    if args.action == "game":
        source = json.loads(args.spec.read_text(encoding="utf-8-sig")) if args.spec else {}
        if isinstance(source, dict) and source.get("backend") == "GODOT_PROJECT":
            if set(source) != {"version", "backend", "settings"} or source["version"] != 1:
                raise ValueError("Expected a v1 Godot plan")
            source = source["settings"]
        print(game(args.out, source, args.sprite, args.sound))
    else:
        print(viewer(args.out, args.model, args.three, args.portable))
