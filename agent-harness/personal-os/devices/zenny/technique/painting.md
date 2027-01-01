# Painting, revision and emblem studies

Load for hands-on work in Krita, for a layered CPU draft or when an
illustration must also work as a small symbol. Run examples from the Zenny
source directory. Keep plans, references, work in progress and receipts
private. Use a new output directory on each pass.

## Choose the intervention

- Name the story beat and the first thing the viewer should notice at the actual display size. Sketch two alternatives by moving the largest light and dark masses, varying the horizon or reversing the lead-in. Keep the stronger silhouette, even if a weaker arrangement matches the reference more closely.
- Block large values first. Squint or inspect the thumbnail. Separate overlapping forms by changing just one value, hue, edge or gap. A cast shadow starts at the contact patch. Project architectural parallels toward the same horizon. Follow the turning planes of curved forms with the stroke direction. Vary edges before adding more marks.
- For a revision, write down the visual defect and the region to preserve. Compare at full size and at target size. Look for shifted silhouettes, lost highlights, tiling, dead tangents, stranded objects, shading that contradicts the key and marks drawing the eye away from the subject. Keep an earlier editable copy. Decide visually which version reads better. Record the attempted change and its effect as project experience.
- A constrained dab can help model a cheek plane or separate a foreground figure. Changes in pose, camera or proportions call for new construction first. An image difference alone cannot diagnose them.

## Native painting

Run [studies/brush.json](../studies/brush.json) through the installed Art Studio dialog or the [art plan/run/export commands](../ART-STUDIO.md#entry-points). This small test crosses a polygon boundary, switches tip angle and checks an additional layer. Inspect the KRA, its projection, the journal and `outsideSelectionChanged`. The previous v1 plan format and older studies still work. Optional additions follow.

| Field | What the worker does |
|---|---|
| `selection` at plan level | Even-odd polygon of normalized canvas vertices. Selection edges span 0 to 1. A pixel belongs if its centre is inside. Applies to all strokes, including brush bleed. Native paint sets a Krita selection, checks its mask bytes and compares the final projection outside it to the initial projection before export. |
| `preset` | Exact installed Krita preset name, looked up locally. Omit for `b) Basic-5 Size`. No file or URL. A missing preset fails the job. Start with one short swatch. Choose a textured tip for scumbling and a clean tip for sharp contours. Presets may change across profiles. |
| `flow` | Fraction 0–1 of the native paint flow. Separate from opacity. A preset may respond differently to repeated passes. |
| `rotation` | Native brush tip angle in degrees, wrapped to one turn. A round tip may look unchanged. This is not tablet tilt. Stock pressure endpoints use paintLine. |
| `rotate` | Rotate placement about the operation's box centre in pixel space, positive clockwise. Canvas edges still clip. |
| `taper` | Fraction 0–1 of a sinusoidal pressure envelope across samples. A two-point line receives a midpoint. Custom per-vertex pressure and opacity still apply. |
| `op: "marks"` | `paths` holds a list of paths following the existing `stroke` convention. Shares style, chooses a seeded palette entry per mark, supports `line`, `spline` and cubic `bezier`. Each mark is a logical stroke for replay and cancellation. |

Use `rotate`, `taper` and `marks` in PHYSICAL_PAINT too. It remains a dry, flat simulator. Its v1 worker rejects the native-only parameters and selection. A Krita plan with a verified Blender parent can place the correction over that render. For an existing painting, use a registered PNG ground in the draft below, or move only the correction layers into a copy of the KRA. Do not paint on the locked original.

## Layered drafts and targeted correction

With NumPy and Pillow in the local interpreter, run the following. For retouching include OpenCV. The optional ground can also be an Inkscape export at the canvas dimensions.

```powershell
python -B art_brush.py studies/brush.json draft --tilt 0.3 0.5 --grain 0.55
python -B art_retouch.py reference.png current.png patch.json --selection region.json --follow-form
python -B art_brush.py patch.json revision --ground current.png
```

The region file holds a polygon such as `[[0.2,0.2],[0.6,0.2],[0.55,0.8],[0.2,0.7]]`.
Retouch uses registered opaque views. In follow-form mode a smoothed structure tensor estimates a local axis without dependence on gradient sign. A trace stops when carrying the seed colour is less useful than keeping the local study. Seeds stay inside the polygon and the final mask clips marks. Exact pixel matches do not seed corrections. To protect important matches from neighbouring brush footprints, exclude them from the polygon. Compare Value and Chroma layers separately. An identical pair emits no plan.

Open `editable.ora` in Krita. The draft stores separate RGBA layers and a ground. It includes a merged PNG and a thumbnail. The original plan is adjacent. The draft models a tilted elliptical tip, hair loading, grain and pressure. Tilt is a two-dimensional vector of magnitude at most one, grain a fraction from zero to one. The draft uses the same paths and layer order, with its own tip model and opacity approximation. Only the native worker uses actual preset resources. Save the chosen draft as a fresh KRA for subsequent edits.

## Emblem from an illustration

Simplify to a distinctive contour, one countershape and a repeated rhythm. Leave visible negative space. `scene_study/emblem.cjs` uses the same locked Spectral.js package as the [dock study](../scene_study/README.md). Each motif becomes an editable Inkscape layer. Use SVG path data in coordinates relative to the artboard centre. Optional instances are arrays of x, y, clockwise degrees, horizontal and vertical scale. A negative scale mirrors the path. Name pigments before mixing them, with positive relative weights.

```json
{"size":128,"paint":{"ink":"#123848","light":"#ffd489","wash":[["ink",2],["light",1]]},
 "motifs":[{"id":"Wing","ink":"wash","d":"M0 20 Q6 -26 52 -40 Q38 16 0 20 Z",
            "instances":[[3,0,0,1,1],[-3,0,0,-1,1]]}]}
```

```powershell
node scene_study/emblem.cjs emblem.json symbol
& $inkscapeCom symbol/emblem.svg --export-width=64 --export-filename=symbol/small.png
& $inkscapeCom symbol/emblem.svg --export-width=512 --export-filename=symbol/large.png
```

Inspect both sizes on the destination backgrounds. Check accidental joins, clipped paths and small holes. The generator checks attribute inputs, not SVG curve correctness. Reopen the SVG in Inkscape for node edits. Keep the measured source palette in `palette.json`.

## A correction that needed a layer edit

In a local 1200×800 study, distant mist cut a horizontal gap through a sail and the rigging. A 42-mark repair at widths 8, 5 and 2 closed the gap but blurred the rope edge. A second masked pass from the same original with widths 2.5 and 1.5 placed 173 marks, preserving the edge better. The second draft changed 937 pixels, none outside the selected area. In the final project, moving the mist behind the skiff restored the cleanest line. Check layer order before painting over an object that looks cut off. The earlier thumbnail also revealed unsupported trees and a nearly invisible hull. Repositioned trees, two larger sails and a broken reflection improved the story. The cliff marks and wave crests still repeat.

## Upgrade and recovery

Use the [existing installation procedure](../ART-STUDIO.md#test-install-and-continue) for new profiles. For a known 1.2.0 plugin use the same trusted checkout and line endings as the new build. Finish active jobs and close Krita first. From that checkout run the following with an unused private backup directory outside the repository and plugin. The script checks both prior source digests, saves their exact bytes, replaces only those two files, and checks readback. It leaves the descriptor and other plugins alone.

```powershell
& $python -B upgrade_art_plugin.py upgrade $backup
& $exe art doctor
```

Verify KRITA_NATIVE is PIN_MATCH. Test the small brush plan and open the saved KRA on a copy. After an interruption inspect both files before retrying. To roll back, run `& $python -B upgrade_art_plugin.py rollback $backup` **from the new source checkout** with Krita closed. Restore the matching prior EXE and package separately. A changed plugin requires manual reconciliation. Never overwrite unknown edits.

## Research evidence

These are source samples and independent implementations. No third-party artwork, model weights, plugin code or prompts were copied. Spectral.js is the existing locked dependency. Preserve its MIT notice when redistributing it.

| Source and revision | Prior integration and current decision |
|---|---|
| [doodlelab/ArtKrit](https://github.com/doodlelab/ArtKrit/tree/2d576d19df715d1730ece44421951472aabbe40c) · no repository license found | `script/value_color/helpers/matching_algo.py` compares regions and colours. Keep separate value/chroma layers from the existing retouch tool. Add a local selection. Exclude the Replicate, Torch and service path in `script/composition/run_models.py`. |
| [rgcesar/painterlybrush](https://github.com/rgcesar/painterlybrush/tree/753a685f9e252fe7b54c751eda61a950ce576a88) · MIT | `painterlybrush.py` uses Sobel tangents, successive scales and a colour stop. Previous retouch used short gradient arms and fixed lengths. Add an optional tensor field, colour stop and pressure taper in `art_retouch.py`. |
| [rvanwijnen/spectral.js](https://github.com/rvanwijnen/spectral.js/tree/bb2b05c9d1e65ae824d47e3b1cc17ea32c8ee68f) · MIT | The existing dock sampled a two-paint ramp. The emblem generator uses weighted multi-pigment mixtures via the locked 3.0.0 package. `spectral.js` uses a Kubelka–Munk approximation. Display colours are not measured pigment spectra. |
| [arlinamid/draw-better-svg](https://github.com/arlinamid/draw-better-svg/tree/5e65ee36fb4ad431267defcac268b020d096d7f4) · MIT | `scripts/path_audit.py` studies cubic tangents and joins, with contrast tests in `tools/tests`. Retain optical checks at actual size. Use independent editable paths beyond dock rectangles. No audit server. |
| [GVCLab/SketchDirector](https://github.com/GVCLab/SketchDirector/tree/682936a9565aafb377e6affbb5cbeae47d09b2a0) · no repository license found | Dock separated anchors from geometry. `sketchdirector/agent/experience_knowledge.py` stores and retrieves revisions. Keep that principle in existing project memory. Use authored instance transforms. Omit its model and service dependencies. |
| [syi0808/svg-skills](https://github.com/syi0808/svg-skills/tree/61265b82d7800728a0c6521eb4cd89bc2b9451c2) · MIT | Dock used semantic part names. `image-to-svg/scripts/compare_render.py` considers transparency over two grounds. Keep this review and editable named motif layers. No raster tracing dependency. |
| [FairCat-GD/krita-art-mcp](https://github.com/FairCat-GD/krita-art-mcp/tree/5999fe81873b15507fe001d6cb5ef64678dba7a8) · GPL-3.0-or-later | `krita_adapter/painting.py`, `selections.py` and `tests/plugin/test_painting.py` motivate checking preset state, masks and target. Implement directly with PyKrita in the existing private worker. No MCP server, socket or second document manager. |
| [Coly010/rtistree](https://github.com/Coly010/rtistree/tree/d79258ee6707cbc4809f0eb6d636c6c65159ffbf) · MIT core, separate third-party notices | `src/raster-studio.ts` interpolates pressure for dabs. Masked-vase benchmark separates before, after and evidence. Implement independent ellipse sweeps, seeded hair loading and an editable ORA stack. Omit its canvas runtime and bundled resources. |
| [yak1234/toska](https://github.com/yak1234/toska/tree/87f1b6a251458d486764c18469525366d46cca5a) · GPL-3.0-or-later application, mixed component licenses | `gesture-strokes.ts` separates form, taper and region. `libs/libkis/Node.cpp` carries tilt in a richer polyline method. Use a tensor field and tapered marks locally. Keep stock Krita. No fork or claims of native tablet tilt. |
| [mypaint/libmypaint](https://github.com/mypaint/libmypaint/tree/d5a88fbe6649d5ec776bc42ec8c1f4bb29d7fd7f) · ISC | `mypaint-brush.c` separates brush state and smudge buckets. Keep loading coherent within each dry mark. Wet transport and native MyPaint brushes would require a separate integration. No extra C library. |

Run `python -B art_brush_test.py`, `python -B art_retouch_test.py`, `python -B art_test.py` and `node scene_study/emblem_test.cjs`. The source tests cover mask bytes, reconstruction from individual ORA layers, rejection, replay inputs and recovery after a failed second file replacement. They cannot establish the active Windows plugin state.
