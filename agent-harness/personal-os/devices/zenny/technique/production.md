# Local production

Select a saved JSON recipe in Art Studio → Production. The CLI is
`art produce FILE SHA256` and full local MCP is `zenny_art_produce`
with source and sha256. Use the absolute path and lowercase SHA-256 of
the reviewed file. An input is an object with path and sha256. Each
operation creates a fresh directory under the private edits folder.
Use handoff.json, recipe.json and the returned summary for continuity.
The status covers the generated files. Inspect the actual delivery.

* For **vector** set inputs.svg to plain SVG using presentation attributes,
  local gradients, clips, masks, text, groups, transforms and paths.
  Or supply inputs.trace for a silhouette from a PNG using simplify in pixels.
  Set widths to the desired pixel widths and grounds to RGB hex strings.
  Optional curves contain name, stroke, width, points and optional tension.
  Each point is [x,y]. Shared tangents smooth joins. Optional booleans
  contain op (union, intersection, difference or exclusion) and ids.
  Keep the source for optical corrections. Check bounds, negative spaces and
  text at actual size on both grounds. Pass the selected PNG to art plate.
* For **mix**, key inputs by plain WAV names. Set mix.cues to an array with
  file, offset, optional in and out times in seconds, fade_in, fade_out,
  automation as [seconds, dB, pan] triples. Use PCM16 mono or stereo at one
  common rate. Optional tracks supplies one object per cue with name,
  offset, gain, mute, pan and envelope pairs in seconds and linear gain.
  These last controls affect the editable AUP4 only. Listen to the stereo
  mix separately and export any manual changes from Audacity.
* For **video** select job from a verified Blender animation and optional
  inputs.sound WAV. The MP4 includes a checked H.264 stream and optional
  AAC audio. Compare start, impact, recovery and end against the beat sheet.
* For **playtest**, supply the generated Godot job. Choose exportPack or
  exportWindows for a distribution. Set capture true only on a suitable
  desktop. A game window can take focus. Hash and template checks precede
  replay in a fresh copy. Manual project scripts stay outside this path.
* For **surface** set inputs.color, optionally model (GLB), normal,
  metallic, roughness and hdri. Choose object and slot and normal-format
  (gl or dx). Check the edited Blender file and exported GLB.
* For **package** set assets to cache folder IDs returned by asset lookup
  and optionally extractMaps to true. Retain credits.json including authors,
  URLs, notices and licenses. A package cannot grant usage rights.

Use art doctor before relying on imports or tools. Bind trusted installed
godot, inkscape, ffmpeg and ffprobe by name in tools.json in ZennyHarnessArt
using the same path and sha256 fields. Never put executables in a recipe.
Use art layers JOB INDEX OPACITY ORA SHA256 or art edit JOB ORA SHA256 for
a selected revision, including a manually saved compatible ORA. Recheck
the hash after saving. Preserve original and intermediate files.

Use **proofs** for reference, alternatives or motion samples. Provide pinned
PNG inputs, order as an array of their names, width at delivery size, optional
ground RGB, focus rectangle and motion true for successive frames. Rows follow
order. Columns show the image, value groups, local Lab contrast and optional
spectral heat. Review the centre of edge energy and weighted tangent histogram
against the intended directional rhythm. Flow is measured in preview pixels,
including camera motion. The three magnitudes are median, P90 and P99.
Inspect the corresponding pixels for occlusion and foot sliding. Large cuts,
noise and reflections can confuse flow.

Use **material** with modes create, inspect, revise or orm. See the materials
guide. Use the dedicated exporter separately for a trusted editable graph.
For a live idle child first run art child prepare JOB INTENT_SHA256 in
the parent. Require READY. This saves a parent observation for the current
worker process and exact job without dispatching it. A worker restart
invalidates that evidence. Use art child run JOB INTENT_SHA256 from inside
the authenticated child. The package checks identity from the perspective
of the parent. The child path requires that parent proof and independently
checks the worker session and process creation time. All queue, lease and
heartbeat conditions still apply. Use inspect for a verified export and edit for interactive
Physical Paint. The child session must match the live worker and differ from
its parent. Keep the resulting child receipt. No automatic login or dispatch
from a parent process. After an interruption recheck status and evidence.

## Further production operations

* **compare** creates a delivery-size board. Use the comparison and taste
  guides. Inspect with zenny_art_inspect using the new revision ID.
* **cut** assembles local shots and sound with FFmpeg. See cuts for timing.
* **derive** produces rigid GLB derivatives and collision geometry. See
  derivatives for topology, rig and material limits.
* **archive** and **restore** preserve selected files in new directories.
  See archive for naming and dependency handling.
* When making a vector series, pin **inputs.style** to a previous vector
  recipe or standalone JSON containing palette and/or typography.styles.
  These two dictionaries are defaults. The new recipe can override palette
  entries or whole named styles. Supply fresh typography.blocks for each
  layout. Existing text, file references, actions and geometry are never
  loaded from the style source. Keep the actual fonts and rights with the
  project. Compare optical size on rendered proofs.

On Windows the child itself may report no further child (error 1168).
Use the dedicated build bound to the same worker in both sessions. With
this local view, Art Studio checks the console parent, current active WTS
connection, enabled state, background viewer, worker lifetime, queue and
finish flag in addition to the parent's READY evidence. Missing evidence
still blocks the call. A successful receipt marks this case with nested
true. Check job status and existing receipts before retrying a blocked run.

## Variable ink and paragraph balance

For a vector recipe add a curve with explicit normalized pressure per point.
The width is the full diameter at pressure one. Taper lengths follow the
path in document units. Aspect is minor over major axis, angle is the
major axis rotation in SVG degrees. A positive fit approximates each
rail with cubic segments using sampled deviations in document units.
Use zero for polygonal rails. Check at size for self-crossing, tiny gaps
and unintended smoothing. Keep the recipe alongside the editable SVG.

```json
{"curves":[{"name":"wing","stroke":"#103947","width":14,
 "points":[[5,55],[50,19],[93,24],[131,6]],"pressure":[0.2,1,0.7,0.1],
 "angle":-35,"aspect":0.55,"taper":[12,18],"fit":0.25}]}
```

For a typography block set wrap to balanced and keep to a list such as
["Nhịp chuông","bến đêm"]. Explicit newlines remain boundaries. The worker
measures repeated text in Inkscape, chooses few lines then balances slack,
and measures complete lines again before fitting by role. It considers
ordinary spaces and tabs, with basic punctuation handling. Specify breaks
manually for scripts needing other break rules. Inspect lines and lineWidths
in the handoff. Check names and accents before approving the thumbnail.

For speaking game rigs or a pinned GLB motion source open the figures guide
and use a Blender character plan. Use compare with critique for repeatable
questions about a stated visual intent. For noisy pressure on vector curves
try pressureDamping in SVG distance units. Zero preserves the original samples.
Compare the line silhouette and keep taps, lifts and sharp accents intentional.
