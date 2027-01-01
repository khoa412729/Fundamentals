# Flight, feedback and model review

## Play and revise

Use the Art job backend `GODOT_PROJECT` with [the flight plan](studies/flight.json).
The export is an editable Godot source project. Its small layout image shows target
placement. Check actual movement and collisions in Godot. Copy the project into a
working folder before editing to preserve the original job and hashes.

The source tool also accepts an optional right-facing, transparent PNG strip from
Krita and an optional PCM WAV effect exported from Audacity. Run from this folder.
For example, set `frames` in the settings file to the number of equal-width cells
in the strip. Omit either asset for the built-in vector glider or generated sound.

```powershell
python -B art_play.py game NEW_FOLDER --spec settings.json --sprite strip.png --sound pickup.wav
godot --headless --path NEW_FOLDER --import
godot --path NEW_FOLDER
```

Edit `flight.json` in the generated project. The CLI settings file and the job's
`settings` object take the same fields. A minimal example changes the route,
flight response and sunset.

```json
{"relays":[[460,235],[850,370],[1460,215]],"mines":[[650,300],[1200,210]],"speed":260,"zenith":"251b4c","horizon":"ffbd71"}
```

- Map routes in pixels, x right, y down. Keep targets within reach of the hull
  center (x from 40, y 82–470). Avoid overlapping the spawn at (168,270).
  Give the pilot braking room, approximately speed² / (2 × acceleration).
  Boost multiplies speed by 1.5. Use arrows, Space to boost and R to restart.
- Change `signal`, `danger`, `zenith` and `horizon` with six hex digits. Use
  silhouettes as a second cue. The pale ship should separate from the solar
  disc in motion. Check the route at thumbnail size and on the intended screen.
- Tune `frames` and `fps` for ship animation. Test leading and trailing edges
  against the 15 px collision radius. The sprite is 60 px wide. Tune the hull in
  `flight.tscn` for a substantially different profile.
- `title`, `seed`, `hull`, `acceleration` and `speed` tune the HUD, landscape and
  flight model. In `flight.gd`, adjust velocity lead and dead zone together.
  Watch the next obstacle while turning back. Preserve the stable HUD. Use the
  slowdown before a turn to anticipate it and check tilt, exhaust trail and
  camera settle after the stick returns to center.
- Pair a brief contact flash with a contrasting envelope in the sound. In
  `effect()` adjust chirp sweep, attack or noise decay. Reopen individual WAVs
  in Audacity to trim or shape them. Check simultaneous effects for clipping.
  Retain sound source and clearance with the editable project.
- Reopen `project.godot` in Godot 4.5+ to edit and export. Include `flight.json`
  in the export preset's non-resource filter. Keep the matching Godot export
  templates local. Stop play in the editor or interrupt the command. Reimport
  if generated caches are missing. Use a fresh folder to branch experiments.
  A custom route needs its own playthrough and may be unwinnable.

## Import and inspect a Blender export

Export glTF Binary with embedded buffers and textures. Bake constrained motion
on a duplicate, preserve pivot names and keep the original rig. Inspect the first
pose, contact, follow-through and the seam between loops. Check normals under a
raking light. A bound texture slot alone cannot confirm correct channel packing.

For a Godot import probe, put the GLBs and [check_model.gd](play_study/check_model.gd)
in a fresh Godot project root. Run the probe on the filenames there.

```powershell
godot --headless --path MODEL_FOLDER --import
godot --headless --path MODEL_FOLDER --script check_model.gd -- mechanism.glb surface.glb
```

For the editable web review use a trusted installed Three.js package root
(containing build, examples and LICENSE). This optional source command uses
local ES modules. It accepts self-contained GLBs and supplies no compression
decoders. It does not call npm or fetch a CDN at runtime.

```powershell
python -B art_play.py viewer NEW_VIEW --model mechanism.glb --three PATH_TO_THREE --portable
```

Open the optional `portable.html` snapshot in a browser allowing local documents,
or serve the editable copy temporarily with
`python -m http.server 3000 --bind 127.0.0.1 --directory NEW_VIEW`.
Visit `http://127.0.0.1:3000/` and stop the server with Ctrl+C. Orbit, pick a
mesh, check the wireframe, switch animation clips or pause, then save a
transparent PNG. Framing uses the initial bounds. Zoom out on larger gestures.
Replace `study.glb` and reload the editable copy for a new iteration. Regenerate
the snapshot to include changes. Retain the Three.js notice and separately
check asset rights before sharing.

## Harvest and evidence

PR 270's dock used an analytical impact curve, generated sparks, authored
anchors and one static camera. It did not import a Godot particle system or
Unity package. The new project uses Godot physics, native particle bursts and
a camera following an actual pilot. The table records files reviewed and
decisions. No external scenes, art assets, sound samples or scripts are embedded
in these templates.

| Upstream and revision | Terms and source reviewed | Decision and implementation |
|---|---|---|
| [Phantom Camera](https://github.com/ramokz/phantom-camera/tree/83f3b1a78046) | MIT, phantom_camera_2d.gd and 2D framed follow example | Independent lead, dead zone and frame-rate-aware damping in flight.gd track(). No host add-on. |
| [GDQuest shaders](https://github.com/gdquest-demos/godot-shaders/tree/158a4905165a) | MIT code, CC BY-NC-SA 4.0 art. clouds2D.gdshader | Independent two-rate drifting cloud masks in sky.gdshader, using bands instead of texture assets. |
| [GDQuest VFX](https://github.com/gdquest-demos/godot-visual-effects/tree/647a8f1bcecd) | MIT code, CC BY-NC-SA 4.0 art. shockwave/player_camera.gd and displacement_shader.gdshader | Independent decaying camera impulse and drawn contact rings in flight.gd. Screen displacement retained as reference to preserve readability. |
| [PixelPlanets](https://github.com/Deep-Fold/PixelPlanets/tree/8ec6ee305527) | MIT repository, GasPlanet.gdshader includes separately credited noise | Independent stepped disc and UV quantization in sky.gdshader. No upstream noise functions. |
| [Godot demos](https://github.com/godotengine/godot-demo-projects/tree/64e8cd6dd149) | MIT repository. 2d/platformer player and coin scripts, particles.tscn, physics_tests test_collision_pairs.gd | Native CharacterBody2D, Area2D events and CPU particles in flight.gd. Exercise real collisions in flight_test.gd. No demo assets imported. |
| [Unity Skills](https://github.com/Unity-Technologies/skills/tree/e1193de64328) | Unity Companion License for Unity-dependent projects. craft-game-floors/game-feel reference and sprite-settings.cs | Knowledge only. Check contact recovery and sprite scale with Godot's own APIs. No Unity code, runtime or copied skill text. |
| [sfxr](https://github.com/grimfang4/sfxr/tree/48ce8f1ee395) | MIT, sfxr/source/main.cpp frequency sweep and envelope | Independent chirp, falling oscillator and noise transient in art_play.py effect(). |
| [Godot Sfxr](https://github.com/tomeyro/godot-sfxr/tree/359243b38ed0) | MIT, SfxrGenerator.gd period and envelope parameters | Reference only. Bake reusable WAVs for direct DAW editing without add-on setup. |
| [Three.js](https://github.com/mrdoob/three.js/tree/r188) | MIT, npm three 0.188.0, GLTFLoader, OrbitControls and imported utilities | Direct local dependency for viewer.js. Copy required package modules plus LICENSE into the local project only. |

Run `python -B art_play_test.py` for source generator tests. In a default
generated game after import run
`godot --headless --path NEW_FOLDER --fixed-fps 60 --script flight_test.gd`.
For visual evidence omit `--headless` and append `-- --capture` in a graphical
session. Use a new capture folder or archive the previous five PNGs first.

Cloud Linux verification, separate from Windows deployment:

- Godot 4.5.2 and 4.7.2 completed the default input replay. All five pickups,
  one mine, recoil, both sound triggers, camera lead and two hull points left.
  A separate 4.5.2 loss and R restart test restored three points. 4.7.2 loaded
  a custom 64 px emblem and replacement WAV. A Windows Desktop preset produced a PCK. The Linux 4.7.2 engine passed the replay from that pack. A Windows executable remains untested.
- Reviewed actual launch, pickup, collision, boost and win frames. Repetitive
  cranes initially crowded the targets. Reduced their density and varied the
  cliff faces. Some overlap remains under parallax. The background is stylized
  and non-colliding. The 623-frame software-rendered capture at 960 × 540 took
  123 s including encoding. Its 60 fps timebase is not a hardware benchmark.
- A Godot 4.7.2 import found 168 meshes, six materials and one 5.0625 s
  animation with seven tracks and no missing node targets. A second GLB yielded
  one mesh with 1024 × 512 albedo, normal, roughness and metallic bindings.
- Chromium rendered the same assembly with Three.js r188 at desktop and phone
  dimensions. Picked a piston, inspected its wireframe and exported PNG.
  Tested the single HTML snapshot via an isolated browser response. Direct
  file navigation was disabled by the cloud browser.
