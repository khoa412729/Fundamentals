# Godot and Three.js production notes for 1.5

## Design, test and revise a route

The [flight workflow](ART-PLAY.md) still accepts the original v1 plans. Generation now
projects each relay onto the ship's accessible rectangle. The distance must be under
36 pixels for the 15 px ship and 21 px relay to overlap. For a relay at (600,700),
move toward (600,470). Exact tangency has no overlap margin. Also check the spawn
and pickups for a lethal number of overlapping mines. These checks cannot prove
every flight winnable. Mines elsewhere, reaction time, high speeds and camera
cuts still matter. Test a path with the actual acceleration and braking distance.

For a different mechanic, load [Night Ferry](studies/harbor.json) as a
`GODOT_PROJECT` plan. Or generate the same project directly.

```powershell
python -B art_play.py game NEW_CHART --spec studies/harbor.json
godot --headless --path NEW_CHART --import
godot --path NEW_CHART
godot --headless --path NEW_CHART --fixed-fps 60 --script harbor_test.gd
```

* Design a level by tracing a solution from the starting dock. Each letter U,D,L,R
  adds a neighboring dock. The last becomes the lighthouse. Revisiting a square
  fails before generation. This construction proves one walk exists in linear time.
  Play accepts any path which visits every dock exactly once and finishes at the light.
  Create decisions by wrapping the walk near itself. Leave the first board easy
  enough to read the chart. Play again in reverse to look for unintended shortcuts.
* WASD or arrows sail. Z undoes a step, R restarts the chart, Enter advances after
  reaching the light, M toggles movement effects. F5 saves in Godot user data
  under the settings digest. F9 checks the saved moves before restoring.
  The no-timer puzzle pairs changing shapes with color. There is no full screen-reader
  navigation, touch control, or randomized difficulty generator.
* Edit the levels, title, palette, motion and effect tones in the original plan.
  The generated settings file keeps the existing name `flight.json` in either mode.
  A custom pickup WAV is possible via the source generator. The 3D boat cannot
  take a 2D sprite strip. Its dock occupancy and collision logic use the chart grid.
  Change the mesh construction and illumination in `harbor.gd` and the camera,
  environment and light nodes in `harbor.tscn` on a working copy.
* To capture real frames on a separate graphics display, drop `--headless` from the
  test command and append `-- --capture`. The replay uses actual keyboard events,
  tests invalid saved input, undo, restart and all supplied solution paths.
  Rehearse an incorrect choice too. Check the boat, warning, tower and remaining
  options at actual size. The generated level-layout PNG alone cannot verify play.

## Rehearse and export a completed job

```powershell
python -I -B -S art_preview.py ABSOLUTE_GODOT_EXE JOB_FOLDER NEW_OUTPUT --export-pack
```

The standalone entry takes a trusted Godot executable and a completed job.
It checks the plan, receipt, exact file list, digests and current distribution
templates, then imports a fresh copy. Earlier or edited scripts require separate
review. The Windows Desktop preset includes the route JSON. The exported PCK runs
again with the chosen Godot executable. Use `--export-windows` instead to build
an executable plus PCK with matching Windows export templates installed.
An executable still needs testing on Windows. The flight smoke test steers for
30 physics ticks. For a full run of the original chart use the older flight test
without `--preview`. A custom flight needs its own route.

Add `--capture` for actual offscreen game frames on an available graphical session.
Window placement alone cannot guarantee foreground isolation. The report
`play.json` identifies the test, artifacts and hashes. Preserve the original
job. Check the step log before retrying and select a new output directory.

## Review a self-contained GLB

Generate the [portable viewer](ART-PLAY.md#import-and-inspect-a-blender-export).
Inspect the camera presets, try raking light to find surface discontinuities, and
scrub to an exact contact pose. Select a mesh or material and adjust roughness.
The adjustment affects that material everywhere in the review session. Restore
returns the original factors. Neither lighting nor roughness changes overwrite
the GLB. The readout shows draw calls and rendered triangles, plus recent
frame rate during playback. Wireframe can show zero filled triangles.

Required Draco, meshopt and Basis textures need separate compatible decoders.
Export an uncompressed, embedded GLB for this offline viewer. No decoder is fetched.
The optional source test needs local Playwright and Chromium. Supply the SHA256
of the trusted generated snapshot from the receipt. Omit seconds for a static GLB.

```powershell
python -B art_viewer_test.py PORTABLE_HTML SHA256 NEW_OUTPUT --browser CHROMIUM_EXE --seconds 1.1
```

The browser receives the exact snapshot as an intercepted document with external
resource requests blocked. Review the actual desktop and phone PNGs in NEW_OUTPUT.
The job thumbnail remains a parent render. This test has its own evidence.

## Source review and disposition

These are selective file inspections at the pinned revisions. No upstream art,
fixtures, script text, games or Unity tooling enter the templates. Prior adoption
is described in [Play](ART-PLAY.md#harvest-and-evidence). The execution evidence
below is for Linux unless separately recorded in device history.

| Upstream | Files and license | Earlier use and 1.5 disposition |
|---|---|---|
| [ramokz/phantom-camera](https://github.com/ramokz/phantom-camera/tree/83f3b1a780460bb484e0732dfede9a1f9f6f1e9f) | MIT. `addons/phantom_camera/scripts/phantom_camera/phantom_camera_3d.gd`, plugin.cfg. Follow damping, per-axis response and viewport size. | Existing 2D following stays in flight. Use a stable orthogonal frame for the whole chart in harbor.gd start(). Avoid the extra host and automatic follow movement that would hide routes. |
| [gdquest-demos/godot-shaders](https://github.com/gdquest-demos/godot-shaders/tree/158a4905165afc27cd8f91e4b296aa7ba41c1df0) | MIT scripts and shaders, CC BY-NC-SA 4.0 art. `godot/Shaders/water_3d.gdshader` uses screen depth, refraction, displaced normals and foam. Godot project marks 4.7. | Flight used clouds. Harbor independently layers drifting crests and stepped color in its SEA shader. The upstream depth calculation expects perspective, unsuitable for this camera. No texture dependency. |
| [gdquest-demos/godot-visual-effects](https://github.com/gdquest-demos/godot-visual-effects/tree/647a8f1bcecd0b8634f2abe045abb8433b3b3149) | Same split terms. `godot/stylized_explosion_3d/{shockwave,explosion}.gdshader`, project.godot. Fresnel and erosion masks, 4.3 helper plugin. | Prior hit/trail reference. Keep mask technique as knowledge. A flashing shockwave would obscure an undo decision. Harbor uses a modest rotating, translucent light cone and steady lit path instead. |
| [Deep-Fold/PixelPlanets](https://github.com/Deep-Fold/PixelPlanets/tree/8ec6ee305527946ae415f4e7875587c974add273) | MIT repository, separately credited noise. `Planets/LandMasses/{Clouds,PlanetUnder}.gdshader`, project.godot. UV quantization and discrete palette thresholds, HTML5FileExchange enabled. | Earlier sky disc study. Use independent color steps in the sea rather than port planet coordinates, noise, HTML tools or textures. |
| [godotengine/godot-demo-projects](https://github.com/godotengine/godot-demo-projects/tree/64e8cd6dd1495acf1dfa1461d632b9b18abeab0e) | MIT code. `2d/navigation_astar/pathfind_astar.gd`, `2d/physics_tests/tests/functional/test_collision_pairs.gd`, `3d/platformer/player/follow_camera.gd`, gui/accessibility/custom_control.gd. | Flight used native body contacts. Harbor adopts cardinal grid adjacency independently. Shortest-path search would skip required docks, so art_play.py route_cells validates constructed paths. Exercise accepted and invalid actions in harbor_test.gd. |
| [Unity-Technologies/skills](https://github.com/Unity-Technologies/skills/tree/e1193de643289528359b5a59369f51e9ec9e2db5) | Unity Companion License, Unity-dependent projects. TilemapRuleTileCreateFromSegment.cs, game-feel.md, playmode-verification-loop.md. Neighbor classification, timing and validation. | Knowledge only, as before. No dependence on Unity. Explicit Godot input and state assertions run from a new project and pack. |
| [mrdoob/three.js r188](https://github.com/mrdoob/three.js/tree/ef8cc6431ec0caea30aa9326dcf5d55d83f77391) | MIT. `examples/jsm/loaders/GLTFLoader.js`, OrbitControls.js, src/animation/AnimationMixer.js and its QUnit tests, package.json. | Existing local dependency and notice retained. viewer.js resets controls after reframing, scrubs the current action, re-evaluates at zero delta, reports render calls and reverses shared-material overrides. art_play.py rejects required codecs missing from the package path. |
| [godotengine/godot 4.7.2](https://github.com/godotengine/godot/tree/ed1daf0bf001b61586d9930840f2f1394092c079) | MIT engine. `scene/3d/camera_3d.cpp`, `tests/scene/test_camera_3d.cpp`, scene/main/viewport.cpp. Orthogonal size, unprojection and input dispatch. | Direct local engine. Fit chart footprint with HUD clearance and push key events through the actual viewport. Preserve prior 2D collision replay. |

## Verification scope

Godot 4.7.2 Linux ran all three charts and the flight steering check from separately
exported Windows Desktop PCKs. A separate full original flight replay reached
five relays after one mine. An isolated save test restored two moves after restart
and refused a reverse onto a used dock. The graphical source replays used Mesa
software rendering. First captures showed an overbright tower nearly touching the
HUD. After correcting framing and lighting, a raised water surface obscured the
docks. Lowering that plane restored the path and unlit dock outlines. Reefs still
repeat and dense author-defined charts need inspection. Audio used a dummy driver.

Chromium replayed a local r188 viewer with 107 meshes and eight materials.
The 1.10 s pose, alternate lighting and 390 px wireframe view were captured.
The software run reported 29,404 triangles and 108 calls on a shaded frame.
This is not a Windows hardware result. File URL navigation was unavailable in the
test browser, so the portable snapshot was verified through an intercepted response.
