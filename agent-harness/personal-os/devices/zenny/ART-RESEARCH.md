# Art Studio 1.4.1 · mechanisms and provenance

See the [1.5 source review and disposition](ART-RESEARCH-150.md) for the latest reinspection.

PR #268 (7306716) added reference-guided corrections. PR #270 (96304e8)
coupled the dock SVG, pigment, mesh and contact exercise. PRs #271 and
#272 already cover Material Maker 1.8 startup and grouped Windows shortcuts.
Keep their implementation. The following specialist records map each
sampled upstream revision to prior coverage, license, adoption and test scope.

- [Painting, masks, SVG and pigment](technique/painting.md#research-evidence)
- [Form, rigs and procedural construction](technique/form.md#source-audit-and-decisions)
- [Game feedback, cameras, effects, audio and web review](ART-PLAY.md)
- [Asset workflow](technique/assets.md) and [visual judgment](technique/direction.md)

## Asset and perception audit

| Pinned source | Inspection and decision |
|---|---|
| [Poly-Haven/polyhavenassets](https://github.com/Poly-Haven/polyhavenassets/tree/014da32f2e3a3ac81782451c802efbdc5a00de93) GPLv3 license file | pull_from_polyhaven.py, resolution_switch.py and test_download_stream.py distinguish placeholder, hash mismatch, interrupted transfer and resolution. Implement one selected variant, related files, checksum verification and temporary staging in art_assets.py. No bulk library, addon updater or partial transfer resume. |
| [Poly-Haven/Public-API](https://github.com/Poly-Haven/Public-API/tree/ff96508111013b5cf267c6aace12dc016510a39e) AGPL-3.0 server, CC0 assets | routes/search.ts and files.ts, parity checks and [API terms](https://github.com/Poly-Haven/Public-API/blob/ff96508111013b5cf267c6aace12dc016510a39e/ToS.md). Use public endpoints on request with a named user agent and visible provider. No Fastify, Firebase or model dependency on device. |
| [RodZill4/material-maker](https://github.com/RodZill4/material-maker/tree/bc8ed144edba4229d50913ad485664b7bc40b6af) MIT core | gen_export.gd, material_export.gd, project autoloads and GUT document tests. Reuse MaterialMaker.cs and material_start.tscn for trusted graphs. art_surface.py connects separate maps through named sockets, packs a new blend and writes GLB. A graph may have other terms or dependencies. art_assets.py now retrieves a selected example with its notice and verifies Git blob hashes. |
| [opencv/opencv_contrib](https://github.com/opencv/opencv_contrib/tree/b0b0465381d21c685d26b32c85cece92b59ad8a6) Apache-2.0 | staticSaliencySpectralResidual.cpp reconstructs a map from frequency residuals. Independent variant in art_direction.py with reflected boundaries, centered lightness, NumPy FFT and comparisons inside and outside a chosen region. Retain Lab and gradient views. Avoid an extra contrib build or a machine taste score. |
| [google/fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/abel) per family | Verified Abel and Matthew Desmond's reserved name in OFL.txt. Fetch one OFL font together with its notice, match Git blob identifiers, then cache SHA-256. No font collection mirror. |
| [blender/blender](https://github.com/blender/blender/tree/c35d17966fd05539ba55575f70ab0ab8902bbff1/scripts/addons_core) reviewed modules GPL-2.0-or-later | Rigify and Node Wrangler ship as core add-on sources at this revision. Check availability in the actual host before installation. The [extension index](https://extensions.blender.org/api/v1/extensions/) listed Bool Tool 2.1.0, F2 1.8.5, TinyCAD 1.3.3 and MPFB 2.0.18 (GPL-3.0-or-later). Availability only. |
| [audacity/audacity](https://github.com/audacity/audacity/tree/22b01d1d1caefa612066fc2e6b281cf2c4a564f7/au3/modules/import-export/mod-lof) GPL application with component terms | ImportLOF.cpp resolves relative filenames and per-track offsets. Write independent LOF files from selected PCM cues in art_media.py. Use explicit exported WAV for the game. No background control server. |
| [LMMS/lmms](https://github.com/LMMS/lmms/tree/66f72b7bd7624d5db72f7aa5d81334aaa8cff578) ProjectRenderer.cpp GPL-2.0-or-later | ProjectRenderer, CMake targets and AudioBufferTest distinguish offline mixing, output codec and buffer tests. Optional for piano roll and sequencing. No install needed for these effects. Keep bundled demo tracks and samples out. |
| [some1else/perceptualab](https://github.com/some1else/perceptualab/tree/705f7bf39493c7f7601b1df3330904166fa64707) no license located | src/App.js interpolates HCL using chroma-js. Knowledge only. Use measured Lab groups and retain the existing pigment dependency for mixtures. |
| [Procedural Materials Blender Addon](https://github.com/Abin-S-Yaseen/Procedural-Materials-Blender-Addon/tree/673a6d8d540c1d1c2dfd34293b656cdc5ba92085) no license located | main.py targets Blender 3.4, uses Musgrave and numeric shader inputs. Reject direct install because current socket layouts differ. |

[ambientCG](https://docs.ambientcg.com/license/) assets are CC0. The
[Quaternius animation pack](https://quaternius.com/packs/universalanimationlibrary.html)
also states CC0. Check [OpenGameArt](https://opengameart.org/content/faq),
[Krita packs](https://docs.krita.org/en/resources_page.html) and
[graph terms](https://www.materialmaker.org/materials) individually. The earlier cloud Kenney request returned 403. Zenny resolved Space Kit,
Universal Animation Library and a Krita brush topic through their public
pages. The 1.4.1 adapters implement file selection and retrieval for
supported free Kenney packs, public Quaternius files and named Krita
attachments. See [asset sources and licensing](technique/assets.md).
Store editions and files without a supported public attachment keep the
publisher selection path. Zenny downloaded
the OpenGameArt rock tile and upstream Material Maker bricks example,
then recovered both by offline digest checks. No pack or brush is bundled.

## Execution boundary

Cloud Linux sampled the public catalogs, cached a Poly Haven map and HDRI,
an ambientCG ZIP and an OFL font. A wood swatch went through Blender and
Godot. The first gray thumbnail lost the silhouette. Retained the grain and
changed camera fill, key, rim and backdrop. Inspect the shadow for sampling
noise. Tested Inkscape rasterization, FFmpeg/FFprobe video and audio, and LOF
generation. For the subsequent Windows tests, including device versions,
extensions, native rendering and audio limits, see the
[installation record](../ZENNY.md#art-studio-130--release-work).
Personal assets, generated projects and prior versions stay outside Git.

# Art Studio upstream review · 1 January 2027 ICT

Read-only source review. No upstream code, example artwork, presets, packages, trained weights or source notices were incorporated. All adapters and study plans here were written independently. REUSE refers to host APIs and our existing primitives. ADAPT refers to workflow design. These pins identify reviewed snapshots, not installers. Licenses below cover declared direct dependencies and selected extras. A future vendor must audit the resolved lock, binary payloads, resources, attribution and distribution terms again.

## [MS Paint MCP · Ahmed Al Wahaibi](https://github.com/wahaibi0/ms-paint-mcp/tree/5c5b36ba483ff63f0597c88542db08c26e7e0f97)

5c5b36ba483ff63f0597c88542db08c26e7e0f97 · 25 October 2026 · MIT. Windows 11 desktop, Python >=3.12, uv.lock, mcp[cli] >=2.3 (MIT), Pillow >=13 (MIT-CMU), pywinauto >=0.6.9 (BSD-3-Clause). The local pinned Pillow 12.3 does not meet that floor. An stdio tool can still operate on the real foreground and expose unintended pixels. No upstream process was installed.

* REIMPLEMENT observation in ArtPaint.cs. [server.py](https://github.com/wahaibi0/ms-paint-mcp/blob/5c5b36ba483ff63f0597c88542db08c26e7e0f97/server.py#L59) selects a Paint frame and checks foreground. Starting at 168 and 229–301, the image group, CanvasSizeTextBlock, hover coordinates and pixel centers inform calibration. Bind the supplied HWND, class, PID, start time, thread and session. Reject a disabled, hung, background or popup owner. Run the image lookup in a disposable worker with a deadline. Report DPI and bounds only. A title, a matching rectangle or DPI alone cannot identify the document, zoom or scroll.
* REJECT the Edit Colors workaround at lines 356–400 for unattended input. The documented hang during modal accessibility traversal fits a blocked provider. No local deadlock trace establishes causation. A sampled blue button and hex offset can move. Sending Return or Escape could affect another dialog. Abandon the observer on timeout, leave the user window alone and reobserve only after resolution. Never enumerate the modal subtree.
* DEFER strokes, zoom, view and save around 401, 445, 507 and 517. pen.py emits synthetic PT_PEN packets in screen coordinates with constant full pressure. Neither pointer routing nor cancellation can atomically bind the destination document. smoke_test.py can discard changes. record.py grabs window pixels and overlays. REJECT those live actions. ADAPT the order of value masses, thin edge accents, clustered irregular silhouettes and depth cues in LESSONS.md and challenges/brushlib. The challenge examples informed evaluation only.
* Target Paint 11.2609.441.0. The existing Feedback and child routes do not bind an art document. The live child lease and prior Notepad tests cannot guarantee this behavior. No Paint action or destructive reproduction was attempted.

## [AI Brush · neokrasav4ik](https://github.com/neokrasav4ik/aibrush/tree/68537f9feee6dd58c2be62808a2718dfd9d3c4b9)

68537f9feee6dd58c2be62808a2718dfd9d3c4b9 · 31 December 2026 · AGPL-3.0. ВЕРСИЯ separately records 8ab316750be8103d6ff59bbdf3985f96e56d47a9. NumPy >=2 and SciPy >=1.10 use BSD-3-Clause with additional binary notices. Pillow >=10 uses MIT-CMU. On this Windows CPython 3.15.2 installation NumPy 2.5.5 and Pillow 12.3 were present. SciPy was missing. No compatibility or timing claim for upstream on this machine.

* движок/README_ПОЛЬЗОВАНИЕ.md, СПРАВОЧНИК.md and справочник/01 describe Холст with pixel size, ground, pixels per mm and optional journal, Кисть.из_файла, then a мазок with path, force and seed. кисть/журнал.py records substrate, grain, underlay, dirty brush state, cleaning, loading, layer, pressure, time and seed in JSONL. повтор.py and повтор_* can reconstruct at a different scale. Inspect примеры/цикл.py and нож.py for setup and knife handling. Examples provide evidence of API use. A complete automated acceptance suite was unavailable in the inspected tree.
* OPTIONAL separate evaluation of oil, wet pickup, relief, individual hairs, texture, palette knife, charcoal, pastel, pencil and sanguine. Gouache, acrylic and watercolor remain roadmap items. DEFER installing the dependency stack until isolated Windows builds and a pinned closure are verified. REJECT accepting arbitrary paths and internal serialized IPC from plans. Pickle in internal variants is unsafe across trust boundaries. No service or upstream code executed.
* REIMPLEMENT only elementary ideas independently in art_physical.py. Each path has a perpendicular bundle of bristles, randomized load, pressure, depletion with distance and seeded substrate grain. This is a dry RGB surface. There is no oil diffusion, material transfer or relief. See the [measured study](ART-STUDIO.md).
* [AGPL sections 5, 6 and 13](https://www.gnu.org/licenses/agpl-3.0.en.html) address conveying modified versions, corresponding source for non-source forms and a source offer for users interacting remotely with a modified version over a network. A separate process alone does not determine whether a combined program is covered. Keep any future upstream evaluation isolated, retain the license and notices and review actual linking, IPC, distribution and remote access before integration. No AGPL code is bundled here.

## [KritaPilot · project contributors](https://github.com/jowinjohnchemban/kritapilot/tree/8a72d0bb7e7d6a6f2da036161ea006bb6fbb189c)

8a72d0bb7e7d6a6f2da036161ea006bb6fbb189c · 22 November 2026 · MIT. Python >=3.10, mcp >=1.9 (MIT), uvicorn >=0.30 (BSD-3-Clause), Hatchling (MIT), optional pytest (MIT) and Anthropic SDK (Apache-2.0). Krita's embedded Python and Qt are distinct from host Python.

* src/kritapilot/server.py near 843 batches up to 200 tool/argument entries. bridge_client.py uses newline JSON with id, token, method and params over a local socket with a discovered port and connection/response timeouts. REJECT the socket, token and config lifecycle, automatic installation/update paths, chatbot, analytics and external providers. These extend the trust surface beyond painting.
* ADAPT native brush invocation in plugin/pykrita/kritapilot_plugin/handlers.py near 1447. Pressure is supplied per segment to paintLine. For constant paths use paintPath. Inspect export near 493, snapshots near 642, groups, masks, history.py backups and analysis.py. A history entry alone cannot prove native undo. REUSE the installed Krita API, new document and root node UUID, named layers, readback, projection, PNG, KRA and current brush preset checks. DEFER mask/clipping and undo on arbitrary existing projects.
* scripts/smoke_krita.py and scripts/paint_sunset.py exercise a running GUI. examples/galilee_dawn.py mixes vector and procedural techniques. Distinguish such work from blank-document native painting. Our adapter needs no server and schedules no painting in ordinary sessions. Treat other enabled plugins and the local profile as trusted, outside the executable digest.

The GitHub issue queries for the three repositories above returned no open entries during the review. This is a snapshot, not a reliability finding.

## [MCP for Blender · ahujasid and contributors](https://github.com/ahujasid/mcp-for-blender/tree/b4b723bbe1f26c3c24ac14802c31eabddc50b0d9)

b4b723bbe1f26c3c24ac14802c31eabddc50b0d9 · 29 December 2026 · 2.7.1 GPL-3.0-or-later. The original blender-mcp URL redirects here. Earlier MIT terms through 2.3.4 do not apply to this snapshot. mcp >=1.26,<2 (MIT), httpx (BSD-3-Clause), setuptools (MIT). Add-on plus Python bridge requires a running Blender, port availability and a matching protocol.

* ADAPT compact scene/object inspection and smoke-test ideas. REJECT addon.py telemetry consent logic around 1277, socket handling near 1601 and general execute_code near 1875 with exec near 2686. Check [updater issue 519](https://github.com/ahujasid/mcp-for-blender/issues/519) and [error reporting issue 507](https://github.com/ahujasid/mcp-for-blender/issues/507). An updater can replace reviewed files. An acknowledgement cannot substitute for inspecting the result.
* REUSE Blender's [background arguments](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html) and [Python API](https://docs.blender.org/api/current/). Start with factory settings, scripts in opened files disabled, offline mode and an explicit embedded worker. No arbitrary source, remote assets, imported add-on or MCP execution endpoint. The cold-start cost buys a fresh scene and a clear exit boundary. Reopen only a known local output with its expected digest.
