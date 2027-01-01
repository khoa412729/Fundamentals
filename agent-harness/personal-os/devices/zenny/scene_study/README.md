# Dock study

Use this optional source tool for a mirrored hard-surface blockout, editable SVG,
small silhouette, pigment palette, shaded Blender model and a Godot impact test.
It runs independently of the installed Harness executable. Outputs stay in a
fresh local project folder. No cloud inference, paid service or Unity required.

From this directory, with Node, npm, Inkscape, Blender and Godot on Windows:

```powershell
npm.cmd ci --ignore-scripts --no-fund --no-audit
.\build-study.ps1 -OutputDir $newFolder -Inkscape $inkscapeCom -Blender $blenderExe -Godot $godotConsoleExe
```

Pass absolute executable paths. Use a graphical Windows session for capture.
Open the generated project.godot and press Space or Enter to trigger contact.
The source directory is a template. Only the generated directory has the
assets. Keep scene.json with the project and include *.json when exporting.
For just the vector pass use `node study.cjs dock.json NEW_DIRECTORY`.

## Change the art

1. Copy dock.json and pass the copy with -Spec. Choose a focal point and
   target size. Each row specifies ID, center x/y (down is positive), width,
   height, depth, palette index and optional mirror. Paired rows use a positive
   x offset. Order is SVG paint order. Set depth explicitly for relief in 3D.
2. Set the two paint endpoints and signal color. Six spectral mixtures plus
   the signal feed both views. The Blender materials are a display approximation.
3. Inspect small.png and actor.svg. Separate feet, shoulders and tools before
   polishing details. Anchors are part ID and local fractional x/y. The dock
   places the bench at the clamp on contact and keeps feet on the floor.
4. Check light.png and orbit the editable study.blend. This is overlapping
   block geometry, not a rig or a welded production mesh. Adjust key, fill
   and rim separately. Camera framing is tuned for the example proportions.
5. Compare idle, impact and rebound. Keep the eye clear and move sparks away
   from it. Check pacing in motion too. A hash difference only proves change.

## Research and provenance

- [SVG Skills](https://github.com/syi0808/svg-skills/tree/main/illustration-plan)
  inspired the intent and editable semantic part list. [SketchDirector](https://github.com/GVCLab/SketchDirector)
  informed the separation of object construction and layout. Here authored
  anchors replace learned placement. No model weights or dataset are bundled.
- [Draw Better SVG](https://github.com/arlinamid/draw-better-svg) informed
  generated geometry and a second pass at thumbnail size.
- [Spectral.js](https://github.com/rvanwijnen/spectral.js) is an actual MIT
  dependency locked with integrity metadata. Retain its license if redistributing it.
- [BlendSmith](https://github.com/brianchenanimator/blendsmith) informed
  silhouette review. [Blender lighting](https://github.com/EL4CTEO/blender-skills/tree/main/skills/blender-lighting-lookdev)
  informed the repeatable lighting setup. No upstream add-on or skills copied.
- [Godot particles](https://github.com/godotengine/godot-demo-projects/tree/master/3d/particles)
  and [Unity game craft](https://github.com/Unity-Technologies/skills/tree/main/skills/craft-game-floors)
  informed the visual feedback exercise. The 2D paths are generated analytically.
  No demo assets, Unity packages or third-party prompts are embedded.
- The companion [Krita workflow](../ART-STUDIO.md#reference-guided-corrections-optional-source-tool)
  covers ArtKrit and PainterlyBrush. Use registered views for retouching.
  Different poses or camera angles need compositional review first.

## Independent review

- Run `node study_test.cjs` to check palette, IDs and two clamp placements.
- Run Godot with `--headless --path . --script impact_test.gd` to check timing.
- Run Blender with `-b PATH_TO_STUDY.blend --python-exit-code 1 -P inspect_model.py`.
  For the dock, expect both soles in contact. Bounding boxes detect possible
  clipping or penetration. They cannot establish surface contact on curved meshes.
- Run `python -B critique.py TARGET.png STUDY.png` with the retouch dependencies.
  Each field reports mean, maximum and one peak location in pixels from top left.
  Edge strength compares lightness gradients. Chroma plane measures distance
  in Lab a/b. These cues identify places to inspect, not aesthetic scores.
