# Flight, feedback and model review

## New studies, replay and export

Use `art study harbor` for the 3D Night Ferry puzzle. The equivalent v1
`GODOT_PROJECT` settings can start with
`{"mode":"harbor","levels":[{"name":"First light","route":"RRRUULLL"}]}`.
Each U, D, L or R step visits a fresh dock. The last dock becomes the
lighthouse. Any complete route that ends there wins. Use arrows or WASD,
Z to undo, R to restart, Enter to advance, M to toggle motion and F5 / F9
to save or load. The original plans without mode retain flight gameplay.

After a verified export, use `art produce FILE SHA256` or the Production
dialog with `{"operation":"playtest","job":"JOB_ID","exportPack":true}`.
Use `exportWindows` instead for an executable when matching templates are
installed. Add `"capture":true` on a suitable isolated desktop to save actual
game frames. Review play.json in the new playtest folder. Flight tests
steering and harbor replays the solution for each level. A generated
layout alone does not show gameplay. For the Three.js viewer open
portable.html, choose a camera, drag the time slider and inspect highlights
under different lights. The job thumbnail shows the parent Blender image.

See [1.5 production notes](ART-PLAY-150.md) for test commands and source evidence.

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

## Direct a flight and mix its sound effects

Submit [Signal](studies/signal.json) via the existing `GODOT_PROJECT` job or
generate from source. The game CLI reads either a v1 plan or just its settings.

```powershell
python -B art_play.py game NEW_GAME --spec studies/signal.json
godot --headless --path NEW_GAME --import
godot --headless --path NEW_GAME --fixed-fps 60 --script flight_test.gd -- --signal-test
python -B art_media.py mix studies/flight_mix.json NEW_MIX --inputs NEW_GAME
```

- Arrange `shots` in ascending world x. Each key holds
  `[x, velocity_lead_seconds, magnification, y_bias_pixels]`. Positive y looks
  lower. Smooth interpolation runs both ways. Try opening wide before a branch,
  tightening on the reward and reversing course to check the blind side.
  Keep the HUD fixed. Test at speed because zoom, boost and tracking lag interact.
- Tune `trail_seconds` to leave a short wake through turns. Aim for a clear gap
  between the ship and the last mine. At contact `impact_hold` briefly arrests
  the pilot in physics time while particles and the camera continue. Both
  settings accept zero. The built-in glider has articulated boost fins.
- `impact_tone` and `relay_tone` set starting frequencies in Hz at generation.
  The impact loses high frequencies as the cavity pitch drops. The pickup
  chirps upward. To change the sound later, re-bake in a fresh project and
  copy only the desired WAV into the editable copy.
- [The mix recipe](studies/flight_mix.json) is a separate source CLI input.
  Supply local mono or stereo PCM16 WAV filenames at one sample rate. Timeline
  offsets are in seconds. A negative first offset moves the origin earlier.
  Each cue's increasing `[seconds_from_clip_start, gain_db, pan]` keys interpolate
  in dB and pan, holding the end values. Use pan from −1 left to +1 right.
  Mono uses equal power and stereo uses balance. `fade_in` and `fade_out` apply
  sine ramps in seconds. Two passes measure peaks and attenuate all tracks
  together if the sum or a stem exceeds `ceiling_db` (default −1 dBFS).
- Check `mix.json` for the origin, gain, peak levels and count of pre-attenuation
  over-range samples. These are sample peaks. Assess loudness and transient
  masking by ear. Keep `mix.wav` as a reference. Use the stereo mix as
  `--sound` for a new game or in `art_media.py movie`.

## Edit tracks in Audacity 4.0

After rendering NEW_MIX above, build a self-contained project. Each stereo
stem becomes its own track with an independently movable clip. The writer
subtracts the padding from the aligned WAVs and restores the clip's
sample-aligned start time. The mixdown stays separate to avoid doubling
the sound. Use a new destination on a local NTFS volume for each revision.

```powershell
python -B art_media.py audacity NEW_MIX first.aup4
python -B art_media.py audacity NEW_MIX revised.aup4 --edits studies/flight_edits.json
```

Open the AUP4 in Audacity 4.0.2. For short sounds use Ctrl+F to fit the
timeline, check each track solo, then compare the combination with mix.wav.
Review levels again after changing gain. Use Save As for manual edits. To
hear the revision in Godot, export a PCM WAV from Audacity and use that
file as the source tool's `--sound`.

- Supply one settings object per cue, in order. Use `{}` for unchanged cues.
  Optional fields are `name`, absolute project `offset` (seconds), linear
  `gain` (1 for unity), `pan` (−1 to +1), `mute` (boolean), and `envelope`.
  Each envelope point is `[clip-relative seconds, linear amplitude]`, in
  increasing time order. The Audacity WaveClip envelope range is 1e−7 to 4.
- Original recipe fades, pan and automation are baked into the stems.
  The native track controls and envelope apply on top. New project builds
  start from those stems. Preserve earlier manual changes in their own
  AUP4. The command never rewrites a live editor document.
- The writer uses Python's SQLite support and local hard links for exclusive
  publication. No scripting pipe or editor process is needed to build a
  project. If the host lacks AUP4 support, import NEW_MIX/stems together
  at time zero.

### Audacity format evidence

Reviewed [Audacity 4.0.2](https://github.com/audacity/audacity/tree/7472497768314bcd4c641ef6dc91e366d92b2fcc)
under its GPL license. Under au3/libraries, ProjectFileIO and
ProjectFormatVersion specify schema and version, ProjectSerializer specifies
typed binary XML, SqliteSampleBlock describes waveform summaries, WaveTrack
and Sequence define stereo links and sample extents, and WaveClip and
Envelope describe control points. The independent writer in art_audacity.py
ships no editor source or fixtures. Run `python -B art_audacity_test.py`
for sample, summary, timing, validation and revision checks.

On a disposable Linux profile, the official 4.0.2 AppImage opened both
versions of the Signal mix as two stereo tracks. Its saved revision retained
the three envelope points, second clip's offset of 0.21 seconds and track gains
and pans after muting Signal in the editor. A second open showed the mute
still enabled. Listening quality is unassessed.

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

### Further source review for 1.4

| Upstream at revision above unless linked | Source and decision |
|---|---|
| Phantom Camera | Reviewed phantom_camera_tween_director.gd pair transitions. Implemented spatial key interpolation in flight.gd shot() so retracing the route restores framing. |
| GDQuest VFX | Reviewed trail/trail_2d.gd. Sample by distance and expire by time, clearing at heading reversals to avoid crossing the fuselage. |
| Godot demos | Reviewed audio/rhythm_game/globals/one_euro_filter.gd. Adapted speed-dependent smoothing to glider pitch response in flight.gd. |
| sfxr and Godot Sfxr | Reviewed filter and slide controls. Implemented a decaying one-pole noise filter and frequency sweeps independently in effect(). |
| [Godot 4.5.2](https://github.com/godotengine/godot/tree/4.5.2-stable) | MIT. scene/2d/camera_2d.cpp drag and servers/audio/effects/audio_effect_panner.cpp balance. Applied zoom-aware screen bounds and evaluated stereo pan behavior. |
| [Audacity](https://github.com/audacity/audacity/tree/22b01d1d1cae) | GPL application. Reviewed au3/libraries/au3-mixer/Envelope.cpp and Mix.cpp. Implemented dB key interpolation and aligned PCM stems independently in art_media.py. |
| [FFmpeg n8.0](https://github.com/FFmpeg/FFmpeg/tree/n8.0) | LGPL with optional GPL components. Studied dropout normalization in libavfilter/af_amix.c. Chose shared static attenuation to preserve effect tails as cues end. |

The Signal replay checks tight framing, pilot clearance, reversible cues,
contact hold and wake expiry. The 4.5.2 Linux replay used a 14,553-frame
stereo mix as the pickup. On 4.7.2 the original red collision ring blended
into the coral horizon. A second 768 × 432 capture showed better separation
with a dark rim and segmented highlights. The bright solar disc still competes
with pickups at some camera positions. Audio tests measure levels, alignment
and playback triggers. Audacity editing and listening require separate checks.

Run `python -B art_play_test.py` for source generator tests. In a default
generated game after import run
`godot --headless --path NEW_FOLDER --fixed-fps 60 --script flight_test.gd`.
For visual evidence omit `--headless` and append `-- --capture` in a graphical
session. Use a new capture folder or archive the previous five PNGs first.

Earlier Linux verification covered the following workflows.

- Godot 4.5.2 and 4.7.2 completed the default input replay. All five pickups,
  one mine, recoil, both sound triggers, camera lead and two hull points left.
  A separate 4.5.2 loss and R restart test restored three points. 4.7.2 loaded
  a custom 64 px emblem and replacement WAV. A Windows Desktop preset produced a PCK. The Linux 4.7.2 engine passed the replay from that pack. That run tested the pack using Linux.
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
