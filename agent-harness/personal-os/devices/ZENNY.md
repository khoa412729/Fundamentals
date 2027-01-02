# Zenny Harness | Unified Windows application

## Operational baseline

**1.5.0 · Art Studio production, Windows workspace and Material Maker**

[Release checks](#art-studio-150--release-work) cover the main Windows session.
Keep the 1.4.1 EXE, matching Krita plugin and shortcut backups for rollback.

The [Material Maker integration](zenny/README.md#material-maker-18) shares one exporter across
the toolbox, CLI and full local MCP. Keep the older 1.1.2 workspace.

The [desktop workspace](zenny/WORKSPACE.md) replaces the fixed dashboard.
The same executable retains CLI and scoped MCP operations. Use the
[quick guide](zenny/README.md) and check the live child session before use.
Preserve 1.0.0 as the pre-redesign rollback and retain the earlier recovery images.

The owner closed foundational development and adopted the
[0.27.0 feature set](#installed-0270) as 1.0.0. Use the dashboard, CLI and
scoped MCP tools for ordinary Windows work. Maintain these paths for
regressions, compatibility changes and concrete requests. The evidence
tables below describe the tested scope and limits of earlier builds.

* [Install or roll back](zenny/README.md#installed-session-and-upgrade)
  beside the dedicated worker. Keep 0.27.0 as the rollback image. Continue
  using the existing interpreter, worker, session and archived history.
  A version change never authorizes replay of a stopped or uncertain job.
* Before child work, check identity, lease, heartbeat and pending work with
  the installed CLI. Windows may show a package access warning at sign-in.
  Keep Windows permissions unchanged when checking for the known dialog.
* Use [Art Studio](zenny/ART-STUDIO.md) on demand. Native exports have
  passed with foreground changes of uncertain origin. Paint input,
  graphics in the child session and long unattended runs remain unverified.
  Retain prior workflow evidence and recovery files.
* Review any new problem against the [acceptance scope](#current-acceptance-scope).
  Routine maintenance does not require restarting long tests or opening a
  new development phase.

30 December 2026. Owner direction replaces the diagnostics-only UI plan. Deliver one Windows application analogous to POCO Harness, with Windows-native implementation and independent versioning. One product and installation, with shared operations for GUI, CLI and eventually MCP. A single product may still use separate processes for isolation, installed developer tools and long tasks.

## Child session recovery

**Sign-in verified on 1.4.0, 1 January 2027 at 21:17 ICT.** After the owner
opened Zenny Child, the viewer recorded connection and login and moved to the
background. The startup check dismissed one matching dialog with none remaining.
Windows placed the worker in the child session identified by the viewer and task,
separate from the parent. Four CLI checks over 37 seconds reported `READY`,
matching identity, an idle worker, a denied listener and zero pending or unresolved
jobs. Heartbeat age ranged from 0.62 to 3.14 seconds. The last check showed
6,933 seconds of lease remaining. Recheck before use and reuse a healthy session.
No application job was dispatched during verification.

### Earlier startup attempts

On 1 January 2027 the installed 1.3.0 launcher stopped at `Previous session needs review`.
The admin receipt showed restoration and successful logoff but lacked the host finish
signal. The viewer recorded user close and disconnect, the worker stopped gracefully
and the task was deleted. The live OS check found no child, launcher, host, worker or
matching task. Child access was disabled, the listener denied and both job counts zero.

After verifying the installed package, the operator rechecked closure under the launcher
lock and preserved all eight lifecycle files in a private archive with matching hashes.
No job moved or ran. Keep the original `host_finished=false` as evidence. A missing
signal alone cannot establish closure. If the OS and receipts disagree, reconcile
the actual session and jobs before retrying.

The next start reached Windows sign-in. After 145 seconds it returned
`NO_READY_CHILD` with no login, registered task or worker. Only the expired viewer
was stopped after checking process ancestry and OS state. The launcher exited
without signaling the waiting watchdog. The operator recorded and signaled the
verified exit separately. The watchdog reported `RESTORED`. Independent checks
confirmed disabled child access, denied listener, no child or trial task and an
empty queue. All six lifecycle files were archived with matching hashes. The CLI
correctly reported `BLOCKED` while stopped.

### Starting a session

For an owner-requested start, use **Start → Zenny Child** on Zenny when ready
to sign in. The optional shortcut targets the versioned `Start-ZennyChild.ps1`
and passed argument readback and a separate `-CheckOnly` preflight. Recheck this
versioned target on upgrades. Leave its PowerShell window open. Complete Windows
consent and sign-in locally within the login window.
Before dispatch, use [the CLI](zenny/README.md#installed-session-and-upgrade)
to confirm a live idle worker, matching identity, fresh heartbeat, sufficient lease,
denied listener and clear queue. The main window and login prompt do not prove readiness.

## Studio Local client · 1 January 2027

The [private plugin client](zenny/ART-STUDIO.md#earlier-desktop-commander-local-integration--studio-plugin-142)
reuses Desktop Commander Local 0.3.9 and Harness 1.4.1. Both Windows client
configurations selected the same stdio entry. A cloud-initiated device test
discovered 25 Local tools, checked the executable, exported a 147-stroke
wet study and verified a separate 65% layer revision with an unchanged
source ORA. This exercised the protocol directly, outside a model turn.

A separate owner-requested child test used the signed-in user's Windows
interactive session. Check worker identity from the parent. The same
parent-oriented check inside the child returned identity false. The
parent verified the worker before and after. Inside the matching session
the UI test rendered eight pages, a fresh wet job exported the same ORA
digest and the Physical Paint window title and process matched. No input
was sent to the parent. The temporary launch registrations were removed.
This does not add a general graphics launcher to the child worker.

## Art Studio 1.5.0 · release work

**2 January 2027 · Speech and full-body transfer.**
[PR #289](https://github.com/khoa412729/Fundamentals/pull/289) passed
[three checks](https://github.com/khoa412729/Fundamentals/actions/runs/53229496299)
on 5351a84 and merged at c0f577a with the same tree fd89a8c. Installed
1.5.0 r7 beside r6, verified the rollback copy, shortcuts and Local binding.
The temporary child retained its own image and stayed ready. The existing
private plugin 1.5.5 read back with its updated pin. Codex and Claude Code
used the local MCP to inspect the same anonymous comparison. Both preferred
the inset eyes and continuous lip edges. Regional recall recovered the choice
and proof observations. This was an agent decision for one portrait.

Blender 5.3.1 and MPFB 2.0.18 transferred 52 joints from a packed source
and exported 72 frames with ten keyed expression channels. Godot 4.8
played the three-second GLB with 53 bones. Maximum ankle travel over
73 sampled positions was 0.315 mm after transfer. A second shot used the
verified Blender export as its motion parent and resumed after pause.
Both deliveries passed FFmpeg and FFprobe video and speech checks.
An independent Inkscape correction preserved every pixel in a protected
text rectangle. Two quieter alternatives removed the same edge warning.
Only one retained a distinct wave silhouette at small size.

See [figures](zenny/technique/figures.md) and [critique](zenny/technique/critique.md).
This evidence covers timed cues on stock topology and a controlled source
rig. Review new skeletons, clothing clearance and the mouth seam in motion.
The speech test used prepared phoneme timings. There is no automatic
transcription dependency.

**2 January 2027 · Installed art direction refresh.**
[PR #287](https://github.com/khoa412729/Fundamentals/pull/287) merged at
b29ef4a after [three green checks](https://github.com/khoa412729/Fundamentals/actions/runs/53224257487)
on 062ae26. Both trees match 2cb5a86. Windows verified the side-by-side
1.5.0 r6 build and r5 rollback, the four current shortcuts and local
Commander readback. The live temporary child retained its own r5 bindings.
The private skill 1.5.4 was read back with its corrected image pin.

Inkscape 1.4.4 rendered a Vietnamese phrase with four variable-width
outlines through the CLI. The local MCP created and returned an aligned
FLIP board from two 4K revisions. All 43,424 protected eye pixels matched.
Recall recovered the selected input and region measurements. Blender 5.3.1
with MPFB 2.0.18 exported only the three selected facial shapes. Godot 4.8
played the five-second clip with 53 bones and 38 skinned meshes. This covers
stylized motion. Lip contact, face proportions, dense lettering and the
silhouette of abrupt stroke joins still need visual review per work.
See [recipe guides](zenny/ART-STUDIO.md#local-art-direction-and-delivery).

**2 January 2027 · Production and Child.** PRs #284 and #285 passed the
three CI checks. Windows verified a comparison of two 4K revisions with a
style reference, protected pixel readback and retrieval of the linked lesson.
The local MCP has 55 tools including zenny_art_inspect. Inkscape rendered
Vietnamese type in a poster and square with shared styles. Blender 5.3.1
rendered a posed MPFB and Rigify figure. A separate rigid asset retained
a three-second clip through reduction and 91 collision proxies matched five
poses in Godot 4.8. FFmpeg delivered a five-shot edit. Snapshot restore
matched 19 selected files. See [visual decisions](zenny/technique/taste.md).

After local sign-in the child saw no further nested session. The repaired
route verified the active connection, viewer and existing parent proof,
exported 147 wet strokes, inspected the export and reopened Physical Paint.
The installed build repeated inspection and editor readback. No foreground
switch was sampled on the parent or clipboard sequence change observed.
Use the matching dedicated package for a temporary lease. A different
package may report offline at the same time. Recheck before any start.
This run does not establish a full lease, recovery or arbitrary app control.

**Device checkpoint · 2 January 2027 ICT.** PR #282 at 3509e06, CI
53169208718. Side-by-side install, matching LF PyKrita resources, 25 parent
and 142 child pins, child launcher preflight, four shortcuts and eight
Dashboard pages checked at 192 DPI. CLI and full MCP verified two successive
layer edits and an editable soundtrack. Desktop Commander Local 0.3.9
reported 25 tools and exported a wet job. A Windows Codex turn read the
private Studio 1.5 skill and invoked zenny_art_revise on a 4K derivative.
The next Local edit referenced that output. A later authorized Claude Code
turn loaded the art-studio skill and used zenny_art_revise on the Local
result. Independent ORA readback verified the parent digest, unchanged
layer pixels and revised opacity. Audacity 4.0.2 opened a copy of a
three-track AUP4 on a non-input desktop and exited normally after its
welcome dialog closed. Native readback does not establish listening quality. Keep private
logs and art outside Git. This check establishes no general model access.

Seven Godot gameplay captures ran on a private Windows desktop. Material
Maker to Blender to Godot preserved three 512 px PBR maps. The repaired
Krita plate ran with the catalogued Ballpoint preset and cover scaling.
No foreground or clipboard change was observed during those desktop tests.
At the earlier release check Child was stopped. The worker's reliability snapshot evaluates
identity relative to the parent. Use [parent preparation and child
verification](zenny/technique/production.md) for the same live process.
Synthetic session checks do not establish live child operation.

[Production](zenny/ART-STUDIO.md) · [Upstream review](zenny/ART-RESEARCH-150.md).
Windows staging on the 225H verified 3,840 × 2,160 dry paint (5,898 strokes,
114 s), a 60-frame 20 fps Blender sequence (214 s), MPFB with Rigify, a
second native Krita pass, vector proofs, editable audio, FFmpeg delivery,
a 512 px Material Maker graph and a Night Ferry Windows export with pack replay.
Retain 1.4.1 with its original plugin and verified bindings. Keep older
receipts with absent metrics or frame hashes unverified. Follow up on child
graphics after authenticated sign-in, native audio round trips, rig acting,
mesh derivatives and general playability beyond geometric preflight.

## Art Studio 1.4.1 · release work

1 January 2027 ICT. Built from 3a3047e and installed beside 1.4.0.
Both images and runtime manifests verified. The child session kept its
existing worker. Its heartbeat and identity were checked separately.

- Windows ran 45 Python tests, 11 CLI tests and the scoped MCP check.
  An overlapping render first returned busy. The job remained planned
  and the sequential test passed.
- CLI and local MCP created separate layer revisions from dry and wet
  jobs and editable two-track projects from Signal. Verified the output
  hashes and unchanged job exports. On Windows the Physical Paint
  editor displayed four layers and Audacity 4 showed Impact and Signal.
  Linux Audacity 4.0.2 retained a mute edit after save and reopen.
- The catalog cached a Kenney ZIP, a Quaternius FBX and its license
  from a pinned public CC0 mirror, and a Krita Artists brush preset.
  The original Drive request hit provider quota. Keep source-specific
  limits and attribution with the downloaded files.
- The private ChatGPT plugin uses the existing device bridge. The
  installation has no new remote listener or background service.

See [operations and tests](zenny/ART-STUDIO.md) and [recovery](zenny/README.md#installed-session-and-upgrade).

## Art Studio 1.4.0 · release work

[PR 277](https://github.com/khoa412729/Fundamentals/pull/277) at 68d7802
matched the Git tree of merge 8298ebc. Windows built and provisioned a
separate installation. The current and rollback runtime manifests matched
25 parent and 142 child files each. The Krita pair and two main shortcuts
were each switched, restored and switched again. Keep their private backups,
the 1.3.0 installation and earlier recovery files. See the
[upgrade sequence](zenny/ART-STUDIO.md#specialist-routes-and-recovery).
The optional Child shortcut has its own backup. Its verified viewer passed
check-only migration. At release time the worker was stopped with zero pending
or unresolved jobs. See [the subsequent sign-in check](#child-session-recovery).
Reboot and unattended operation remain unverified for this release.

| Main session on Zenny, 1 January 2027 ICT | Evidence |
|---|---|
| Dashboard and clients | Both shortcuts launched 1.4.0. Eight pages rendered at 192 DPI. The Vietnamese UI ran the 147-stroke wet example and produced the same layered ORA hash as CLI. Scoped Codex app-server and Claude Code each completed a 202-stroke job. Nine guides, asset search, offline lookup, PNG readback, prepare, plate, derive, note, recall and related ran via stdio. Cloud chat used the existing device bridge. No dedicated ChatGPT connector was installed. |
| Art review | A rectangular grade left a visible halo. After inspecting the result, a fitted polygon changed 5,968 pixels and none outside its mask. Compared original, rejected and revised crops. Krita glaze preserved the outer selection. Spectral.js and Inkscape supplied a new emblem to Krita. A mismatched canvas failed on the Blender handoff. A fresh plan matching the 480 by 360 render succeeded. |
| Hosts | Blender 5.3.1 loaded all eight previously installed extensions. Runtime probe passed. An edited arm reopened with matching geometry. Godot 4.8 verified blink and animated wrist and load travel in two five-second GLBs. The character has simplified fingers, rigid hair and no automatic IK/FK pose matching. The pendulum is a small-angle approximation. |
| Performance | On the same 640 by 480 Cycles scene at eight samples, CPU took 4.08 and 2.83 seconds, Arc 130T oneAPI took 7.73 and 2.11 seconds. Keep CPU as the default. A candidate oneAPI job rendered 80 frames at 384 by 288 in 103.57 seconds including job overhead. FFprobe verified 16 fps and audio. These short samples do not establish sustained throughput. |
| Interchange | Material Maker 1.8 passed both exporter tests. Chrome loaded the offline Three.js viewer, paused, orbited and toggled wireframe. Signal captured launch, pickup, impact, boost and completion on Arc. The Windows export ran headless for 90 frames. Audacity 4 opened the stereo effects mix. A separate Godot replay using the mix passed. Native multitrack automation and listening quality remain unverified. |

Use [Art Studio](zenny/ART-STUDIO.md) for the current studies and
[research record](zenny/ART-RESEARCH.md) for upstream decisions. The wet
model runs inside the local art worker. No separate Physical Paint application
was found on this installation.

## Art Studio 1.3.0 · release work

[Art Studio](zenny/ART-STUDIO.md) · [Upstream review and reuse](zenny/ART-RESEARCH.md).
The Windows build came from [PR 273](https://github.com/khoa412729/Fundamentals/pull/273)
at 26a616a. A separate worktree preserved existing checkouts. Runtime audit
verified the installed 1.3.0 image and the 1.2.0 rollback. Keep the original
Krita pair and Blender preferences with the private recovery files.
The child worker remained stopped with no pending or unresolved work.

| Zenny check, 1 January 2027 ICT | Observed result |
|---|---|
| CLI and local MCP | Dry paint and replay, nine guides, asset lookup and cached MPFB, verified PNG readback, new plans, image plates, derivation and observation recall. Codex app-server and signed-in Claude Code each completed a scoped 202-stroke job with verified pixels. No persistent client setup. |
| Blender 5.3.1 | Six form tests, editable arm reopened and recolored with unchanged geometry. Cycles and EEVEE rendered the 960 × 540 probe in 4.42 s and 1.80 s. Cycles detected CPU and Intel Arc 130T via oneAPI. This probe did not benchmark oneAPI rendering. |
| Extensions | Enabled bundled Rigify and Node Wrangler. Retained LoopTools 4.7.7 and Extra Mesh Objects 0.4.1. Installed F2 1.8.5, TinyCAD 1.3.3, Bool Tool 2.1.0 and MPFB 2.0.18 from verified Blender archives. All eight loaded after restart. Rigify created a 159-bone metarig. MPFB created a 19,158-vertex mesh with a 53-bone game rig and armature modifier. Background production jobs use factory settings. |
| Painting | Inkscape 1.4.4 rasterized a Spectral.js emblem. Krita 5.3.5 painted on the emblem and on a Blender render. Four KRA documents reopened. Selection check found zero outside pixel changes. A 4,824-stroke painting took 176 s and peaked at about 1 GiB. Seven foreground changes occurred during concurrent testing. Clipboard stayed unchanged. OpenCV 4.14 produced a value sheet. |
| Materials | Material Maker 1.8 exported two 1024 px examples through Vulkan CLI and D3D12 MCP. Blender used brick color and normal maps with a Poly Haven HDRI. Godot imported the GLB in a project and resolved both textures. A standalone GLTFDocument probe crashed in _initialize. Deferring the same import with call_deferred succeeded. Godot also loaded both TRES resources directly. |
| Audio | Audacity 4.0.2 failed to import LOF. Used the [aligned PCM option](zenny/technique/assets.md#bridges-from-source), mixed two effects with FFmpeg and exported a local 44.1 kHz mono WAV in Audacity. Godot passed the flight test with a byte-identical copy of that WAV as the pickup sound. Listening quality remains unassessed. |
| Motion and play | FFmpeg and FFprobe confirmed 80 frames at 16 fps with audio. Chrome loaded Three.js 0.188.0 offline, paused, orbited and toggled wireframe. Godot 4.8 verified animated GLBs, input, pickup, collision, recoil, sparks, camera lead, completion, a Krita sprite variant and pack export. Reviewed five gameplay captures on the Arc device. The exported Windows executable also completed a 90-frame headless smoke test. |

## Application roadmap

| Stage | Tracks | Deliverable and evidence |
|---|---|---|
| 0.1 Foundation | ZH-00/01/02/03/08 | WinForms EXE, dashboard, optional tray, CLI, native verified copy, embedded status and receipt readers. Verify on Windows with and without agent integration. |
| 0.2 Realtime observation | ZH-04/05/09 | Delivered a local process per explicit watch. [Evidence and protocol](zenny/README.md), [15 pinned upstream reviews](zenny/RESEARCH.md). |
| 0.2.1 Changed regions | ZH-04/09 | Local 1080p lossless patches, gap recovery, resize and process CPU measured. [Protocol and measurements](zenny/README.md). |
| 0.2.x Capture | ZH-04/09 | Compare WGC and PrintWindow for GPU surfaces, blank frames, DPI changes and minimized targets. Profile CPU, bytes and p50/p95, dirty tiles and latest-frame age at 1080p. |
| 0.3.0 Semantic feedback | ZH-04/05/06 | [Persistent UIA session](zenny/README.md), descendant discovery, native checkbox action, semantic readback and independent streamed effect verification in a controlled app. Test virtual UIA elements, real apps and interruption separately. |
| 0.3.1 Windows text | ZH-04/05/06 | [Exact text readback](zenny/README.md) with Unicode and client reconnect verified on native EDIT controls. Validate other providers separately. |
| 0.3.2 Browser | ZH-04/05/06/07 | [Headless Edge batches](zenny/README.md), readback, separate profile and recovery after a lost receipt tested on a local form. Signed-in sites, cross-frame targets and live client handoff remain unverified. |
| 0.3.x Feedback | ZH-04/05/06 | Combine UIA events with targeted frame changes, stable target coordinates and post-action checks. Drop stale plans on user intervention. Verify with a controlled application before real concurrent input. |
| 0.4.x Live clients | ZH-07/09 | Bind existing authorized clients to incremental events. Evaluate local shared memory, consented audio, interruption and WebRTC separately. Measure capture, transport, inference, action and verified effect individually. No automatic provider or grant changes. |
| Native work (parallel) | ZH-03/06 | Integrate shell, process, environment and file operations with live status, cancellation and durable outcomes. Reuse current process and receipt mechanisms. Reconcile after caller loss using the actual destination. Test a long job and restart the client. |
| 0.3 Computer use | ZH-04/05 | Move UIA, COM, browser, OCR and window targeting into shared operations. Exercise Unicode, DPI, real app state, headless concurrency, clipboard and focus. Bind an already available isolated session when appropriate. Do not start a stopped child. |
| 0.4 Connectivity | ZH-07 | 0.4.0 delivers six local tools. Codex discovery and SDK verified in isolated tests. Claude Code connected in trusted AI-Workspace with temporary local registration. Model turns, remote access and device handoff remain unverified. No new grants. |
| 0.5.0 Local feedback | ZH-04/05/07/09 | Nine MCP tools. Independent connections observe and change checkbox state. Unicode comparison and conditional replacement reuse UIA/Win32. Next measure application latency and focus interference. Sampling can miss transient states. |
| 0.6.0 Visual feedback | ZH-04/07/09 | Eleven local MCP tools. Pull one window PNG or wait for a changed frame with a client-held token. Reuses watch capture and pixel comparison. Synthetic pixel readback and unchanged suppression tested. Next verify application rendering and end-to-end client latency. CLI remains the continuous stream. |
| 0.7.0 Batch execution | ZH-03/04/05/06/07/09 | Fourteen MCP tools. One Edge request opens a page, enters Unicode, toggles, inspects, submits and verifies. Loopback server witnesses one POST through session reset. Native batches preserve prior receipts and skip remaining steps on error. Pending real workload adoption and interrupted multi-step recovery outside tested cases. |
| 0.8.0 Local recovery | ZH-04/05/06/08/09 | Event-assisted waits, parallel copy plans with restart inspection, process metrics. Pending broader application and interruption evidence. |
| 0.9.0 Observation and recovery | ZH-04/06/08/09 | Bounded PNG preview, dirty cell metrics, Edge snapshot and dashboard plan controls. |
| 0.9 installation | ZH-10 | Staged build, status and hash verification, previous EXE swap. Test upgrade and rollback in disposable directory. |
| 0.10.0 Windows workflows | ZH-04/05/06/07/09 | Hardware WGC full and tile streams with idle retention, key request and stop, hidden Word creation and reopen, Edge PDF, staged report recovery. Offscreen WGC can be black. |
| 0.11.0 Reports | ZH-04/06/08/10 | Excel text cells, Word, Edge PDF, dashboard inspection and resume. Office calls run in bounded child invocations. |
| 0.11.1 Realtime | ZH-04/07/09 | MCP GPU subscription, latest image, token comparison and close. |
| 0.12.0 Interaction and handoff | ZH-04/06/07/08 | Native list selection and scroll, Edge nested scroll, report jobs independent of MCP, history and scoped stop. |
| 0.13.0 Windows application edits | ZH-04/05/06 | Concurrent hidden Word and Excel copy edits, native Character Map readback on a separate desktop object. |
| 0.13.1 Desktop reports | ZH-05/06/07 | Independent PDF workers on dedicated desktop objects. Check Edge thread binding and output separately. |
| 0.14.0 Desktop actions | ZH-04/05/06/07 | Edge batch progress and cooperative cancellation, Character Map font selection, separate PDF option in dashboard. |
| 0.15.0 Effects | ZH-04/05/06/08 | Native Open dialog, file upload, independent click readback and dashboard job inspection. |
| 0.15.1 Worker cleanup | ZH-05/06 | End dedicated Edge session on worker pipe closure during pending checks. |
| 0.16.0 Dashboard recovery | ZH-06/08 | Check a pinned receipt from job history. Preserve parent and step in readback progress. Hidden dashboard handlers rejected stale plans and tracked an unconfirmed child on Zenny. Production adoption pending. |
| 0.17.0 External Open | ZH-04/05 | Disposable IDLE editor, desktop and process ownership, path and editor text readback. |
| 0.18.0 Office reports | ZH-03/04/06/08 | Accept .tsv directly from CLI and dashboard. Check Office input format and worksheet limits before partial publication. |
| 0.18.1 Excel blanks | ZH-04/06 | Preserve empty TSV fields as blank cells when exporting or clearing a value in a copy. |
| 0.19.0 Local reports | ZH-03/04/05/06/07/09/10 | Word PDF export, bounded workers, report-only client mode and concurrent application checks. |
| 0.20.0 Runtime safeguards | ZH-03/05/06/07/08/10 | [Scoped task invocation](zenny/README.md#launch-a-single-task-from-codex-or-claude-code), worker environment, diagnostic and rollback pins. Previous version. [Device checks and remaining limits](#runtime-acceptance). |
| 0.21.0 Disclosure | ZH-03/07/08/10 | [Selection screening](zenny/README.md#disclosure-checks-in-0210) and separate temporary directories. Audited, retained as the rollback image. |
| 0.22.0 Operations | ZH-06/07/10 | [Upgrade recovery and reconnect claims](https://github.com/khoa412729/Fundamentals/pull/228). Scoped Edge checks passed on the installed build. |
| 0.23.0 Continuity | ZH-04/05/06/07/08/10 | [Harness worker dispatch, portable reports, dashboard input, Excel readback and restart verification](zenny/README.md#device-entry-point-and-report-handoff). |
| 0.23.1 Display scaling | ZH-04/08/10 | [Native DPI at GUI startup](zenny/README.md#display-scaling) and scrollable forms on smaller screens. |
| 0.23.2 Minimized startup | ZH-04/08/10 | Restore the dashboard at native DPI after launching minimized. |
| 0.24.1 Worker and report reliability | ZH-01/04/05/06/07/08/09/10 | [Dedicated dispatcher, verified Open XML reports, paired transfer recovery, per-monitor layout and gesture handling](#worker-and-report-reliability). |
| 0.25.1 Session packaging | ZH-01/04/05/06/08/09/10 | [Session startup, hardware scrolling and local batch measurements](#session-startup-and-measurements). |
| 0.26.0 Art Studio | ZH-03/04/05/06/07/08/09/10 | [Krita, simulation, Blender, verification and open acceptance](zenny/ART-STUDIO.md). No child graphics enrollment. |
| 0.27.0 Session integration | ZH-00/01/05/06/07/08/09/10 | [Dedicated runtime, history, scoped clients and measured Art jobs](#installed-0270). |
| Operations | ZH-06/08/09 | Task history, recovery, resource and connection views, update and rollback. Measure actual completion, resources, local calls and available usage in normal work. |
| 1.0.0 Adoption | ZH-10 | [Operational baseline](#operational-baseline) adopted. Foundation closed. Maintain the tested Windows workflows on demand. |
| 1.1.2 Windows workspace | UX-01–10 | [WPF, Pearl, jobs, outputs, tools and verification](zenny/WORKSPACE.md). Follow up on working set, longer background samples and physical monitor transitions. |

## Runtime acceptance

### Current acceptance scope

On 1 January 2027 the owner removed two goals from the roadmap. Acceptance
no longer requires moving windows between physical displays with different
scaling or completing every cross-device task, including messaging, within
five seconds. Keep checking that the child desktop fits its window and that
transfers reach the intended destination. The five-second measurement in
the [local test](zenny/sustained_test.py) covers only the four applications
on Zenny.

### Installed 0.27.0

On 1 January 2027 [the integrated release](https://github.com/khoa412729/Fundamentals/pull/263)
was installed alongside 0.26.0 using the Windows build inputs from 88ab19e.
The rollback image, both sets of notices and all 25 parent and 142 child
inputs passed checks. The running worker was dedicated and the child
reported READY. Both user shortcuts resolved to 0.27.0 in Windows Explorer.
The existing session remained open. The transferred viewer passed its
preflight. The live child check found no matching CrossDeviceResume
warning and no console. Windows reported the signed CBS component as
healthy, but the AppModel log contained access-denied errors (0x80070005)
during CBS process creation. Those events alone do not identify the
affected executable. Package permissions and startup policy were left
intact. Recurrence after a future sign-in remains possible.

[Upgrade and client protocol](zenny/README.md#installed-session-and-upgrade).
The dedicated build reads its own archive and embeds the guide and app cards.
It preserves old job evidence separately from current work. Of four older
requests, one copy matched its receipt, one had receipt evidence only and
two stopped without backend receipts. Neither stopped ID had output in the
checked candidate stores. Both remain unconfirmed and cannot be replayed
from the archive. [Checkpoint inspection](zenny/workflow_history.py) matched
24 stage digests across 13 historical workflows. Eleven recorded completion,
one recorded no stage and one stopped after an uncertain effect. The
latter two remain in history. No pending or unresolved work was reported
by the live session at this checkpoint.

The dashboard refresh and focus checks passed at 96 and 192 DPI. The
[scoped client test](zenny/scoped_client_test.py) used an ephemeral Codex
app-server and a separate Claude Code turn. Each produced a 202-stroke
dry image and passed an independent 144,000-pixel check. Claude used
one tool call. The reported token counts were 4 input, 51 output, 4,139
cache creation and 3,939 cache read. These counts describe one turn.
They cannot establish subscription savings or remaining quota.

The [Art observer](zenny/art_observe.py) checked fresh exports on Zenny.
CPU time can exceed elapsed time when work runs on multiple threads.

| Job | Elapsed incl. checks | Worker CPU | Peak MB | Foreground and clipboard |
|---|---:|---:|---:|---|
| Physical paint, 1,000 strokes | 1.26 s | 0.50 s | 20.8 | No changes observed |
| Krita, 1,000 strokes | 56.56 s | 51.47 s | 666.1 | 10 switches to existing windows, no clipboard update |
| Blender, four views and three exports | 36.14 s | 177.66 s | 971.9 | 3 switches to existing windows, no clipboard update |

The two native exports passed. Their isolation verdict remains partial
because the observer cannot attribute the foreground changes. These runs
used a private Krita desktop and background Blender. Child graphics
and Paint input remain outside the verified paths.

### Local test results

On 1 January 2027 at 13:38 ICT the owner stopped the two scheduled trials
early. Both runners and both summary processes exited. Neither trial
establishes two-hour reliability. The [runner](zenny/sustained_test.py)
sampled IDLE, Edge, Word and Excel every 120 seconds on each pinned executable.
The short check used [the same four local operations](zenny/isolation_test.py).

| Windows version | Test | Verified batches | Observations |
|---|---|---|---|
| 0.27.0 | Short check | 3 of 3 | All 12 results verified in 3.32 to 3.77 seconds per batch. |
| 0.26.0 | Short check | 3 of 3 | All 12 results verified in 2.16 to 2.50 seconds per batch. No endurance run started. |
| 0.25.1 | Stopped after 6 minutes | 4 of 4 | All 16 results verified. |
| 0.24.1 | Stopped after 56 minutes | 27 of 29 | All 116 results verified. Two batches remain partial because the foreground observer could not identify a window. |

No test window was observed taking focus and no clipboard update was
recorded during these batches. Local timings exclude model and network time.

### Session startup and measurements

Installed 0.25.1 alongside the previous 0.24.1 image. The new image and
its rollback passed deployment checks with all declared inputs verified.
The [0.25 series](https://github.com/khoa412729/Fundamentals/pull/258) packages
the reviewed session files with the dispatcher. On 1 January 2027 the new
package verified 25 parent inputs and 142 child inputs, all local to the
package. The original worker stopped gracefully. A fresh Windows login
reached READY on the new viewer and started its worker. The windowed
interpreter removes the dependency on a console window for startup.
An initial attempt exposed different Windows file owners for the elevated
writer and the reader. New packages give the installing user read access
to immediate engine files created by the writer. No system-wide setting
or external RDP listener is required.

Keep the previous package for old jobs, historical receipts, checkpoint
handoff and rollback. A fresh queue must never replay a job based only on
absence from that queue. The dependency counts cover the manifest files.
Windows, the Python installation, application installations and historical
workflows still require their respective environments.

* UI Automation identified the previously missed Windows access dialog as
  CrossDeviceResume.exe in the Windows Client package. It used DirectUI.
  The child check verified the shell process, full path, access message and
  sole OK button before dismissal. The error recurred on the next
  sign-in. A bounded check in the verified child closed the matching dialog
  and independently confirmed zero remaining matches. The Windows component's own access failure is separate from the viewer.
* The owner confirmed using the physical touchpad. Windows reported 29
  horizontal and 30 vertical hardware movements. All 59 matched independent
  window geometry, with zero injected movements. Windows classified the
  source as generic hardware. One display was attached. The real
  mixed-DPI transition remains unobserved.
* Office showed an informational privacy page. Excel and Word readback,
  paired edits on copies, blank cells, formula-like text, refusal of stale
  edits and independent XML validation passed on the device.
* Five measured batches on the previous image with the revised observer
  took at most 3.46 seconds including verification and cleanup. A subsequent
  run under contention exceeded 10 seconds and one PDF remained pending
  after Edge had rendered it. The new recovery path distinguishes profile
  cleanup from a missing reply. Retain unverified runs in the counts.
  These measurements do not establish an end-to-end messaging deadline.

### Verified client handoff on 0.25.1

On 1 January 2027 the installed version from [#258](https://github.com/khoa412729/Fundamentals/pull/258)
passed the [single-tool handoff](zenny/client_task_test.py) with a fresh
synthetic identifier. Codex app-server copied the file and rejected a
second call without changing the destination. Claude Code then made exactly
one argument-free `zenny_run_task` call on a separate temporary binding.
The tool result, actual destination and independent comparison against the
original 59 UTF-8 bytes all agreed. The Windows client check took 6.92 s.
No persistent tool registration was needed.

A separate authenticated relay transferred those bytes to POCO. The receiver
verified the original digest, recovered a deliberately dropped acknowledgement
and returned a marked copy. Both directions were acknowledged and repeated
imports preserved the existing write times. Four remote calls took 22.39 s.
The relay handled transport. The model had access only to the local bound
copy. This check covers that exchange. Unattended operation remains unverified.

The same installed build completed five local IDLE, Edge, DOCX and XLSX
batches with a 2.31 s median and 4.28 s maximum, including cleanup.
All 20 effects passed and none of the test windows took focus. In the
new child session, guarded native interaction passed in 2.99 s with stable
parent input and foreground. Session and viewport both measured 2304 × 1440.
The access warning handler targets only the matching Windows shell dialog.
A second independent check found no remaining match.

### Worker and report reliability

On 1 January 2027, [the Windows release](https://github.com/khoa412729/Fundamentals/pull/253)
introduced a [separate worker package](zenny/README.md#device-entry-point-and-report-handoff).
It binds the same verified engines and has its own copy of the dispatcher and
manifests. The installation test disconnected the legacy source directory and
verified status, then confirmed that a changed engine blocks dispatch. The
session engine, old receipts and cross-session checkpoint evidence still have
shared dependencies. Keep them available. The UI now distinguishes an idle
worker from a busy one. Check reliability separately before acting.

**Installed 0.24.1.** All 81 input files matched the reviewed tree at
`afd1ff6`. The installation audit verified the active image, the previous
0.24.0 image, both sets of 25 parent and 141 child dependencies, and the
five notices. It found no recovery marker. The installed worker reported
idle. A parent foreground change blocked a controlled child test before
input. The worker receipt confirmed that no input was dispatched.

**Excel.** A concurrent run of 0.23.2 failed before the destination existed.
On the diagnostic build a rejected COM call during staged readback returned
0x80010001. An automation instance displayed an Office privacy dialog.
The dialog was left for its owner. Those observations do not prove the cause
of every previous failure. Fresh DOCX and XLSX exports now use Open XML,
with independent text readback and a post-publication digest check. Microsoft
Word verified literal tabs and paragraph breaks. An independent spreadsheet
reader verified Vietnamese, leading zeros and formula-like text as data.
COM editing and explicit Office inspection still require configured Office.
The fault suite checked refusal handling, modal detection logic, lock conflicts
and preservation of one write. Invalid document text now stops a new bundle
before partial publication. An existing bundle remains inspectable.

**Display.** Normal and minimized launches passed at 192 DPI. The 96 DPI
run, compact viewport, Shift and fractional wheel handling, pan coordinates
and simulated monitor transitions passed on all three forms. A small-display
CI failure exposed loss of the resized width on return. The regression now
asserts the original size. Only one physical monitor was present. A transition
between two physical monitors and the full hardware gesture path remain
unobserved.

**Windows startup.** Two checks inside the live child found no matching
Windows access dialog. At login Windows reported access failures for several
packaged components, including Terminal. A diagnostic using the signed
windowed Python interpreter ran in the same child session with no console.
Its temporary task was removed. The on-device Start-ZennyChild.ps1 entry
uses that interpreter with the existing launcher and its session checks.
Only the entry preflight ran. A fresh sign-in would be needed to observe the
full startup path. No Windows permissions or Office privacy settings changed.

**Report transfer.** A scripted exchange sent synthetic TSV bytes from Zenny
to POCO, deliberately lost the outgoing acknowledgement, recovered it from
fresh readback and returned another report to Zenny. Both launchers verified
the corresponding receipts and both targets kept their write times on repeat
import. The installed 0.24.0 round trip took 18.60 seconds across four relay
calls. The transfer used the existing authenticated channel. No permanent
network listener was added. Local operation timing excludes transport and
model latency.

**Interrupted bundle.** A generated fixture stopped at an existing XLSX.
After 731 seconds and the launcher upgrade, the installed 0.24.1 build
rechecked the original input, saved the conflicting fixture and resumed
only the missing workbook in 273 ms. All four literal cells matched.
The PDF and DOCX kept their bytes and timestamps. The final independent
bundle inspection passed.

**Latency.** The last 0.24.0 candidate before the maintenance fixes
completed all five overlapping IDLE, Edge, DOCX and XLSX batches in
2.50–3.24 seconds each. Only the first two tasks open separate applications.
The two report writers run outside Office. The original Excel and Word
COM concurrency trials are separate historical results. In a 0.24.1 staging
run all four requests completed in 3.19 seconds, with 34 last-input changes
during the common interval. Timestamps alone cannot identify their source.

### Child session display and input

On 1 January 2027 the owner requested a live child session. On the 200%
parent desktop, the first viewer rendered a 4608 × 2880 surface inside a
2304 × 1440 client. A thread DPI setting alone left the right and bottom
edges clipped. The device-local viewer now declares Per-Monitor V2 for the
process and checks DPI awareness before initializing WinForms and ActiveX.
That installation used Harness 0.23.2. The child manifest binds the
updated host source and executable. All 25 parent and 141 child hashes
matched. Keep the previous viewer, manifest, runtime bindings, notices and matching
Harness image together for rollback. Swapping the executable alone would
leave the old image bound to a different child manifest.

After a child-only restart the Windows session, viewer client, input and
output surfaces all measured 2304 × 1440 at normal size. The session used
32-bit color. ActiveX reported a desktop scale setting of 150%. Resizing
the client to 2176 × 1360 and back resized the output without changing
the session resolution. Parent display settings stayed unchanged.

- A foreground change canceled an earlier attempt before dispatch. In the
  new session, a native input test verified the caret and selection after
  a click, double-click and drag in 3.43 seconds.
- All 13 UI Automation steps passed in 6.54 seconds. Notepad saved a
  disposable Vietnamese text file. Independent readback matched every
  UTF-8 byte. Explorer reached the expected subfolder.
- The visual test verified multiple anchors, resizing, the expected state
  change and window cleanup in 4.07 seconds. Samples during the completed
  runs showed no parent cursor, last-input or foreground change.

At 12:04 ICT the worker was idle and ready with no pending or unresolved
jobs. The session has a two-hour lease. Check current identity, health,
remaining time and outstanding work before reuse. The source of a Windows
access dialog seen during the earlier login remains unconfirmed.

### 0.23.2 minimized startup

On Zenny the 0.23.1 install passed the image, notices and rollback audit
but launch into the taskbar exposed a zero-width dropdown during Load.
0.23.2 derives the dropdown from the design width and current DPI. The
window waits for normal bounds before fitting the work area. A dedicated
desktop test now requests minimized startup, restores the form and repeats
the entire interaction and layout suite. At 192 DPI both normal and restored
launch paths produced a 1472 × 1160 client and 27-pixel edit fonts in all
three windows. The 96 DPI run also passed. No display settings changed.

### 0.23.1 display checks

The 0.23.0 window on a 2880 × 1800 desktop at 200% reported 96 DPI and
DPI virtualization. The previous 192 DPI test had switched only its own
thread. The new checks use the GUI startup path and inspect window and edit
control awareness, native font heights, work area, control geometry and
text extents. On Zenny, staging passed at 96 and 192 DPI. The 192 DPI
dashboard client was 1472 × 1160 pixels and all three forms used 27-pixel
edit fonts, compared with 13 pixels at 96 DPI. The small viewport test
reached the lower-right control by scrolling. Moving between physical
monitors with different scales remains untested.

### 0.23.0 continuity checks

**1 January 2027 ICT · 0.23.0 installed and audited.** All three
[checks](https://github.com/khoa412729/Fundamentals/actions/runs/53085990482)
passed for [#233](https://github.com/khoa412729/Fundamentals/pull/233).
The release directory matched all 72 Git blobs from `13d2592`. The other
71 files besides the README also matched staging after line-ending
normalization. Checked the prior interpreter binding, signature, 25 parent
and 141 child pins and idle Harness state. The installed version, image,
five notices and previous 0.22.0 image matched. No recovery marker remained.
Keep the independent 0.22.0 digest for [rollback](zenny/README.md#installation-from-trusted-source).

The live build reported the Harness entry point and a stopped worker.
It repeated both dashboard DPI tests, the Excel fault test, both transfer
receipt checks and one four-app batch with 2.15 s of overlap. The byte
digests matched at both ends. POCO Debian has the matching script in the
repository. No new background service or peer registration was added.

**Concurrent use.** The first staging pass had 20 successful batches before
a rebuild changed the pinned image and invalidated the last check. With a
fixed staging image all 21 batches at 15-second intervals passed over five
minutes. IDLE, Edge, Word and Excel produced 84 verified outcomes. The four
requests overlapped for 1.36–2.21 s per batch. Last-input timestamps changed
during six overlaps. No foreground events or clipboard notifications were
observed, and the input files and executable stayed intact. Timestamps alone
do not establish input source or whether a person noticed latency. Observation
covered the batches, with gaps between them. Disposable Character Map and IDLE
tests passed, as did independent XML checks of paired Word and Excel edits.

**Staging and limits.** The integrated Harness queried the stopped
worker, checked 25 parent pins and read the prior receipt counts. A disposable
installation without agent.py rejected changed dependencies, a missing
binding on upgrade and unsupported commands. Keep the shared worker, local
history and rollback files. Live session actions remain outside this check.

- A visible test window on a separate desktop exposed a layout overlap at
  192 DPI. After the fix the 96 and 192 DPI runs passed Vietnamese search,
  caret placement, wheel scrolling, Escape and resize using targeted Win32
  messages. Physical keyboard and pointer input on the main desktop were
  outside the test.
- A real Excel workbook was published once and verified in a fresh session
  after an injected busy read. Checks rejected changed bytes and mismatched
  cells. The original intermittent failure has no confirmed cause.
- Zenny and POCO exchanged a synthetic TSV over the existing relay. POCO
  imported it twice without rewriting it, appended a readback row and sent
  a new packet back. Each sender checked the corresponding receipt and the
  returned content matched. This was an operator-mediated data transfer.
- A practice run rejected same-boot verification and then resumed just the
  missing workbook under the practice flag.

**Windows restart passed.** After a separate checkpoint on the installed
build, one authorized restart without forced application closure produced a
new Windows boot after preparation. A fresh invocation of
[reboot_test.ps1](zenny/reboot_test.ps1) checked the independent image and
checkpoint pins and returned `REBOOT_VERIFIED`. The source, intent, HTML,
preserved conflict, PDF, DOCX and prior sidecars kept their hashes and write
times. Only the missing XLSX was published. Independent XML inspection
matched all six cells and found no formulas. All three report digests matched
their sidecars. The deployment audit, worker query and both handoff receipt
checks passed again after restart. This verifies explicit resume from disk
after reconnecting to Windows. It does not establish unattended login,
automatic scheduling or exactly-once delivery to another service.


**1 January 2027 ICT · 0.22.0 observed after a separate upgrade.**
Following [#228](https://github.com/khoa412729/Fundamentals/pull/228) at `c04d836`,
the live file reported 0.22.0 and the previous image matched the independent
0.21.0 installation record. The recovery marker was absent. On the live image
the bound-task test confirmed one authorized local delivery, no alternate POST
and no duplicate GET or POST on reconnect or an incomplete claim. Two overlapping
sessions passed the profile, storage, cleanup and output tests again. The first
barrier took 1.39 s. The executable digest stayed stable through each test.
Use the recorded 0.21.0 digest for a rollback from this version. These observations
do not independently certify the 0.22.0 build or other dashboard functions.

**1 January 2027 ICT · 0.21.0 installation checkpoint.** Compared 61 source files after
line-ending normalization with [9fcba04](https://github.com/khoa412729/Fundamentals/commit/9fcba04d6736694209abd5713c42d23508d90eca).
Verified the 25 parent pins, existing interpreter and diagnostic bindings,
and Python publisher signature. Waited for a clear process check before installing.
The deployment audit matched the executable, version, previous 0.20.0 image and
five notices. No recovery marker remained. The running MCP image matched the
installation digest. The additional prior backup stays on the device.

On the installed build the bound-task and upload fixtures passed against loopback
receivers. Changed selection, mislabeled text, unsupported bytes and a changed
destination were rejected. Only the intended sink received the selected bytes in the successful case.
[Two simultaneous Edge sessions](zenny/session_isolation_test.py) kept separate
same-origin local storage and temporary directories, produced no synthetic marker
in output and removed both profiles. The first combined barrier took about 1.14 s.
The disposable upgrade, wrong digest, rollback, restore and diagnostic drift tests
passed without changing the operational installation. For a real rollback use the
[installer](zenny/README.md#installation-from-trusted-source) with the independent
pre-upgrade 0.20.0 digest after settling outstanding tasks. No human desktop,
external account submission or persistent isolation claim.

### Previous acceptance

**31 December 2026 ICT · 0.20.0 installed · PARTIAL for production.** The
[reviewed source](https://github.com/khoa412729/Fundamentals/tree/c66e1d19b2b34f5f30517349f8af01cce690b8d2/agent-harness/personal-os/devices/zenny)
matched 60 files including two diagnostic readers after CRLF normalization
in a separate staging directory. Before installation the operational
checkout was clean, no harness process was open, the Python installation
matched its registered interpreter and publisher signature, and all 25
parent manifest pins matched. The parent launcher is outside those 25
pins. Reviewed its status paths separately and checked the child backend
against its manifest. Kept installation digests and recovery copies locally.

- The first concurrent staging run failed Excel validation with one unattributed foreground event. The isolated Excel retry verified all 134 rows. The next concurrent run passed all four applications. Cause unresolved. Monitor recurrence and inspect the workbook before attributing a failure to a worker.
- Disposable installer tests passed upgrade with a mapped worker, rollback, restore and diagnostic drift. The live deployment audit verified the installed image, previous 0.19.0 image, notices, version and absence of a recovery marker. The diagnostic returned 25 verified parent pins and the child still stopped. No live rollback or child restart.
- On the installed binary, the [bound task test](zenny/bound_task_test.py) passed the file and loopback browser cases. IDLE, Edge, Word and Excel passed concurrently with 1.38 s of request overlap in 2.28 s. No foreground events or clipboard update messages were observed in that interval. The raw clipboard sequence was unavailable. The Office recovery fixture preserved prior PDF and DOCX bytes and recovered the workbook.
- Codex app-server with a disposable home saw only `zenny_run_task`. It verified the synthetic copy and returned `RECONCILE` on replay. Target bytes and write time remained unchanged. Claude Code 2.1.358 in an isolated process connected to one server, found exactly the same single tool and left the output absent during discovery. No model turn or persistent registration. Claude execution, independent shells and external recipients remain unverified by this check.

Keep the independent pre-upgrade 0.19.0 digest and use the [installer rollback procedure](zenny/README.md#installation-from-trusted-source) only after checking active work and the previous image. Do not overwrite later changes.

## 0.22.0 deployment and workflow checks

**1 January 2027 ICT · 0.22.0 installed · PARTIAL for production.** Both
[Windows and Linux CI](https://github.com/khoa412729/Fundamentals/actions/runs/53079996687)
passed for [#228](https://github.com/khoa412729/Fundamentals/pull/228).
Compared 64 source files, including the diagnostic readers, with the reviewed
Git blobs after restoring their original line endings. Verified the prior
interpreter and agent pins, Python signature and idle client state before
installation. The audit matched the installed image, previous 0.21.0 image,
five notices and version. No recovery marker remained. The parent verified
25 pins. The child remained stopped. For rollback use the independently
recorded pre-upgrade 0.21.0 digest with the
[installer](zenny/README.md#installation-from-trusted-source) after checking
active work. Earlier recovery instructions apply to their dated builds only.

- **Recovery.** A disposable installer exited after replacing the live image.
  A wrong pin left the files unchanged. Recovery restored the original,
  retained the displaced image and handled both missing and already restored
  live files. Upgrade with a mapped worker, rollback and restore also passed.
  These checks did not restart the machine or roll back the live installation.
- **Dashboard.** Hidden Windows tests checked resize and layout, CPU and
  memory sampling, worker status, session history, stale plan rejection and
  recent job ordering. Visible use by the owner remains unverified.
- **Handoff.** A fresh client inspected an exported PDF, reconciled a copy
  after losing the reply and detected a later edit. A second Edge process
  using the same plan in the same directory did not repeat the loopback POST.
  The claim only records an attempt. Verify the destination before authorizing
  a fresh plan. Codex app-server invoked a scoped copy and refused replay.
  POCO generated a synthetic UTF-8 fixture and verified the bytes returned
  through the cloud-assisted relay after the staging copy. This covered one
  explicit round trip. Claude Code connected and discovered the bound tool
  on a preliminary build but hit its usage limit before invoking it.
- **Office.** A staging concurrency check failed on its seventh run with an
  Excel error and one unattributed foreground event. Both independent XML
  inspection and a fresh Excel read verified all 134 rows of the same file.
  Its digest and write time were unchanged. The cause remains open.
  [The concurrency check](zenny/isolation_test.py) now reports the failure
  phase, available launcher code and a separate XML check. It preserves the
  failed result and never retries the export.
  On the installed image one interruption test missed its timing window.
  A fresh run terminated only its own launcher, preserved the pending Word
  file, reused the verified PDF, and completed the missing workbook.
  Independent Office XML readback matched the source.
- **Installed concurrency.** All 12 four-application batches passed on the
  installed 0.22.0. IDLE, Edge, Word and Excel requests overlapped for
  1.38–2.48 seconds per batch. No foreground events, clipboard notifications or input activity
  during the overlap were recorded. The raw clipboard sequence was unavailable.
  This does not establish coexistence
  during sustained human input. Keep Universal Agent until parity is verified.

## 31 December 2026 local workflow acceptance

**Earlier baseline.** The installed version at this checkpoint was 0.19.0 from
[a944e40](https://github.com/khoa412729/Fundamentals/commit/a944e40094e692948970e0d6c0d40bb53072a904).
[Windows and Linux CI](https://github.com/khoa412729/Fundamentals/actions/runs/52902624759)
passed. The rollback image is the prior 0.18.1 EXE. A fresh read-only audit
matched the two pinned binaries, five notices, version and absence of a
recovery marker. Keep installation hashes and file paths on the device.
Recheck main, the live process and current inputs before resuming.

### Four priority checks

| Path | Zenny evidence | Remaining limits |
|---|---|---|
| Application effects | With the combined #207–210 build, hidden Word printed two existing one-page lesson DOCX files to new PDFs. Text matched each DOCX after NFKC and whitespace normalization. The 120 dpi renders matched the previously delivered PDFs pixel for pixel. IDLE opened a pinned copy of the release data in its own dialog. Excel output matched 32 cells. Edge PDF text matched the source. | Trusted inputs, initialized Office, separate editor process. No arbitrary attachments to user windows or signed-in sites. |
| Concurrent use | In that batch the four requests overlapped for 3.51 s. IDLE and Edge used distinct desktop objects. Ten additional four-application runs on a repository notice passed with 3.10–3.77 s overlap each. No foreground events or clipboard update messages were observed. The raw sequence counter was unavailable. | No session input changes were sampled. Sustained use alongside a person is unverified. Office shares the ordinary desktop. Windows desktop objects share the account and clipboard. |
| Client invocation | The #210 build exposed one bound read-only operation. In ephemeral signed-in sessions, Codex CLI and Claude Code selected it and returned all four release report states. Checked actual calls and replies, local inspection and independent file digests. Initial Claude invocation received a permission denial despite exit 0. An explicitly authorized process-scoped invocation passed. With #212 and a separate incomplete copy, Claude also reported a missing workbook and the need to reconcile after exactly one call. The copy remained unchanged. | These trials used one offered report operation. No persistent configuration, shared grants, unrestricted tool selection or cross-device handoff. |
| Interrupted work | The combined #207–210 test terminated its own launcher while Word was staging the real release report. A new process observed the unreceipted DOCX. Resume preserved its bytes, reused PDF bytes and write time, then regenerated Word and completed Excel. Independent XML checks matched all 8 paragraphs and 32 cells. The #211 timeout test also confirmed source release after a synthetic edit worker lost its launcher. | Timing can miss the interruption. The watchdog limits the harness worker. Office servers may outlive a caller. On the #212 build a separate loopback test lost its Edge worker after one POST. Fresh readback detected the committed effect, duplicate witnesses and a changed plan without resubmission. Machine reboot and delivery to an external service remain unverified. |

On the installed build, the concurrent batch took 7.99 s with 3.34 s
overlap, 21 bound Edge threads and no observed foreground events or
clipboard updates. Launcher loss recovery again matched all 8 paragraphs
and 32 cells. The separate Codex app-server check found 36 tools and
verified an existing report without a model turn.
The original five handoff files were independently rechecked. Retain Universal
Agent until the remaining live operations have demonstrated parity.

### Earlier workflow evidence

The following runs used the existing [adoption catalog](../../production/README.md)
and actual repository release data. Output files, job IDs and local paths stay
on the device. No account, agent binding or login changes.

| Path | Verified on Zenny | Limits |
|---|---|---|
| Teaching materials | On 0.17.0 two independent MCP report jobs ran concurrently. Fresh clients inspected the receipts after the launchers exited. The student handout and teacher key took 10.18 s and 7.76 s through polling. Word reopened the two styled copies and checked the text. Each final PDF was one page. Extracted text matched the DOCX after whitespace and Unicode normalization. | Formatting and final printing were separate steps. Visual checks covered these pages. No lesson delivery or learning outcome verified. |
| Administrative review | Excel reopened the working copy. XML checks covered 350 fields including headers. Drop-down choices, filters, frozen panes, counts and missing-evidence warnings were exercised without saving test edits. | The historical plan has 34 activities, all unconfirmed. Formulas and formatting were applied separately. This does not establish any activity took place. |
| Handoff | On 0.18.1, copy-plan delivered five files with three workers. A separate inspect-plan and independent hashing matched all five sources and targets. | This verifies file content at observation time. No external sharing or later user edits were tested. |
| Release review | A local script joined seven merged revisions to successful main runs by full commit hash. An MCP desktop browser job opened the local summary, checked the DOM and printed via Edge. A fresh client retrieved all three steps, 21 bound Edge threads and 2410 ms worker time. The resulting PDF was visually checked. | CLI read GitHub data. Edge printed local HTML. No authenticated browser interaction tested. |
| Interrupted Office export | A deliberate cooperative stop during the separate release TSV export left a verified PDF. A fresh client inspected before resuming in the same directory. A new job reused the PDF without changing its digest or write time and published DOCX and XLSX. XML matched 8 paragraphs and 32 cells. The sequence took 8.36 s and produced 67,149 bytes across the three files. | Zero observed foreground events and unchanged clipboard sequence in that run. The exercise covered a controlled stop with real data. Crash, reboot and sustained concurrent human use remain untested here. |
| Installed release | The read-only deployment audit checked the live binary, rollback binary and five attribution files using inspect-plan and independent digests. Version matched and no recovery marker remained. | No rollback performed on the live installation. |

**Defect found in use.** Before 0.18.1, zero-length Excel strings made all 34
empty evidence fields count as nonblank. The working tracker cleared those
inputs explicitly. Re-exporting the same raw TSV into a fresh workbook with
the installed 0.18.1 gave COUNTIFS with a nonblank criterion = 0, COUNTA = 0
and COUNTBLANK = 34. A receipt for an older file cannot establish these
semantics. Recheck blank-sensitive formulas before relying on old counts.

## 0.1 implementation and handoff

[Source and commands](zenny/README.md). The device already offered Framework C# tooling and no dotnet SDK. Use that toolchain for this slice. Build locally from reviewed source. CI runs the executable on Windows. The app owns native copy, dashboard and CLI. It embeds the existing Python diagnostic readers and delegates to the installed agent for legacy state. A missing interpreter or agent does not prevent native copy. Historical v28 verified_file_copy is a pinned fixture and its missing dependencies remain unresolved. Use the new copy operation for ordinary file work. A CLI receipt is returned to the caller, not added to legacy job history.

Windows evidence on the development build: dashboard rendered offscreen, Unicode path and 1 MiB digest passed, equal destination preserved, different destination unchanged, empty file and two competing writers passed. Agent integration reported 25 pins, offline worker and four historical receipts. Visible GUI, tray interaction, DPI and installer lifecycle need separate evidence. No automatic startup or session changes.



## Prior device evidence

## Run locally

From Fundamentals in PowerShell, set $exe to the verified installed Harness path.

    $d = 'agent-harness/personal-os/devices'
    & $exe native-status
    & $exe status
    & $exe receipts
    & $exe child status
    python -B "$d/zenny_status_test.py"
    python -B "$d/zenny_smoke.py"
    node "$d/self-test.mjs"

The status command projects only selected fields. Exit success means the projection ran. Check parent_verified, child_query_verified and worker separately. LIVE_READY_REPORTED describes a report, not authorization, target identity, isolation or successful input. Missing status data stays unverified. The smoke test needs Windows PowerShell, Edge in the usual x86 Program Files location and a Windows OCR language. It uses a disposable browser profile, a local HTML page, a rendered image and a synthetic COM dictionary. No real desktop capture, clipboard content, user browser profile or GUI input. Endpoint equality cannot exclude transient changes. If a probe fails, use independent native operations that still work.

## Current observations and design

- Windows 11 Home Single Language build 26300, Core Ultra 5 225H, 14 logical processors, Arc 130T, 15.37 GiB visible RAM (4.25 GiB free), 73/242 GiB free on C/D, one adapter up. Snapshot only. Keep GPU and CPU choices workload-specific. No acceleration or sustained-load claim.
- Existing AI workspace has Runtime, Repositories, Sandbox, Logs, Artifacts and Checkpoints. Fundamentals main was clean and sparse. Use a separate Git worktree for development so sparse omissions, user edits and checkout switches do not affect the operational copy. Leave prior manifests, backups, local workers, databases and peer bridge intact. Versioned copies are recovery candidates, not evidence of active duplicates. Old universal-hci sparse selection remains a checkout pattern only.
- Windows PowerShell, Python 3.15.2, Git 2.56.1, gh, Node 24.23, .NET command, Codex 0.179 and Claude Code 2.1.358 discovered. PIL and cv2 import specs present. Playwright, pywinauto, win32com and psutil not found in that Python. No need to install these for the tested paths. Two Codex MCP entries, twelve plugin config entries, one global Claude MCP entry and four directories across peer skill roots. Configuration does not establish service availability.
- RDC 0.3.9 reached Windows. Codex-configured Desktop Commander Local 0.3.9 started over stdio and listed 25 tools. read_file matched a fixture source line. This diagnostic ran from a cloud-initiated Windows command, not a Codex or Claude turn. Prefer direct native tools on host. From cloud, send a complete local operation and return its result. Reconcile delayed tool calls by call ID or PID and inspect artifacts before repeating.
- Parent status 32.0-candidate verified 25 pins. Child status query verified, live false, health STOPPED (IDENTITY_OR_ACTIVITY_LOST), host READY. Historical session identifiers do not bind a new job. No restart. Keep parent status, manifest counts and worker liveness distinct. Existing child_backend exposes workflow start/status/resume and interaction status. No evidence for safe resumption of an old live job.
- Keep Universal Agent and its local manifests in place. Reuse POCO runtime/checkpoint.cjs principle of keeping values out of journals, and its separation of navigation from execution. Android input and transport are device-specific. Reuse existing Git receipts, workflow IDs and peer handoff. Tray mode is optional. DesktopCommanderMCP fork is a fallback source if a concrete upstream issue arises. MeshCentral and its MCP fork duplicate transport for this task. Context-mode and rtk are optional output tools, not required to read a compact projection.

## Delivery and next evidence

| Track | Evidence | Next executable work and acceptance |
|---|---|---|
| ZH-00 PARTIAL | [Dedicated worker package](#worker-and-report-reliability) and a separate rollback binding. The 0.27.0 installation verified 25 parent and 142 child inputs. | Recheck active tasks and provider-specific connectivity when relevant. Avoid collecting names of unrelated processes or accounts. |
| ZH-01 PARTIAL | Verified offline status and a [live child session](#child-session-display-and-input) with native input, Notepad and Explorer. | Recheck session identity and available time before each workflow. |
| ZH-02 VERIFIED for design | Native shell, existing adapters and receipts used by the local workflows | Revisit transport only if a measured job needs it. |
| ZH-03 VERIFIED for tested paths | Git, GitHub CLI, worktrees, build, release audit and five-file handoff | Exercise app-specific build and debug tools on the next matching workload. |
| ZH-04 PARTIAL | Word and Excel reopened real exports. Word PDF print and external IDLE Open verified on pinned copies. The live issue with empty fields was resolved for new exports. Hidden Word COM save and reopen, WGC composed fixture and MCP pixel check, UIA root, COM dictionary, Edge JS Vietnamese value to DOM, headless screenshot and Windows OCR readback passed | Verify real field selection, complete Unicode, wheel and pointer targeting, monitor origin and DPI against app state. DOM assignment is not keystroke evidence. |
| ZH-05 PARTIAL | 21 four-application staging batches, six with concurrent input. No observed foreground or clipboard events in staging. No parent input or focus changes observed during the completed child tests. | Verify sustained use with simultaneous physical input. |
| ZH-06 PARTIAL | A partial report resumed across a Windows restart. Real TSV report resumed after cooperative stop and again after launcher loss. Independent receipt, PDF and XML checks passed. Browser readback retained parent and step after simulated receipt loss | For interrupted work inspect workflow status and actual output first. Resume missing work under the same ID. For uncertain external effects verify destination before replay. Check the original output and downstream acknowledgements after interruption. |
| ZH-07 VERIFIED for tested handoff | [Codex and Claude Code bound copies and POCO round trip](#verified-client-handoff-on-0251) with byte checks and lost acknowledgement recovery. | Check destination evidence before retrying a different workflow. Unattended operation outside this flow remains unverified. |
| ZH-08 PARTIAL | Dashboard controls passed at 96 and 192 DPI on a separate Windows desktop. Hidden tests covered session activity, resource sampling, worker states, stale plans, progress and job history. The child viewer fit a 2304 × 1440 session and tracked resizing at 192 DPI. The dashboard polls session health and distinguishes unavailable history. Compact layout and simulated cross-monitor returns passed. | Verify physical input in normal use. |
| ZH-09 PARTIAL | Concurrent print and release checks took 7.74 s once. Cooperative recovery took 8.36 s once. On Zenny, 20 UIA transitions and GPU pixel checks in a single MCP session took 28.66 ms median, 48.45 ms p95 and 58.27 ms max on a fixture, excluding inference. Status 637 ms, full synthetic smoke 4783 ms on single runs | Record elapsed time, retries, bytes and actual outcomes in normal jobs. Provider usage, quota, CPU and GPU utilization unobserved. No benchmark restart. |
| ZH-10 PARTIAL | Audited upgrade. Interrupted installer recovery and rollback tested in disposable installations. Verified stopped status across a Windows restart and live interactions after a separate child restart. | Retain old runtime files for historical evidence and rollback. Reconcile uncertain legacy effects without replay. Test other interrupted workflows when needed. |

## Technical references

- [Windows stations](https://learn.microsoft.com/en-us/windows/win32/winstation/window-stations) own clipboard and desktop resources. A virtual desktop switch alone does not demonstrate input isolation. [SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput) is subject to UIPI. Distinguish that from a stale worker.
- [UIA threading](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-threading) informs separate-process observation. Consider [FlaUI](https://github.com/FlaUI/FlaUI) for richer controls if direct UIA fails. [Playwright contexts](https://playwright.dev/docs/browser-contexts) isolate browser state for multi-step tests. Current fixture uses installed Edge.
- [MCP transports](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports), [Codex](https://developers.openai.com/codex/mcp/), [Claude Code](https://code.claude.com/docs/en/mcp), [Desktop Commander](https://github.com/wonderwhy-er/DesktopCommanderMCP). Keep local stdio for local clients and existing cloud bridge for remote work.

Rollback via a scoped Git revert and fast-forward the operational checkout. No installed agent binaries or session lifecycle changes to reverse.

## Interrupted jobs | 30 December, follow-up from 51511c4

Run locally with the trusted jobs directory next to agent.py. The optional copy jobs directory is the separate backend jobs root. Supply the SHA-256 from an independent trusted source for a known copy.

    python -B "$d/zenny_receipts.py" $jobs
    python -B "$d/zenny_receipts.py" $jobs --id $rid --operation verified_file_copy --copy-jobs $copies --expected-sha256 $sha
    python -B "$d/zenny_receipts_test.py"
    python -B "$d/zenny_recovery_test.py"

The reader emits counts and never executes an operation. A successful process exit only means a report was returned. REQUEST_ONLY can still be in flight. RECONCILE, MISMATCH, INVALID_ID, UNAVAILABLE and UNVERIFIED require inspecting existing state. RECEIPT_ONLY means internally consistent historical records. COPY_MATCHES_RECEIPT additionally checks current bytes and length. EXPECTED_COPY_MATCH binds that comparison to the independent digest. Neither an aggregate nor a matching receipt authenticates its writer. Use trusted roots, a specific job ID and intended operation for decisions. For external effects check the target application before any repeat.

ZH-03/06 evidence on Zenny. Two existing jobs produced one receipt-only result and one matching copy. Two new synthetic file-copy attempts under different interpreters produced RECONCILE with BACKEND_RECEIPT_MISSING and no corresponding backend job directories. Both interpreters failed importing probe_desktop_lifecycle_v14 before dispatch. Both helper files are absent from the expected v28 layout. The default interpreter also lacks win32process. Parent pins still pass. Do not infer backend health from them. No backup restored, no GUI or login changes. Use native file operations for file work. The static layout fields are diagnostic hints for this deployment only.

A separate native Git export at 51511c4 exited deliberately with code 37 after five files. A fresh process used the existing Git copy receipt, wrote only the missing 27 in exclusive mode and verified 32 matches in 3689 ms. The next pass preserved all files and reported 32 matches in 765 ms. The regression uses the current commit and a disposable directory. This proves recovery of a partial export, not a Windows reboot, background worker continuity or replay safety for arbitrary writes. Next evidence is a real interrupted workload with independent output readback. No change to installed runtime manifests.
