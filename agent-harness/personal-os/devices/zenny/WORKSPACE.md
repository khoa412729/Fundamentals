# Windows workspace 1.5.0

In Art Studio select Production for recipes or a selected editable revision. Use Compare images for selected PNGs, Archive files for a flat selection, Restore project for a fresh copy, or Game copy from GLB for a rigid LOD. For an ordered board with a style reference or a protected region use a [comparison recipe](technique/comparison.md). A nested archive uses project-relative keys. Jobs and Outputs expose revision handoffs. Verify the selected main file before use. [Guide](technique/production.md).

Use **Edit layers / audio** in Art Studio. With no job selected this
opens Physical Paint. After a paint job it reopens the layers. After a
Godot job it writes a two-track Audacity project. For previous jobs use
[the CLI](ART-STUDIO.md). The editor saves to a new folder.

## 1.4.0 · Revisions and studies

Open **Art Studio** for a study, project or analysis job. Choose **Guides**
to browse embedded references and **Assets** for an explicitly selected
catalog request. Projects retain editable sources in their job folder.
[Release scope and recovery](ART-STUDIO.md). The
[1.4.0 acceptance run](../ZENNY.md#art-studio-140--release-work) includes
Desktop and Start launches and a wet study selected, prepared and run in
Vietnamese. Use Related studies on a completed image to compare local
observations. Recheck cache in Assets verifies matching files offline.

## 1.3.0 · First studio workspace

On 1 January 2027 ICT, Desktop and Start
each opened the installed 1.3.0 workspace. The UI test rendered eight pages
at 192 DPI. The Vietnamese dashboard listed an active Krita job. Art Studio
prepared and ran a 1,000-stroke dry study. CLI readback verified its export.
A separate dry job paused, resumed and cancelled without publishing a final
image. See [Art Studio results](../ZENNY.md#art-studio-130--release-work).
The sections below record the earlier builds.

## 1.2.0 · Material Maker

Toolbox search and Art Studio open the [material exporter](README.md#material-maker-18).
The Jobs and Outputs pages include receipts saved by the local CLI and MCP server.

On 1 January 2027, launches from the grouped Desktop shortcut and Start
Menu both opened 1.2.0. Toolbox search returned Material Maker. The
deployment audit verified the current and previous images, five attribution
files and both launcher manifests (25 parent and 142 child files). If a
clean Windows checkout reports mismatched attribution files, check the
working tree with `git ls-files --eol` against [.gitattributes](.gitattributes)
before replacing any files. Git can hide CRLF differences in a clean diff.

## 1.1.2 · Windows follow-up

* Reproduced a lost image selection after following its job. Jobs and
  Outputs now have independent in-memory view state. Narrow windows use
  a list and a full-width detail view. Enter opens a selection and Escape
  returns to the list. Navigation and quick links use stable job and file keys.
* Command search uses the same tool descriptions and aliases as Toolbox.
  Vietnamese search folds tone marks and đ. Titles rank ahead of descriptions.
  Empty command results offer a route back to the full catalog.
* Diagnostics explains a requested finish, separates the current queue from
  historical checks and links to the stopped archive subset. Raw receipts
  remain available under details. The archive check no longer inserts a job.
* Jobs merge a local submission with the corresponding detached record
  only for a matching directory and job ID. The export form shows the
  expected files and follows a submission to its verified PDF.
* AI agents separates process counts from tracked jobs. Successful background
  launches through the general MCP server can carry a recognized client label
  from initialization. This applies to bundle start, desktop PDF, browser and
  readback launches. The UI only reads jobs already in scope. Client labels
  are self-reported, never trusted for identity or authorization. The volatile
  per-user SessionJobClients registry key stores a label under a digest of the
  folder and job ID. No arguments or paths are stored there. These hints
  expire when the hive unloads. Older and unlabelled jobs stay unattributed.
* On Zenny, the installed binary rendered all eight pages at 192 DPI.
  JobIndexTest passed the lifecycle, folder and job matching, saved product
  and Vietnamese search checks. Both shortcuts were switched with a rollback
  receipt. The child session stayed stopped. Retain 1.1.1 for rollback.

## Product decisions and implementation

**UX-01 · Audit.** The 1.0.0 client area at 192 DPI was 1472 × 1160
pixels. The home screen gave process metrics as much space as worker health.
A disabled session selector and a large receipt text box separated the file
tools. Detached work and Art Studio lived in separate dialogs. One sample
exposed 24 UI Automation descendants as panes, including action controls.

**UX-02 · Interaction.** Overview leads with the child worker, next actions,
recent work, outputs and detected applications. History remains separate
from the current sample. Gold signals attention. A reduced-motion-aware
Pearl changes opacity during checks or worker activity. No animation
estimates progress. The Windows rail, command search, tool windows and
resizable details use the space available on the desktop. See the
[usage guide](README.md). The POCO reference was 6.0.3-poco/146.
Its Kit, PearlScene, HarnessOverview and page sources matched between
main 557baca and rebirth 321b40c. We read the installed version and
readiness without opening Harness over the phone user's screen.

**UX-03 · Framework decision.** WinForms retains the simplest path to
the existing dialogs and a lower measured footprint. Its original
pixel-based layout required manual scaling, scroll routing and anchors.
Framework WPF lets this build use existing Windows assemblies, layout
measurement, automation peers, reusable visual templates and vector text.
WinUI 3 would require bringing Windows App SDK deployment into the current
Framework compiler workflow. Avalonia would add a toolkit and packaging
dependencies without a current cross-platform target. Neither alternative
was benchmarked. The WPF measurements below are the cost of this choice.
There is no new service, broker, network dependency or third-party UI kit.

**UX-04 · Shell and design resources.** Workspace.cs owns navigation,
commands, session lifetime and tray behavior. WorkspaceTheme.cs defines
semantic brushes and high-contrast overrides. Workspace.xaml is an embedded
dictionary for keyboard focus, buttons, text inputs, selection and scrolling.
Use Txt, Glyph, Btn, Card and Row to share typography and control behavior.
Default body size is 14 device-independent units. Secondary text uses 12–13,
sections 17, page headings 26. Segoe UI and Fluent Icons use Windows
fallbacks. Recreate the bundled Pearl.ico with Node and ImageMagick via
`node pearl.cjs` in this folder. Neither tool is needed to use the icon.

**UX-05 · Jobs.** WorkspaceIndex projects session entries, Art Studio
records, child and workflow directories, archived receipts and linked
folders. Reports and browser jobs reuse Bundle.Status. Receipt states
describe what was recorded. A historical copy can have changed. Uncertain
effects require inspection before another dispatch. An active Jobs or
Outputs view rescans every two seconds during work. A new selection or
filter can be made without waiting for a worker probe.

**UX-06 · Toolbox, applications and environments.** Separate windows
support file copy and plans, documents, browser inspection and PDF, batch
plans, targeted window observation, report export and Art Studio.
Native recovery dialogs remain available in English. Application detection
uses Windows process names. It cannot establish which model is signed in,
whether MCP is connected or who initiated an unlabelled job. A separate
desktop shares account permissions. No sign-in or child launch is implicit.

**UX-07/08 · Outputs, settings and lifecycle.** Preview images, inspect
the job, reveal files, and recheck supported digests. Diagnostics exposes
heartbeat, lease, raw details and archive checks. Preferences under
HKCU\Software\ZennyHarness\Workspace include linked folder paths, window
size, theme, language and tray options. Unlinking leaves files intact.
Session-only history ends with the process. Hiding suspends worker probes.
Known active jobs continue to be checked. Exiting the dashboard does not
cancel detached work. Stop requests target a selected job.

## UX-09 · Measurements on Zenny

Three launches per version on the same 14-logical-processor Windows device
at 192 DPI. Medians below use a responsive top-level window, 3.5 seconds
for initial load, about five seconds each visible and minimized, and 20
WM_NULL probes per launch. CPU times are accumulated process milliseconds.
The baseline had a live idle child session. The later release observed a
stopped session. Client sizes and workload differ. The samples do not
isolate framework overhead or establish long-run performance.

| Measure | 1.0.0 | 1.1.1 |
|---|---:|---:|
| EXE bytes | 437248 | 846336 |
| Responsive window, ms | 363 | 384 |
| Initial peak working set, MiB | 56.4 | 178.2 |
| Visible working set, MiB | 55.7 | 177.4 |
| Visible CPU ms per sample | 15.6 | 62.5 |
| Minimized working set, MiB | 55.8 | 177.5 |
| Minimized CPU ms per sample | 0 | 187.5 |
| Median of per-run p95 message times, µs | 897.1 | 1117.7 |
| Archive interaction peak, MiB, single sample | 57.3 | 210.7 |

The later archive sample followed several page and theme changes.
Minimized samples are distinct from tray residency. Longer profile runs
should separate JIT, WPF rendering, background work and history scans before
choosing memory or CPU targets.

## UX-10 · Delivery checks, 1 January 2027 ICT

* Windows build from 2a97f51. The 1.0.0 rollback image, signed-off
  launcher scripts, notices, dedicated bindings and companion tools were
  checked during side-by-side provisioning. Viewer migration ran CheckOnly.
  Both Desktop and Start shortcuts were switched with rollback receipts.
  The Desktop link opened a responsive 1.1.1 window. Private images,
  paths, screenshots and receipts stay outside the public repository.
* Reviewed captured dark/light, Vietnamese/English, overview, jobs, files,
  diagnostic and compact states. The first compact rail clipped icons.
  A second capture at 1424 × 969 verified the shorter, centered rail.
  Maximize and restore were exercised in 1.1.0. The WPF smoke check renders
  all eight 1.1.1 pages. A separate Windows test exercised a routed F5,
  tray hide, Jobs menu restore, Art Studio opening and tray exit.
* On-device test.py, job_test.py, browser_test.py, mcp_test.py,
  bundle_test.py, desktop_browser_test.py and desktop_pdf_test.py passed
  on 1.1.1, including disconnect, stop, output inspection and two concurrent
  PDFs on distinct desktop objects. Art tests ran on 1.1.0 and the later
  Outputs page displayed the generated image.
* Worker readiness changed from READY to stopped during the work. Both
  the previous and new executable reported the stopped state. No session
  restart, replay, authentication change or queue migration was performed.
  Child execution across the transition remains unverified. Physical
  monitor transitions, screen reader sessions, sustained tray loads and
  fresh native Krita or Blender runs remain follow-up checks.
