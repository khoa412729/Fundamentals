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

Use `rotate`, `taper` and `marks` in PHYSICAL_PAINT too. Dry painting accepts a polygon selection and its own bristle settings. A wet plan adds selection and its own tip angle. A Krita plan with a verified Blender parent can place the correction over that render. For an existing painting, use a registered PNG ground in the draft below, or move only the correction layers into a copy of the KRA. Do not paint on the locked original.

Try [glaze.json](../studies/glaze.json) for native glazing. The optional top-level `layerStyles` map uses exact plan layer names, for example `{"Study":{"opacity":0.75,"blend":"multiply"}}`. Choose normal, multiply, screen or overlay. Opacity scales the entire painted pass, including overlapping strokes. The worker sets the composite mode and rounded byte opacity on each styled paint layer, reads them back, and saves the KRA. Check that the screen pass keeps colour in the highlights. Use the native worker for styled plans.

## Revisions and large canvases

For a PNG whose dimensions differ from the canvas, choose the frame first. Omit `plateFit` for an exact match. Use `contain` for a centered image with transparent margins, `cover` to crop from the center or `stretch` to scale axes independently. The plan canvas determines stroke placement and brush widths. Preserve the source. Compare face shape and horizon before accepting any stretch.

To continue a verified Krita job use `art plan FILE SHA256 PARENT` with matching `canvas` and `"nativeSource":true`. The worker opens the copied KRA, checks the projection against the parent PNG, clears any old active selection on the copy and paints into a fresh revision group. It does not merge or repaint parent layers. For an alternative branch reuse the parent. New jobs record available preset names in `presets.json`. Inspect that local file before choosing a brush. A native job can include the following style on a layer named Light.

```json
{"layerStyles":{"Light":{"group":"Reflections","blend":"screen","opacity":0.6,"mask":[[0,0.6],[1,0.6],[1,1],[0,1]]}}}
```

A layer mask keeps the underlying stroke editable. A plan selection clips new paint and verifies unchanged pixels outside. Name groups in stacking order. Further strokes on a layer reuse its place. No tablet tilt is simulated in Krita. Check `parentReopened`, the source digest, the group and individual mask in the new KRA. Preserve an unexpected projection and inspect the job before retrying.

For dry bristles vary `load` (1), `grain` (.45), `split` (0) and `drag` (0) from zero to one. Drag carries a little underlying color forward independently along each hair. Split breaks a wide stroke into streaks. Try short, dense, low-split marks at an eye and longer, more depleted marks along a turning wing. Reduce pressure where a contour should disappear against similar values. Keep a recognizable silhouette at thumbnail size. At 4K increase widths to match the design scale and select a batch interval useful for review. Checkpoints are previews. Inspect final.png or individual ORA passes for actual detail.

## Wet passes on the local CPU

Run [wet.json](../studies/wet.json) through the same Art Studio plan/run pathway. In a PHYSICAL_PAINT plan, top-level `"wet":{}` opts into an independent local worker model. It uses the same brush model as the companion editor below. All controls below except colour and angles use fractions from zero to one.

- Set the paper RGB hex value (`paper`, default `f3e8d4`), tooth (`grain`, 0.42), moisture loss per logical stroke (`drying`, 0.09) and local edge exchange (`diffusion`, 0.65) inside `wet`. A pause does not advance drying.
- Per operation, set `load` (1), `water` (0.7), `pickup` (0.38), `tilt` (0 for round) and `rotation` (degrees). Pull the brush across a still wet contrasting mark to drag its pigment along the stroke. Use low load and high tilt for broken, narrow highlights. Pressure varies both the footprint and deposit.
- Stay on the same named layer for mixing. Changing layers dries and seals a pass. Returning to its name creates a new pass above the others. A plan selection clips both the marks and diffusion. Open `editable.ora` in Krita, toggle the passes, and save a new KRA. Replay from the plan to change drying or pigment pickup.
- Inspect the poppy silhouettes at thumbnail size before adding anthers. In this study the first pass needed stronger orange petal edges and a connected stem. Protect the paper gaps while making that correction. Compare the dark centre with the competing stems.

The nib samples pre-stroke colour across its width and carries pigment between dabs. Mixing uses an RGB density approximation. Local exchange moves premultiplied colour between neighbours. The model omits spectral transport, paper relief and full fluid dynamics. Heavy overlapping marks cost CPU time. Probe a small swatch before committing to a large study.

A wet plan may carry a local MyPaint v3 JSON definition as `brushes.NAME` and set `"brush":"NAME"` on an operation. Include the parsed object, never a filename. Preserve the original resource and license locally. Omit width for the preset diameter or specify the diameter at full pressure. The worker reads logarithmic radius and opacity pressure curves, ellipse ratio, angle, hardness and smudge. Per-operation water, pickup, rotation and tilt override those last parameters. Test a swatch. Inputs such as speed, random variation and tablet direction, custom dynamics, erasing and the MyPaint engine's exact response are not reproduced. [Engineering and upstream notes](../ART-PAINT-150.md).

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

## Reopen and paint

Physical Paint is the local Zenny brush engine introduced in [PR 260](https://github.com/khoa412729/Fundamentals/pull/260).
In 1.4.1 both dry and wet jobs produce editable.ora. Existing dry receipts remain readable.
Replay an older dry plan into a new job to obtain layers. Every change of layer
starts a new pass. Dry layers reconstruct straight colour using bristle coverage
and the before and after RGB, retaining the original dry projection exactly.
The live strokes in the editor mix on their own wet layer. Prior passes are sealed.

From this source directory use Python with Pillow, plus Tk for the window.

```text
python -B art_paint.py edit --size 800 600
python -B art_paint.py edit STUDY/editable.ora
python -B art_paint.py revise STUDY/editable.ora NEW --opacity 0 0.6 --hide 1
python -B art_paint.py revise NEW/editable.ora NEXT --add OTHER/editable.ora --blend 0 screen --offset 0 5 -2
```

Drag to paint. Colour, width, water, load, tilt and angle affect new marks. Choose New paint layer to seal the current pass on the next stroke. The final wet mark
replaces the guide line on release. Use the layer controls to hide, fade or
reorder passes. Save into a **new folder** before closing. It contains
editable.ora, final.png and revision.json with input and output digests.
The editor never changes the job receipt. Reopen the ORA in Krita and
save a KRA copy for native effects. Keep the original. Native rounding can
shift RGB by one level after applying layer opacity.

Layer indices start at zero on top, after additions. Adding a same-size study
places the paint above existing layers without its Paper. Only the flat,
full-canvas ORA layers created here are supported by this editor. Offsets keep source pixels intact. Choose normal, multiply, screen or overlay in the blend list.
Open other archives in the appropriate host. For a scriptable check run
`python -B art_paint_test.py`.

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

Use the [existing installation procedure](../ART-STUDIO.md#test-install-and-continue) for new profiles. For a known 1.2.0, 1.3.0 or 1.4.x plugin use the same trusted checkout and line endings as the new build. Finish active jobs and close Krita first. From that checkout run the following with an unused private backup directory outside the repository and plugin. The script checks both prior source digests, saves their exact bytes, replaces only those two files, and checks readback. It leaves the descriptor and other plugins alone.

```powershell
& $python -B upgrade_art_plugin.py upgrade $backup
& $exe art doctor
```

Verify KRITA_NATIVE is PIN_MATCH. Test the small brush plan and open the saved KRA on a copy. After an interruption inspect both files before retrying. To roll back, run `& $python -B upgrade_art_plugin.py rollback $backup` **from the new source checkout** with Krita closed. Restore the matching prior EXE and package separately. A changed plugin requires manual reconciliation. Never overwrite unknown edits.

## Research evidence

These are source samples and independent implementations. No third-party artwork, model weights, plugin code or prompts were copied. Spectral.js is the existing locked dependency. Preserve its MIT notice when redistributing it.

| Source and revision | Prior integration and current decision |
|---|---|
| [doodlelab/ArtKrit](https://github.com/doodlelab/ArtKrit/tree/2d576d19df715d1730ece44421951472aabbe40c) · no repository license found | `script/value_color/helpers/matching_algo.py` compares regions and colours. `script/value_color/category_data.py` groups masks into contours. Keep separate value/chroma layers from the existing retouch tool. Add a local selection. Exclude the Replicate, Torch and service path in `script/composition/run_models.py`. |
| [rgcesar/painterlybrush](https://github.com/rgcesar/painterlybrush/tree/753a685f9e252fe7b54c751eda61a950ce576a88) · MIT | `painterlybrush.py` uses Sobel tangents, successive scales and a colour stop. Previous retouch used short gradient arms and fixed lengths. Add an optional tensor field, colour stop and pressure taper in `art_retouch.py`. |
| [rvanwijnen/spectral.js](https://github.com/rvanwijnen/spectral.js/tree/bb2b05c9d1e65ae824d47e3b1cc17ea32c8ee68f) · MIT | The existing dock sampled a two-paint ramp. The emblem generator uses weighted multi-pigment mixtures via the locked 3.0.0 package. `spectral.js` uses a Kubelka–Munk approximation. Display colours are not measured pigment spectra. |
| [arlinamid/draw-better-svg](https://github.com/arlinamid/draw-better-svg/tree/5e65ee36fb4ad431267defcac268b020d096d7f4) · MIT | `scripts/path_audit.py` studies cubic tangents and joins, with contrast tests in `tools/tests`. Retain optical checks at actual size. Use independent editable paths beyond dock rectangles. No audit server. |
| [GVCLab/SketchDirector](https://github.com/GVCLab/SketchDirector/tree/682936a9565aafb377e6affbb5cbeae47d09b2a0) · no repository license found | Dock separated anchors from geometry. `sketchdirector/agent/experience_knowledge.py` stores and retrieves revisions. Keep that principle in existing project memory. Use authored instance transforms. Omit its model and service dependencies. |
| [syi0808/svg-skills](https://github.com/syi0808/svg-skills/tree/61265b82d7800728a0c6521eb4cd89bc2b9451c2) · MIT | Dock used semantic part names. `image-to-svg/scripts/compare_render.py` considers transparency over two grounds. Keep this review and editable named motif layers. No raster tracing dependency. |
| [FairCat-GD/krita-art-mcp](https://github.com/FairCat-GD/krita-art-mcp/tree/5999fe81873b15507fe001d6cb5ef64678dba7a8) · GPL-3.0-or-later | `krita_adapter/painting.py`, `selections.py` and `tests/plugin/test_painting.py` motivate checking preset state, masks and target. Check compositing on re-open, since `bridge_core/saving.py` illustrates the risks of intermediate ORA conversion. Implement directly with PyKrita in the existing private worker. No MCP server, socket or second document manager. |
| [Coly010/rtistree](https://github.com/Coly010/rtistree/tree/d79258ee6707cbc4809f0eb6d636c6c65159ffbf) · MIT core, separate third-party notices | `src/raster-studio.ts` interpolates pressure for dabs. The wet worker carries leftover spacing across path segments, interpolating pressure and flow at travelled distance. Masked-vase benchmark separates before, after and evidence. Implement independent ellipse sweeps, seeded hair loading and an editable ORA stack. Omit its canvas runtime and bundled resources. |
| [yak1234/toska](https://github.com/yak1234/toska/tree/87f1b6a251458d486764c18469525366d46cca5a) · GPL-3.0-or-later application, mixed component licenses | `gesture-strokes.ts` separates form, taper and region. `libs/libkis/Node.cpp` carries tilt in a richer polyline method. Use a tensor field and tapered marks locally. The distinction between optical and RGB mixing in `colour-mixing/mix.ts` informs our independent density approximation. Omit third-party lookup tables. Keep stock Krita. No fork or claims of native tablet tilt. |
| [mypaint/libmypaint](https://github.com/mypaint/libmypaint/tree/d5a88fbe6649d5ec776bc42ec8c1f4bb29d7fd7f) · ISC | `mypaint-brush.c` separates brush state and smudge buckets. Follow the role of `update_smudge_color` in refreshing a carried colour. Independently sample three taps across the nib, decay moisture by stroke age, and exchange pigment only inside the pass. Current v3 subset and limitations appear above. No extra C library. |

Run `python -B art_brush_test.py`, `python -B art_retouch_test.py`, `python -B art_test.py` and `node scene_study/emblem_test.cjs`. The source tests cover mask bytes, reconstruction from individual ORA layers, rejection, replay inputs and recovery after a failed second file replacement. They cannot establish the active Windows plugin state.
