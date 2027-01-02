# Art Studio | ZH-03 to ZH-10

## 1.5.0 · Production and artistic direction

See [figures](technique/figures.md) for timed speech, face controls and full-body GLB transfer. Use [comparison](technique/comparison.md) to revisit visual questions after a targeted correction.

Use [production](technique/production.md) for recipe types, [taste](technique/taste.md) for visual choices, [comparison](technique/comparison.md) for proofs and [critique](technique/critique.md) for inspection. Open the Dashboard's Art Studio and select Production, or use `art produce FILE SHA256` and `zenny_art_produce`. Recheck a selected ORA after a manual edit. Supply its absolute path and digest through `art layers` or `zenny_art_revise`. Jobs lists private revisions separately and verifies the main file on use. For motion proofs compare delivered frames around a contact. Verify native project changes before relying on a cached preview.

* Use `art doctor` for live tools, imports and template presence. A successful probe alone cannot certify render, plugin, WebGL or pack playback. For [Night Ferry](ART-PLAY-150.md) use `art study harbor`. The generated viewer poster is a source render. Inspect actual WebGL playback separately.
* Review [painting](ART-PAINT-150.md), [form](ART-FORM-150.md) and [upstream decisions](ART-RESEARCH-150.md) on demand. Use `art note JOB FILE SHA256` with project, observation, optional beforeJob and kind (observation, hypothesis, technique, correction, alternative, failure or owner-feedback). Retain recipe parameters, attribution and provenance. Search with `art recall QUERY` and `art related JOB [CONTEXT]`. `art reuse JOB` verifies and prepares a new plan. It does not restore manual edits or set preferences.
* Install from a clean LF worktree with the [existing installer](README.md#installed-session-and-upgrade) beside the prior release. Verify previous interpreter, manifest pins and worker identity, preserve python.path and use the matching upgrade script for both PyKrita files after all workers exit. Check both installed hashes against the embedded resources. Verify doctor, status, native reopen, exports and MCP before switching bindings. Preserve private receipts, old client files and shortcut backups. For rollback drain new jobs, check both images against installation receipts, reverse the shortcut switch with its receipt, restore matching verified client bindings and PyKrita backup, then probe again. Keep the new data for reconciliation.

## Earlier Desktop Commander Local integration · Studio plugin 1.4.2

Start on the target. In Codex and Claude Code reuse the configured
`desktop-commander-local` tools to read project files and run the verified
Harness CLI. Native Zenny MCP and shell are local paths too. Do not call
Remote for discovery when the target is already available locally.

[studio_local.py](studio_local.py) is the plugin's one-shot client for
local shells without attached tools. It starts the existing Local entry
over stdio, checks discovery and file access, and uses start_process and
read_process_output. It accepts Harness art arguments as data. For example
run these commands with the verified local Python 3.11+ interpreter.

```text
python -B studio_local.py doctor
python -B studio_local.py render wet
python -B studio_local.py status JOB
python -B studio_local.py layers JOB 0 0.65
```

Render groups study, run and export in one Local session. Standard output
is JSON. Standard error carries discovery and job evidence. Check job,
intent and receipts before retrying interrupted operations. Use the
interactive local CLI directly for art edit. Local status, pause and
cancel can target the job from another client. A blocked tool or changed
pin requires reconciliation. Do not retry with greater permissions.

Setup and recovery on Windows

1. Use the same Commander Local installation already selected by the host.
   Verify its Node executable and package entry against the approved
   installation and verify the Start shortcut against the release receipt.
   Review the full package when changing versions. Entry hashes do not
   attest all transitive dependencies.
2. The device-only UTF-8 profile at
   `%LOCALAPPDATA%\ZennyHarnessArt\studio-local.json` contains
   `host` (the target computer name) and three objects `node`, `entry`,
   `exe`, each with an absolute `path` and verified lowercase `sha256`.
   Keep paths and profiles private. Reconcile changes with both clients
   before replacing this file. No automatic update or remote registration.
3. Keep the same client source under the private skill's scripts directory.
   Verify the deployed digest against this tree, run
   `python -B studio_local_test.py`, doctor, then a new study. To roll
   back, remove only that skill version and its own binding or restore
   their verified predecessors. Leave client MCP settings and jobs intact.
4. A cloud client lacking a local connection can select the verified
   Zenny device through the existing authenticated bridge, run the same
   helper once on Windows and return the requested result. Match the
   outstanding call ID, process or job before any fallback. Local stdio
   cannot itself cross the cloud boundary.

## 1.4.1 · Editable paint and sound projects

The existing full local MCP server, CLI and workspace share these operations.
Use `art study wet` or `art study signal`, save the returned job ID, then run
`art run JOB` once and check `art export JOB`. For local MCP, call
`zenny_art_study` with study and parent (empty for standalone studies).
Use the existing job-bound launcher or CLI for execution.

| Goal | CLI | Local MCP |
|---|---|---|
| New Physical Paint canvas or reopen layers | `art edit [JOB]` | Interactive desktop only |
| Save a revision with new layer opacity | `art layers JOB 0 0.65` | `zenny_art_layers` with job, layer, opacity as strings |
| Make an Audacity 4 project from a Godot export | `art soundtrack JOB [EDITS_JSON SHA256]` | `zenny_art_soundtrack` with job and edits as strings |

Index zero is the top layer. New dry and wet jobs include editable.ora.
For audio, start with empty edits or the JSON array from
[flight_edits.json](studies/flight_edits.json). Each version is rebuilt
from the two verified source effects. Keep manual Audacity changes in their
own project. Open the path in summary with Audacity 4. In the workspace,
use **Edit layers / audio** on the completed job. With no job selected,
the button starts a blank canvas. Close the editor to return to the workspace.

In the [assets catalog](technique/assets.md), list file variants before
get. Confirm the selected publisher, edition and license. Run
`python -B art_edit_test.py EXE SHA256` against an installed copy with its
pinned interpreter and no competing render. It creates new local paint
and audio versions. Keep UI checks separate from automated file checks.

### Paint, inspect and revise

Use the seven new plans directly from the workspace or from studies.
The wet plan creates an editable ORA. Glaze uses Krita layer modes.
Focus and grade take a source image. Adapt the grade polygon to the
subject before using the example for production. Courier and damper
produce animated GLBs. Signal creates a Godot project with a tested
camera, input, feedback and effects. flight_mix.json is a source recipe
for art_media.py, separate from job plans.

See the [device record](../ZENNY.md#operational-baseline) for live coverage.
Local clients can call the stdio server. In a cloud chat with an existing
device bridge, invoke the same CLI or stdio client on the device. The
optional private ChatGPT plugin supplies the Zenny workflow over the
existing authenticated device connection. It adds no public endpoint.
Check the installed digest in the private workflow when upgrading.

### Art direction and production

See [Windows installation and measurements](../ZENNY.md#art-studio-130--release-work). Start with [direction](technique/direction.md) and open
only the relevant guide. The workspace now offers expressive strokes, pilot,
gantry, quay and alloy studies, a Godot project, a Three.js viewer and an
OpenCV value sheet. The Assets and Guides buttons open the catalog and
specialist references. Custom plan accepts a PNG for a matching Krita canvas,
Godot sprite strip or OpenCV sheet. Project previews show the game layout or
parent render. Run the actual exported project to evaluate it.

| Task | Installed CLI after upgrade | Full local MCP |
|---|---|---|
| Discover or load a guide | `art doctor`, `art guide TOPIC` | `zenny_art`, `zenny_art_guide` |
| Prepare a study | `art plan PLAN SHA256 [PARENT_JOB]` | `zenny_art_prepare`, `zenny_art_derive` |
| Start with an image | `art plate PLAN SHA256 PNG PNG_SHA256` | `zenny_art_plate` |
| Inspect an export | `art export JOB` and open final.png | `zenny_art_picture` includes PNG |
| Save or find a local lesson | `art note JOB FILE SHA256`, `art recall QUERY` | `zenny_art_note`, `zenny_art_recall` |
| Inspect a board or paint revision | Open the verified PNG in Jobs | `zenny_art_inspect` with revision |
| Compare prior observations | `art related JOB` | `zenny_art_related` |
| Search, list, cache or reuse | `art assets find/list/get/reuse SOURCE KEY [VARIANT]` | `zenny_art_assets` |

Use absolute paths and lowercase SHA-256. MCP preparation returns job and
intentSha256. Use the existing [bound launcher](README.md#scoped-client-operations)
for run, status and export, or use CLI. Full local discovery and the bound
server have separate tool sets. No plan launches an arbitrary program.
Render first, then supply the exported job as parent. A Blender parent with
GLB is required for [viewer.json](studies/viewer.json). Both the viewer
and [flight.json](studies/flight.json) write editable files in project under
the job. Check the receipt before editing a working copy. Reopen the .blend,
.kra, .ora, project.godot or index.html in the matching tool. Keep source plans
for new iterations. Pause and cancel are cooperative between worker stages.
For a claimed job without a verified export inspect the folder before retry.
An interrupted library transfer never publishes a cache entry until complete.

### Specialist routes and recovery

- [Painting](technique/painting.md) covers native presets, grouped strokes, masked
  correction, OpenRaster, emblem generation and verified plugin migration.
- [Form](technique/form.md) covers editable lofts, animation, skinning and lighting.
- [Play](ART-PLAY.md) covers camera response, feedback, sound, GLB checks and viewers.
- [Assets and media](technique/assets.md) covers material import, attribution,
  FFmpeg, Audacity tracks and vector preparation. These file conversions are
  source tools. Run them locally in the reviewed checkout. The asset catalog
  is also embedded in the installed app.
- [Research](ART-RESEARCH.md) records provenance, adoption and execution evidence.

Use the [side-by-side upgrade](README.md#installed-session-and-upgrade) with
the last independently verified EXE. Preserve the active queue, original
shortcuts and 1.3.0. With Krita closed, use the paired plugin upgrade in
the painting guide. For the viewer put the absolute path of the trusted
installed three package directory in a UTF-8 file named three.path under
LocalAppData/ZennyHarnessArt. Reuse that installation. Its module and license
hashes bind at plan time. For values.json check that the pinned Python can
import NumPy and OpenCV with only its standard library and platlib. The dry
and game workers use the standard library. For an absent optional dependency
use another already provisioned interpreter for the source command.
Check status, child reliability-status, art doctor, plugin pins, plan/run/export,
actual application reopen and shortcuts before adoption. On rollback restore
the paired plugin and prior verified executable and shortcuts together.
No startup service, child-worker replacement or dependency auto-install.

## Prior integration

The [0.27.0 device checks](../ZENNY.md#installed-0270) verified scoped Art
jobs from Codex and Claude Code on the dry simulator. The default MCP
continues to offer discovery. For a reviewed job, use the separate
[bound client](README.md#scoped-client-operations) for run, status or export.
Native jobs still require local dependencies. Read the observer report for
foreground, clipboard and resource counts. Do not infer isolation from a
successful export.

## Discovery and plan · 1 January 2027 ICT

Baseline 0bf1ecc (PR 253), live 0.24.1, installed independent worker, 25+141 verified pins. The ordinary checkout still had 0.23.2. Preserve that tree and the running child. Recheck branch, install and lease separately.

| Slice | Existing evidence | Gap and decision |
|---|---|---|
| ART-00/01 | Device.cs binds a specific interpreter, worker and manifest. CLI and MCP have different scopes. | Describe four backends, validate a versioned plan, refuse unavailable methods. |
| ART-02/04/07 | Desktop.cs owns private Windows desktops and jobs. Realtime.cs and Tiles.cs observe windows. | Use Krita on a new desktop object with a new named document. Verify the projection directly, journal batches, correct, reopen export. |
| ART-03/09 | Feedback.cs checks HWND, thread and PID. Child interaction discovery has no general art operation. | Block ambiguous Paint input, including modal UIA. A desktop object does not establish RDP session isolation. |
| ART-05/06 | No paint runtime pinned. | Evaluate physical media separately. Share seeded paths and lazy technique guidance. |
| ART-08/10–12 | WinForms, stdio, resource counters, install.ps1 and recovery already exist. | Add compact discovery, controls, measured original studies and scoped deployment evidence. Keep all personal outputs private. |

## Scope update · P0–P8

PR 253 landed as 81b9ca0 with identical tree. Continue on zh/art-studio. Keep the 2D contract, add a BLENDER_NATIVE job with its own scene operations under the same job root and receipt identity. Use locally discovered pinned binaries. No Blender MCP socket or general Python request. Sequence the heavy jobs. Measure B01 persistence before B02–06 geometry, articulation and rendering. Carry verified render bytes to Krita separately as compositing in B07. Reopen, adjust and compare B08, then test client portability B09. Keep the eight art levels and independent visual, functional, economic and safety verdicts.

## Release candidate 0.26.0 · 1 January 2027 ICT

The staging builds predated the concurrent 0.25.1 release. Reconciled against 09e7468, retaining its engine integrity checks, DPI changes and PDF recovery. Use the dedicated 0.25.1 package (25 parent and 142 child inputs), never repoint a running session. The historical child reported FINISH_FLAG and the new worker reported live with a separate lease. Neither state authorizes graphics input. Verify live status separately at use time. [Upstream and license record](ART-RESEARCH.md).

### Entry points

Use the current verified executable from the trusted desktop or CLI. In the dashboard choose **Art Studio**, select the exact backend, load the JSON plan and run. The dialog shows identity, checkpoint, latest projection, elapsed time and final worker counters. Verify checks existing output. CLI has additional operations. The original zenny_art discovery call takes no arguments. See the current table for other tools. The command protocol is the same for Codex and Claude Code. There is no remote script, upload, host-control or model endpoint.

From this source directory with the installed executable in $exe and approved interpreter in $python, use PowerShell.

```powershell
& $exe art doctor
$plan = (Resolve-Path .\studies\03.json).Path
$pin = (Get-FileHash $plan).Hash.ToLowerInvariant()
$id = (& $exe art plan $plan $pin | ConvertFrom-Json).job
if (!$id) { throw 'Plan rejected' }
$id
& $exe art run $id
& $exe art export $id
```

* In a second terminal use `art status JOB`, `art preview JOB`, `art pause JOB`, `art resume JOB` or `art cancel JOB`. Preview identifies the latest local file. During a render, controls take effect at the next view or frame. Painting stops between strokes or segments. The old 20 and 60 minute deadlines could kill a legitimate render or pause. Inspect the worker identity, elapsed time, CPU, memory, progress and host state. Use abort only for a confirmed stuck worker. Inspect partial output and the claim before any retry. Use art retry for a confirmed cancellation. Cancellation is a request. Inspect the resulting status.
* Each fresh job lives under local application data in ZennyHarnessArt, keyed by a lowercase 32-hex ID. Preserve intent, plan, claimed marker, progress, journal, step images, metrics, final image, editable project and done receipt together. CLI planning binds the exact JSON bytes and engine. Workers validate detailed semantics before construction. A single-use claim, per-session mutex and occupied-host check guard execution. Host pin errors prevent launch. Keep real user documents closed during setup. Do not delete claim markers or restart a claimed job.
* `art replay JOB N` prepares a new plan for the first N logical strokes of a verified painting. Check its ID before running. Source receipt, plan, output and journal must verify. The recipe is re-expanded by the current engine. Keep the corresponding build to reproduce an older recipe. This is not byte-stable across Krita versions. An interrupted job is for inspection. Compare the last verified checkpoint, journal and observed state. Do not assume the last attempted batch completed. Preserve artifacts and prepare an explicit new plan for recovery. No in-place undo or crash resume is promised.
* `art detail JOB X Y W H` writes a fresh crop. `art compare JOB OTHER X Y W H` reports changed pixels inside and outside the proposed correction rectangle and peak channel delta for equal-size verified PNGs. `art sheet JOB` builds one 960×720 contact sheet from four digest-checked renders. Use the returned name under the job folder. Keep existing job outputs immutable. Work on a copy of the KRA or blend file.
* For B07 run studies/arm.json, then plan studies/composite.json with the verified arm job as the optional argument after file and digest. The extra argument carries an exact 960×720 raster to its own layer. The receipt says render-composite. Do not count this as painting from blank.
* For B06 run studies/motion.json, verify export, then run the pinned Blender with `-b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P art_video.py -- JOB_DIRECTORY` from this trusted checkout. The encoder checks the sequence hashes and refuses an existing MP4. Early experimental sequences without the frame hash list cannot be re-certified by the newer verifier. Preserve their original evidence.
* Use `& $python -B art_catalog.py arm` for lazy metadata search. Verify an individual result before reuse. Catalog entries reflect local receipts and grant no rights. Original plans, palettes, procedural assemblies, named materials, pivots, lighting and cameras are versioned here. Keep a local source, creator, license, edit history, digest and parent ID with derived assets. Restore from the exact original snapshot into a fresh directory. No third-party art assets are included.

### Contracts and boundaries

* Version 1 painting uses normalized XY, seed, positive canvas dimensions and named layers, a palette of RGB hex triples, brush width in pixels, opacity and optional affine box. Path vertices take x, y, optional pressure and opacity. Choose line, cubic bezier or spline. Pressure uses paintLine endpoints with per-segment mean opacity. Constant profiles use paintPath. The default native preset is b) Basic-5 Size. Use [painting](technique/painting.md) for per-operation overrides. The image edges clip the projection. Boxes transform placement and allow brush bleed. A polygon selection clips the new work. This does not edit arbitrary pre-existing layer masks. The dry simulator flattens layers and reports that downgrade.
* The v1 pilot used fixed work budgets. See the [resource review](ART-PAINT-150.md) for streaming, memory checks and remaining host constraints. A logical stroke can take several API calls. Use seeded wash, ridge, treeline, pines, haze, hatch, rain and ripples. Load [layout](technique/layout.md), [landscape](technique/landscape.md), [materials](technique/materials.md) or [figures](technique/figures.md) only when relevant. art_studies.py emits new 04–08 JSON files into an empty directory using reusable composition functions.
* The Blender plan uses its own vocabulary in studies/arm.json. Use compose, a character or one of the original studies. Set lengths, finish, views, engine, samples, width, exports and optional design. See [form](technique/form.md) for proportions, profiles, key poses and host constraints. Choose seconds and fps. Omitting fps preserves the legacy 80-frame sequence. Mechanical pivot keys are distinct from a skinned armature. Mesh checks cover material presence, manifold edges and signed volume before modifiers. Reopen checks collection size. Exchange bytes are hashed, with no cross-DCC round-trip guarantee. Keep the OBJ material sidecar.
* New Krita process, private Windows desktop, kill-on-close job, pinned binary, explicit desktop and environment, new document, UUID, active view, HWND, layer, brush, dimensions, color readback and modal checks. No synthetic pointer, clipboard command, screen recording or parent input fallback. Host profiles, other installed plugins, DLLs, fonts and resources remain local trust dependencies. A private desktop shares user privileges and the session. It is not a sandbox or child RDP proof. Run one heavy job at a time. Verify free disk before animation. Storage is retained until reviewed. Do not remove other users' data or work in progress.
* MS_PAINT_NATIVE remains blocked for input. `art paint-probe HWND PID SESSION START_FILETIME_UTC` is a read-only Windows check with a bounded UIA subprocess. Reject ambiguous targets. Test two same-title windows, per-document identity, modal recovery and canvas calibration including move, zoom and DPI before enabling ink. Do not use generic input as a substitute.

### Measurements and acceptance

All times below are individual local observations including startup where host metrics were available. RAM is sampled peak process working set in decimal MB. Outputs and receipts stay on device. L1–8 all started with a new document. They used native Krita brushes without an imported image. These are studies with separate engineering and visual review.

| Level | Logical strokes | Seconds | MB | Visual review and next correction |
|---|---:|---:|---:|---|
| 01 Orbit | 199 | 41.455 | 776 | Clear large-value layout and orbit accent. Secondary texture disappears at small size. |
| 02 Sunrise | 1,112 | 59.007 | 761 | Clear sky-to-water temperature shift. Repeated horizontal marks and weak waves. |
| 03 Sunset lake, revision 2 | 2,990 | 109.741 | 857 | More varied pines and softened ridge ends. Flat hatching, sparse mountain reflections and sail edge remain. |
| 04 Forest stream | 2,328 | 120.428 | 818 | Readable water path and rim-lit stone. Bank ends repeat as scallops. Break up silhouettes and vary rock planes. |
| 05 Rain street | 1,565 | 71.305 | 760 | Strong vanishing point, neon and scooters. Generic facades do not securely establish Saigon. |
| 06 Fictional adult | 206 | 17.926 | 671 | Clear graphic gaze and earring. Flat cheek planes, abrupt hair edge and simplified anatomy. |
| 07 Armored figure | 784 | 42.340 | 727 | Halo, pointed vault and joint colors read well. Hands and lower armor need articulation. |
| 08 Battlefield | 2,162 | 97.945 | 785 | Strong scale contrast. Repeated round smoke and rigid duplicated stances need variation. |

The prior owner-supplied lake baseline was inspected locally in a reduced preview. Banding, symmetrical dark slopes, regular trees and a small sail were visible. The first new L3 attempt produced 2,643 strokes in 122.419 s with blunt ridge ends. Revisions changed taper, branching and composition. Maximum row-mean jump fell from 91.58 to 77.93 across the two new studies. This is a coarse contrast observation with multiple variables. It cannot establish perceptual quality. The second run paused around stroke 194, rejected a duplicate launch and resumed. Local evaluation checks projection change, value range, dominant bins, row steps, layer order, lossless PNG readback and KRA archive integrity. Semantic quality, excessive repetition and missing effects still need visual review. Revisions used fresh plans. Regional editing in an existing KRA remains open.

| 3D check | Observed scope |
|---|---|
| B01 | Blender 5.3.1 saved, cleared and reopened a 576-vertex torus with a custom property. Cold CPU Cycles 3.769 s and Eevee 13.916 s for this probe. |
| B02–03 | Articulated arm with machined bevels, bearing subtraction, layered casing, 125 visible meshes, 133 objects, four views and GLB/OBJ/FBX. Integrated run 30.778 s, 974 MB. |
| B04 | Original Sentinel, 275 visible meshes, 297 objects, four views, 25.238 s worker study. Legible enamel, ceramic and gold. Claw overlaps pelvis in projection and crown margin is narrow. Check interpenetration before rig acceptance. |
| B05 | Arm hero trial CPU 8.354 s vs oneAPI requested and enabled 22.685 s. Arc enumerated. Actual kernel attribution unverified. Favor CPU for these small drafts. Sample counts, startup and thermal state matter. |
| B06 | 480×360, 16 fps, 80 frames, 135.353 s, 545 MB. VSE encode about 3.08 s. H.264, 5 seconds verified. Blender required VIDEO media type. Projected bounds across 80 poses x 0.234–0.747, y 0.115–0.922, maximum angular step 1.869 degrees. These checks omit collision detection and swept volumes. |
| B07 | Verified Blender render to a separate Krita layer, six overlay strokes, PNG and editable KRA, 8.295 s, 601 MB. |
| B08 | Second process changed enamel on a copy. Original digest preserved. Object hierarchy, vertex and transform signature matched after reopening. |
| B09 | Provider-independent CLI and stdio discovery. Direct device execution through Codex. No separate Claude Code Art Studio acceptance. |

Matched 480×300 batch of 1,000 logical strokes, 250 per checkpoint. Use `& $python -B art_benchmark.py $exe`. The runner makes three CLI calls per engine including separate verification. No model, image transport or UIA calls inside either worker. Caller-side model calls, tool traffic and tokens were not instrumented. Four local checkpoint images each. Krita 55.587 s wall, 51.921 s CPU, 669 MB, 1,307,439 bytes of collected evidence. Dry simulation 0.710 s wall, 0.640 s CPU, 21 MB, 911,672 bytes. Different visual models and editability. No comparable 1,000-stroke CUA or prior Zenny native path was available. No savings or quota percentage is established. No paid API, external generation or recurring dependency.

### Test, install and continue

Run `python -B art_test.py` for deterministic expansion and dry media tests. Supply the trusted EXE for CLI tests. Windows CI also runs mcp_test.py. The tests cover bad digests, extensions, IDs, payloads, duplicate keys, unsupported operations and budgets, deterministic output, premature control, missing interpreter in the portable build, verified replay, crop and compare on the bound build. Keep existing Windows dashboard and deployment checks. One short dry job wrote its PNG before host metrics failed. Status correctly reported RECONCILE. A fresh test passed. Guarded process sampling against exit races and made unavailable resource values nullable. Check ownership and receipt state before retrying a test.

Install from the verified Git tree with [the existing installer](README.md#device-entry-point-and-report-handoff), same pinned interpreter, current three manifest/backend pins and worker ID. Use the same line endings for the plugin and embedded sources. Discover installed Krita 5.3.5 and Blender 5.3.1 under Program Files or give the exact local executable in krita.path or blender.path under ZennyHarnessArt. The executable pins in Art.cs still apply. With Krita closed, install zenny_art.desktop into the user's Krita pykrita resource directory. Create its zenny_art child and copy art_krita.py as __init__.py and art_plan.py unchanged. Enable Zenny Art Studio through the Python plugin manager. Never replace an unknown plugin or reset an existing profile. Two early resource-override probes timed out. Standard PyKrita discovery succeeded. Doctor checks files, actual execution proves activation.

Keep a verified prior EXE, package, attribution and plugin backup. For rollback use install.ps1 with -Directory, -Rollback and -ExpectedSha256 from the independent previous-image receipt, then run deployment_audit.py and status. A side-by-side installation also permits returning to the prior verified directory. To uninstall the plugin disable it in Krita, exit, remove only the matched descriptor and its own module directory, or restore the prior copies. Keep project data. No new service requires shutdown.

Handoff for either client starts with the installed version, `art doctor`, `child reliability-status`, local catalog and `art export JOB` for the selected artifact. Recheck the pinned source and PR head. Do not replace a live package or repeat an uncertain job. Further evidence needed for worker loss, child expiration, two Paint windows, mid-stroke focus, resize, closed or frozen documents, stuck dialogs, unsaved work and long sessions. Parent foreground counters changed during several studies, and clipboard sequence changed during L4. No clipboard contents were accessed. Causation and zero-interference are unproven. Remaining 3D work includes texture and UV exchange, sketch planes, multi-pass compositing, Geometry Nodes, subdivision, physical simulation, linked asset management, stronger topology and collision tests, true perspective review and adaptive quality. Production and visual acceptance remain partial.

## Reference-guided corrections (optional source tool)

From this directory with NumPy, OpenCV and Pillow, run
`python -B art_retouch.py target.png current.png corrections.json`.
Use aligned opaque RGB views with the same framing and color space. Use a fresh
filename. Identical views produce no file. Run the resulting plan with the
existing art plan/run/export commands above. For a tighter pass try
`--widths 10 4 --count 24`. Count is per brush width. Existing v1 plan
limits apply. Run `python -B art_retouch_test.py` for synthetic checks.

This is a separate Krita study. Copy only Value and Chroma into the original
at the same coordinates. The white Background in the exported PNG hides
the study underneath. Inspect the result at thumbnail size and at actual
size. Toggle Value to assess the light masses and Chroma to assess color.
Keep intentional deviations. A smaller numerical error need not improve
a painting. Seeds exclude unchanged pixels but brush footprints may cross
a boundary. This is not a masked edit. The reference is never modified.

Independent implementation using published ideas, no upstream source or
art copied. [PainterlyBrush](https://github.com/rgcesar/painterlybrush)
motivated coarse-to-fine error placement and tangents. Here each mark uses
two short traced arms and a shared coverage mask. [ArtKrit](https://github.com/doodlelab/ArtKrit)
inspired separating value and color review. Check composition first.
For vector work [Draw Better SVG](https://github.com/arlinamid/draw-better-svg)
suggests judging at delivery size. For 3D use the silhouette review in
[BlendSmith](https://github.com/brianchenanimator/blendsmith) before adding
surface detail. For game VFX compare a still and a moving view in the
[Godot particle demo](https://github.com/godotengine/godot-demo-projects/tree/master/3d/particles).
Check if the player's action remains readable through the effect. These
are review techniques, not installed third-party skills.

For an editable vector layout, spectral palette, Blender blockout and interactive Godot contact test, see the [dock study](scene_study/README.md).

### Local art direction and delivery

Use [production](technique/production.md#variable-ink-and-paragraph-balance)
for expressive paths and balanced live type, [figures](technique/figures.md#editable-game-expressions)
for animated game expressions, and [comparison](technique/comparison.md#find-a-change-and-preserve-the-decision)
for region evidence and lesson retrieval. The Dashboard recipe picker, art
produce and zenny_art_produce share vector and compare. Character tracks
use normal Blender plans. New fields are optional. Preserve the original
plan, source and rejected versions when making a correction.
