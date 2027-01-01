# Zenny Harness 1.5.0

Use [Production](technique/production.md) for pinned local recipes and [art direction](technique/critique.md) to review the result.

[Art Studio](ART-STUDIO.md) adds project generation, image analysis, asset
search and local lessons. See [upgrade and recovery](ART-STUDIO.md#specialist-routes-and-recovery)
before switching an installation. Device adoption is tracked separately in
[ZENNY.md](../ZENNY.md).

[Workspace design and Windows verification](WORKSPACE.md) · [Operational baseline](../ZENNY.md#operational-baseline) · [Art Studio](ART-STUDIO.md)

Open **Zenny Harness** from Desktop or Start. Use **Settings / Cài đặt**
to switch English and Vietnamese, choose System, Light or Dark, and set
the close and notification behavior. The initial language is Vietnamese.
The expanded sidebar, Settings and Diagnostics show the version. A window already open during
an upgrade keeps its original version.

| To | Use |
|---|---|
| Check the child session | Overview → worker arrow. Confirm readiness again before child work. |
| Find a command | Ctrl+K, type a tool or page name, then arrows and Enter. Try Excel or ket qua. Alt+1 through Alt+8 select pages. F5 refreshes. |
| Track a report or browser batch | Jobs → Link folder. Select the job directory or its parent. Use Ctrl+F, filter or sort. Drag the divider for more room. In narrow windows open a row and press Esc to return. |
| Check a result | Outputs → select the file → preview, open, reveal or copy the path. Related job opens the recorded outcome. Back to outputs restores the selected file and filters. Verify again if bytes may have changed. |
| Check AI activity | AI agents shows tracked launches labelled by the MCP client where available. These names are self-reported. Expand Process details for PIDs. |
| Inspect archived stops | Diagnostics → Check archived receipts → View stopped jobs. Check actual effects before taking further action. |
| Use a tool | Toolbox opens independent windows. Drop a file into Copy file. Use Art Studio to prepare a study before running it. |
| Diagnose an interrupted write | Inspect the saved receipt, source and destination. Use the matching recovery tool only after checking the effect. |
| Keep the dashboard out of the way | Use the tray button. Double-click Pearl or choose a page in its menu to return. Exit closes the dashboard. Detached work and the child worker have their own lifetimes. |

## Material Maker 1.8

Open Toolbox → Material Maker or use the Material Maker button in Art Studio.
Choose a trusted local .ptex graph, profile, size and driver. Each run uses a
new job directory. Jobs and Outputs list saved receipts from all three callers.

The CLI command is `art material FILE SHA256 TARGET SIZE DRIVER`.
Use an absolute local path and its SHA-256. Targets are `godot` (Godot 4 Standard)
and `blender`. Use a positive pixel size supported by the installed driver. Keep the texture set within available memory. Drivers are `vulkan` and `d3d12`.
Full local stdio MCP exposes `zenny_material_export` with five string fields
`source`, `sha256`, `target`, `size`, `driver`. Scoped sessions keep their original tools.
`art doctor` and `zenny_art` report MATERIAL_MAKER_18 for the pinned WinGet files.

The embedded start scene waits for the local RenderingDevice before loading
the original 1.8 CLI. The executable and node/export assets are verified in a
private runtime. The Windows GUI installation and configuration remain separate.
Use trusted graphs with built-in profiles. The input hash covers the .ptex file,
not its external dependencies. Treat materials as active content. The process
runs locally under the current account.

Check `status=VERIFIED`, `exitCode=0`, and `files` under `output`. The exporter
checks PNG dimensions, Godot references, OpenEXR signatures and file hashes.
The job folder at `%LOCALAPPDATA%\ZennyHarnessMaterial\jobs\<job>` stores
result.json, engine.log, stdout.txt and stderr.txt when available.
Inspect it before retrying interrupted work. Historical receipts do not attest
to later edits. A busy engine returns failure instead of running two jobs in
the same profile. Run `python -B material_test.py EXE EXAMPLES_DIRECTORY`
on a machine with the pinned 1.8 package to test CLI and MCP.

## Installed session and upgrade

Use the versioned ZennyHarness.exe selected by the user's shortcuts. The
dashboard reads live worker health after the window opens and every 15 seconds
after a refresh while visible. The result includes heartbeat age, remaining
lease, pending jobs and unresolved work. A stale or failed observation
cannot authorize a new job. For the current session use the CLI.

    & $exe skill-context | ConvertFrom-Json
    & $exe status | ConvertFrom-Json
    & $exe child reliability-status | ConvertFrom-Json
    & $exe receipts | ConvertFrom-Json

The guide, interaction reference and app cards are UTF-8 resources in the
EXE. Both reference values are text. The dedicated image reads archived
receipt counts from its sibling ZennyHarness.History directory. Without
an archive it reports UNAVAILABLE. A new installation can still use native
copy and the available child routes.

Use [provision.ps1](provision.ps1) in a trusted checkout on Windows. Point
the destination at a new directory beside the verified worker package.
For an upgrade, supply the known original EXE and its independently recorded
digest. The script checks the installed binding, interpreter, notices and
package, builds in staging, checks the new and rollback images, then publishes
the new directory. No running process or queue is replaced.

    $result = ./provision.ps1 -SourceExe $prior -ExpectedSha256 $priorSha -Directory $new
    $exe = Join-Path $new 'ZennyHarness.exe'
    & $exe status | ConvertFrom-Json
    & $exe child reliability-status | ConvertFrom-Json

For a first installation without an earlier EXE, supply the provisioned
interpreter and verified package described below.

    ./provision.ps1 -Directory $new -PythonPath $python -PythonSha256 $pythonSha -WorkerId $set.workerId -RuntimePins $set.runtimePins

Both modes require Windows PowerShell, the Framework compiler, the selected
Python environment and the device-specific worker inputs. Install the art
tools and Krita integration separately where required. A clean Windows
image without those prerequisites cannot bootstrap from the EXE alone.

* Migrate the local signed-off launch scripts with [migrate_viewer.ps1](migrate_viewer.ps1).
  Supply SourceDirectory, Directory, SourceSha256, ExpectedSha256,
  LauncherSha256 and CheckSha256. Only the reviewed pin literals change.
  CheckOnly validates the new viewer without triggering a login.
* Run [switch_shortcuts.ps1](switch_shortcuts.ps1) with SourceExe,
  SourceSha256, TargetExe, ExpectedSha256 and a new BackupDirectory after
  verifying the release. It checks both old links and stages both replacements.
  If the shortcut is in a folder directly under Desktop, include
  `-DesktopSubfolder "My tools"` with the actual folder name on both
  upgrade and rollback. The script leaves other Desktop links alone.
  Keep the returned receiptSha256 separately. To restore, pass the same
  parameters plus -Rollback and -ReceiptSha256. Changed links need inspection.
* A fresh queue cannot indicate whether an earlier request completed. Use
  import-history once with the dedicated build to snapshot the original
  requests, receipts and matched copies. Reusing the same snapshot compares
  the inventory and rejects changes. No legacy dispatcher is started.
  STOPPED_UNCONFIRMED_NO_RETRY means the backend receipt is missing and
  the request was stopped. Check the actual destination before any new work.
* For historical sessions run
  `python -I -B -S workflow_history.py ARCHIVE --from-session ORIGINAL`.
  Recheck with `python -I -B -S workflow_history.py ARCHIVE --inspect`.
  This copies the recorded states, verified recipe inputs where available
  and matched stage receipts into a private evidence directory. Recorded
  completion is historical. No plan is dispatched and no queue is restored.
  Retain the originals for unselected files, compatibility and rollback.

## Scoped client operations

The trusted launcher writes a UTF-8 JSON array of strings into a private
directory and supplies the plan and its independently verified SHA-256 to
`ZennyHarness.exe mcp-scoped PLAN SHA256`. Use lowercase digests and absolute
local paths. The server offers one tool with no arguments. Its name starts
with zenny_ and uses the first two values joined by an underscore, with
hyphens replaced by underscores. Discovery performs no action. The default
MCP and mcp-task entry points keep their previous scopes.

| Example binding | Operation |
|---|---|
| `["child","reliability-status"]` | Read the current lease and job counts. The status route returns a worker summary. |
| `["child","workflow-start",SPEC,SPEC_SHA]` | Submit a checked specification. execute-interaction and execute-adaptive bind a reviewed JSON plan in the same way. |
| `["child","workflow-status",FOLDER,RECIPE_SHA]` | Inspect the controller's state. Use workflow-resume only after reconciling earlier effects. |
| `["handoff","prepare",SOURCE,SOURCE_SHA,"poco",PACKET]` | Bind one existing handoff command. Also supports import, verify, ack, accept and send. Transport uses the existing authenticated relay. |
| `["art","run",JOB,INTENT_SHA]` | Execute the approved job from art plan. Bind status or export separately for readback. Use the digest of its intent.json. |

A write claims the plan digest in its original directory before dispatch.
Keep that directory and claim across reconnects. An uncertain response
requires inspection of the destination, worker receipt or export. Moving
a binding or creating a different plan can defeat duplicate detection.
The client receives a selected result without paths or document contents.

Run `python -B scoped_mcp_test.py` with no arguments on a disposable Windows
fixture. With a trusted installed EXE argument it reads child state and
exercises a local synthetic exchange and dry job. For installed clients,
`python -B scoped_client_test.py EXE SHA256 --claude` invokes Codex app-server
and one signed-in Claude Code turn. No client is registered permanently.
The [Art observer](art_observe.py) records local worker costs and counts
foreground and clipboard changes. Pass an explicit matching backend for
native work. Inspect a saved job with --inspect instead of repeating a run.
A measured change alone cannot establish its cause. Unknown quota and usage
remain unknown.

## Display scaling

The GUI and tray entry points enable per-monitor DPI awareness v2 before
creating any windows. The WPF workspace and WinForms recovery dialogs scale
from a 96 DPI design. For displays smaller than the scaled form, scroll to
reach controls outside the viewport. Run `ZennyHarness.exe ui-test` to
inspect the rendered window DPI and `perMonitorV2` flag. An already open
window keeps its original DPI context until it is reopened. The setting
is local to the GUI thread and leaves other programs and Windows display
preferences unchanged.

The legacy recovery viewport accepts fractional wheel input, horizontal scrolling,
Shift + wheel and gesture pan. Forms retain their preferred size when the
available area shrinks. The desktop test sends synthetic DPI transitions,
then checks original bounds, fonts, anchors and dropdowns after returning.
It also exercises a restored minimized window. Physical displays and
precision touchpads need separate device observations.

## Device entry point and report handoff

For the integrated Windows install pass the trusted interpreter and three
independently reviewed, space-separated SHA-256 digests in this order.

```powershell
$pins = "$manifestHash $childManifestHash $backendHash"
./install.ps1 -Directory $dir -PythonPath $python -PythonSha256 $pythonHash -RuntimePins $pins
```

Keep the private UTF-8 python.path beside the installed EXE. For an independent
dispatcher, package the three verified files from the legacy worker directory.
Use absolute paths and digests from the reviewed deployment record.

```powershell
$set = & $python -I -B -S ./pack_worker.py $sourceDir $manifestHash $childManifestHash $backendHash | ConvertFrom-Json
if ($LASTEXITCODE -or $set.status -ne 'VERIFIED') { throw 'Worker package failed' }
./install.ps1 -Directory $dir -PythonPath $python -PythonSha256 $pythonHash -RuntimePins $set.runtimePins -WorkerId $set.workerId
```

The [packer](pack_worker.py) creates a sibling directory named
`ZennyHarness.Worker-<workerId>`. It checks the original and relocated dependency
sets and remaps the backend path in the child manifest. Existing package bytes
must match on reuse. The worker ID derives from the original inputs. The
installed image binds the new triplet separately and holds both manifests'
dependencies during dispatch. A missing private worker stops the operation.
The EXE never falls back to a different dispatcher to retry an action.

For a fresh session, append `--engine-map PLAN PLAN_SHA256` to the packer
command. The [map format](pack_worker.py) selects individual pinned files.
Use `evidence` for an explicit array of parent-only paths to preserve as
numbered binary snapshots outside the Python import directory. The packer
rechecks each original digest and binds the same bytes in the new location.
The plan hash participates in the worker ID. Existing jobs remain in their
original directories. Never move a running worker or replay an old request
into an empty queue.

Run `python -I -B -S pack_worker.py WORKER PARENT_SHA CHILD_SHA BACKEND_SHA --check`
with the **installed** pins. The two external counts describe only declared
dependencies. Verify separately that the dispatcher resolves the new engine,
that the session starts with the right interpreter and that the worker can
complete a controlled job. Keep Python bytecode caching disabled for every
launcher in the package. Unlisted executable inputs in the import directory
block dispatch. Store job output under its own job directory.

Keep the session engine, compatibility files and earlier package for existing
history, session transitions and rollback. Verify both images with
`deployment_audit.py --runtime --previous PRIOR_SHA --previous-version PRIOR_VERSION`
and the normal installation arguments. A packaging check alone does not prove
the session is available. Dashboard idle and busy states are worker reports.
Use `child reliability-status` for current identity, remaining lease, heartbeat
and pending work. A stopped or uncertain operation requires reconciliation.

Use `native-status` for a local check, `status` for a summary, `receipts` for
history and `child status` to inspect the worker. These commands do not start
a session. Run further operations only for the requested work in an available
session. The [explicit routes](Device.cs) retain the worker's existing plan,
receipt and session checks. Reconcile uncertain effects with the destination
before retrying. These routes are unavailable through the task MCP server.

For one reviewed TXT, TSV, PDF, DOCX or XLSX, use absolute local paths and
the expected recipient name. Obtain the pins from the trusted launchers.
On Windows use the following commands, substituting the actual receiver.
On POCO Debian replace `ZennyHarness.exe handoff` with
`python3 -I -B portable_handoff.py` from the matching checkout.

```text
ZennyHarness.exe handoff prepare SOURCE SOURCE_SHA256 poco PACKET
ZennyHarness.exe handoff import PACKET PACKET_SHA256 poco OUTPUT_DIR
ZennyHarness.exe handoff ack PACKET PACKET_SHA256 ACK_FILE ACK_SHA256
```

Transfer the exact packet through an authenticated private channel to the
recipient between steps one and two. Return OUTPUT_DIR/ack.json to the
sender before step three. Packets include all document bytes and metadata.
The receipt establishes readback at import time. It cannot identify the peer
or prove a later effect. Use one private output directory per packet. After
interruption reuse the same packet, pin and directory. A different transfer
requires a fresh packet path. Conflicting outputs are preserved.

The paired commands support one exchange over an existing authenticated
private relay. The relay carries packet.json to a dedicated inbox and
returns ack.json to the matching exchange directory. The launchers pass
the expected hashes separately. No listener or scheduled transfer is installed.

```text
ZennyHarness.exe handoff send SOURCE SOURCE_SHA256 poco EXCHANGE_DIR
python3 -I -B -S portable_handoff.py accept INBOX/packet.json PACKET_SHA256 poco OUTPUT_DIR
ZennyHarness.exe handoff send SOURCE SOURCE_SHA256 poco EXCHANGE_DIR ACK_SHA256
```

After a lost reply, reuse the same exchange, packet and destination. The
receiver checks the existing report and receipt before restoring an exported
acknowledgement. A changed destination, damaged report or mismatched hash
stops the exchange. For the reverse direction exchange the commands between
hosts and use `zenny`. Both programs also expose the read-only `verify` command.

```text
python -I -B portable_handoff.py verify PACKET PACKET_SHA256 poco OUTPUT_DIR
```

The command checks the recipient, packet claim, acknowledgement and current
report bytes. Missing evidence and conflicts stay visible. A verified result
says nothing about peer authentication, subsequent access or file safety.
Keep using trusted local directories and a separately authenticated channel.

## Continuity checks

- [DashboardDesktopTest](DashboardDesktopTest.cs) targets controls with window
  messages on a separate Windows desktop. It tests Unicode history search,
  caret position, scrolling, clearing and layout at both reported DPI values.
  Pass `EXE --monitors` to move the form across available displays and back.
  Pass `EXE --scroll 90` to open a visible test surface for 90 seconds.
  Scroll vertically and horizontally. It compares movement with native
  window geometry. Windows may report a touchpad as generic hardware.
  The counters distinguish that case from an explicit touchpad source.
- [Sustained checks](sustained_test.py) accept `EXE SHA256 RUN.jsonl --seconds 30 --interval 6`.
  Use `--summary RUN.jsonl` to read the local p50, p95 and missed targets.
  A measured batch includes setup, concurrent requests, independent
  validation and cleanup. The observer must see all four processes alive
  together. This experiment measures IDLE, Edge, DOCX and XLSX locally.
  It excludes network transfer, messaging and model response time.
- [ExcelVerificationTest](ExcelVerificationTest.cs) accepts `EXE --excel`
  for an Office machine. The simulated transient read refusal must recover
  with one write. A persistent failure, changed bytes or cell mismatch must
  remain visible. The harness never repeats the edit on a read failure.
- [reboot_test.ps1](reboot_test.ps1) prepares a disposable partial report.
  Retain the returned checkpoint digest separately. Verify with that digest,
  the same executable pin and directory after a separately authorized
  Windows restart. The script never restarts Windows or signs in. Use
  `-Practice` with a separate fixture to test same-boot recovery.

## Launch a single task from Codex or Claude Code

For a reviewed copy or single-page disclosure, use a short-lived stdio entry with
the independently verified EXE as command and three arguments
`mcp-task PLAN SHA256`. PLAN is an absolute local UTF-8 JSON file without a BOM.
Use the lowercase SHA-256 of the exact reviewed bytes, retained independently by
the launcher. Derive the task from current owner intent. A hash supplied alongside
a download cannot authorize that download. Keep inputs and plans private.

| Operation | Plan fields | Binding |
|---|---|---|
| `copy` | `operation`, `source`, `target`, `sha256` | Exact source bytes, local fixed drive paths, no reparse points, no overwrite of different bytes |
| `edge` | `operation`, `destination`, `steps` | One exact HTTPS page or loopback HTTP fixture. First step opens that URL. No other navigation step. Use wait, check, fill, toggle, click, scroll and pinned upload as needed |

Only `zenny_run_task` with no arguments is callable, once per process. Discovery
and initialize cannot reset consumption. After a lost reply or RECONCILE,
inspect the destination independently. Copies verify existing bytes before
reporting success. For Edge, put the plan in a private writable directory.
Before dispatch, the worker exclusively creates `.zh-edge-SHA256.claim`
beside the plan and flushes it. A reconnect using the same plan digest in
the same folder returns RECONCILE without starting Edge. An empty marker
also blocks replay. This records an attempt only. It does not establish
delivery. Retain the marker with the plan. Check the recipient before
authorizing a fresh plan in its own directory. Moving or modifying the plan,
losing the marker or using another client mode can bypass this local check.

File selection already exposes bytes and filename to the page. Authorize the
actual page, account, recipient and attachment before launch. Requests paused
by Fetch on the attached target may use GET or POST to that exact URL.
Other paused requests including redirects are blocked. This narrow mode suits
self-contained endpoints. It cannot govern new browser targets, all network
protocols, server forwarding, or an independent shell or unrestricted MCP.
Do not give a mixed-trust client a second unrestricted execution route and
assume this process covers it. No login, global config or trust list is changed.

Run `python -B bound_task_test.py EXE` for synthetic copy, junction, argument,
replay, redirect and two-recipient checks. The loopback sink records effects
even when the page sends on selection without a separate click.

## Checking a handoff

Run `python -B handoff_test.py EXE` for a temporary PDF export, a fresh
report reader, interruption after file publication and reconciliation with
a second client. The test checks that a stale success cannot hide a later edit.

Run `python -B client_task_test.py EXE EXE_SHA256` to test the installed
Codex app-server without a model turn. It receives only the bound copy
tool and checks the destination independently. An optional `--nonce`
accepts a public 32-character lowercase hex fixture identifier generated
on a second host. Compare the returned fixture bytes with the original
on that host. This script does not transport files between machines.
Use `--claude` only when a signed-in Claude Code turn is intended.
The second client receives a new tool bound to a copy of the first result.
Both use temporary configuration. Keep any actual job data out of this test.

## Local MCP over stdio

Use the absolute installed executable as the server command with one argument, mcp. The adapter uses the existing file and UIA implementations, reads newline-delimited JSON-RPC on stdin and writes responses on stdout. It runs on demand and ends at EOF. No network listener or persistent client registration. Each call runs synchronously, so a blocked UIA provider can delay later calls. No in-flight cancellation or media streaming over this interface.

| Tool | Required string arguments | Evidence |
|---|---|---|
| zenny_status | none | Application version, logical CPU count and optional agent projection |
| zenny_receipts | none | Aggregate archived job counts if available |
| zenny_copy | source, target | Absolute paths. Digest readback. Existing unequal destination preserved. |
| zenny_word_pdf | source, target, sha256 | Export a trusted DOCX using hidden Word. New PDF only. Compare page counts and file digests. |
| zenny_word_replace | source, target, expected, desired | Replace one unique literal in a trusted DOCX main story. New target only. |
| zenny_excel_replace | source, target, row, column, expected, desired | Replace a text cell in the first worksheet of a trusted data XLSX. One-based decimal strings. New target only. |
| zenny_controls | root, pid | Bound native descendant handles, roles and toggle state |
| zenny_read | root, pid, hwnd | Fresh bound control observation |
| zenny_edge | steps | Ordered Edge operations as JSON objects using the browser CLI fields below. One disposable profile per stdio connection, started on demand. |
| zenny_edge_close | none | End the current browser and release its profile. Next use starts fresh. EOF also closes it. |
| zenny_batch | steps | Ordered local calls with name and arguments. Returns completed receipts and remaining count. Use separate calls for images and browser work. |
| zenny_gpu | root, pid | Hardware WGC whole-window image, including non-client pixels |
| zenny_gpu_open | root, pid | Subscribe to continuous hardware capture and return first PNG |
| zenny_gpu_next | root, pid, token, waitMs | Read the latest full image or metadata only when unchanged |
| zenny_gpu_close | none | End subscription and release the image |
| zenny_dialog | path, sha256 | Select and verify an existing local file in an owned common dialog. |
| zenny_desktop_readback | source, directory, sha256, job | Check an uncertain click on a separate desktop using the original pinned plan. |
| zenny_desktop_browser | source, directory, sha256 | Start a pinned Edge batch on a dedicated desktop. |
| zenny_desktop_fonts | none | Enumerate a temporary Character Map font selector. |
| zenny_desktop_font | font | Set and read back an exact selector label. |
| zenny_desktop_pdf | source, directory, sha256 | Start an isolated desktop PDF job. Keep the job ID. |
| zenny_bundle_start | source, directory, sha256, format | Launch independent export. Save job ID. |
| zenny_bundle_status | directory, job | Check writer or recorded result |
| zenny_bundle_stop | directory, job | Request cancellation before remaining exports |
| zenny_list | root, pid, hwnd | Read native single-select ListBox indexes |
| zenny_select | root, pid, hwnd, expected, desired | Set selected index after checking old value |
| zenny_scroll | root, pid, hwnd, expected, desired | Set top visible index after checking old value |
| zenny_bundle | source, directory, sha256, format | Publish local report, resume matching intent |
| zenny_inspect_bundle | source, directory, sha256, format | Compare published files with receipts |
| zenny_preview | root, pid, maxEdge | Downscaled PNG, never enlarged. Use frame tokens from zenny_frame for changes. |
| zenny_frame | root, pid | Return metadata with token and one PNG of the specified client area |
| zenny_changes | root, pid, token, waitMs, intervalMs | Compare against the prior PNG. Return the first different image or metadata only on UNCHANGED |
| zenny_wait | root, pid, hwnd, desired, waitMs | Observe On or Off locally. Returns reads and waitElapsedMs. TIMEOUT includes last state. |
| zenny_matches | root, pid, hwnd, desired | Unicode comparison returns MATCH or DIFFERENT without echoing text |
| zenny_text | root, pid, hwnd, desired, expected, waitMs | Replace known text and read back. Empty strings are valid. STALE leaves changed content alone. |
| zenny_toggle | root, pid, hwnd, desired, expected, waitMs | One requested On/Off transition with prior state and decimal wait |

Use the token from the last image of the same window, including after reconnect. The token is a PNG digest, not an authorization credential. Pixels go to the requesting client. Keep private windows out of unrelated tasks. No desktop fallback or capture between requests. A fresh call still captures and encodes the initial sample. PrintWindow may block or return incomplete content. The wait budget applies between samples. Use CLI watch for continuous delivery and tile deltas.

Wait samples state locally between UIA calls with up to 16 ms sleep. It can miss brief transitions. The budget cannot interrupt a blocked provider. Use a separate connection for concurrent commands. Text arguments are visible to the calling client. Avoid secrets.

Identify the target independently. On disconnect check actual state before replay. A successful transport response may contain isError. Read the operation result. A batch stops at the first tool error. Earlier effects remain. DIFFERENT is an observation, so use expected for conditional edits. Never replay the entire batch blindly. Edge can submit data to websites and keeps state across calls on the same connection. Close it between unrelated sessions. CLI pipes remain available for Edge and continuous watch. An MCP client with this server can access local file copy and control actions with the user's process authority. Only connect intended clients. Use the existing permissions and trusted working directory.

Validation on Zenny used the installed MCP SDK client for initialization, ping, discovery and status. A separate temporary Codex app-server configuration discovered six tools without an inference turn. Claude Code connected to 0.4.0 in the trusted AI-Workspace with a temporary local registration, then the registration was removed. Trust settings stayed unchanged. The Windows CI test invokes the executable from a synthetic client and verifies native effects independently.

### Inspect one report from a client

Use the trusted EXE as a temporary stdio server with these arguments
when a client only needs a decision on a specific existing report.

    mcp-report SOURCE DIRECTORY SHA256 pdf|both|office

Supply absolute paths, the pinned lowercase source digest and one format.
This process exposes only `zenny_inspect_bundle` with an empty argument
object. Other calls, including batches and attempts to override the source
or destination, are rejected at dispatch. The response contains file states
and error codes without document content. Paths and the digest remain in
the local command line. Use trusted inputs and directories. This limits
only this server, leaving the client's other tools and permissions intact.

For a signed-in check, use a temporary configuration in an authorized
client. Ask the model to check the bound report and return the current file
states. Check the actual tool call, response, permission outcome and final
answer. Compare a fresh `inspect-bundle` result and hash the files locally
against their receipts. A client can exit successfully after a denied call.
Keep any explicit approval scoped to that invocation.

#### Codex CLI readback on Windows

For a trusted, previously exported Office bundle, run this optional local
check with Python 3.11+, a trusted Codex CLI on PATH and lowercase SHA-256
pins from your handoff. Use a trusted checkout. Do not run on untrusted
input, jobs or binaries.

    python -B codex_report_test.py EXE EXE_SHA256 SOURCE SOURCE_SHA256 DIRECTORY

This uses the experimental app-server protocol over stdio in a temporary
Codex home. One ephemeral thread binds the supplied EXE, discovers tools,
calls zenny_status and zenny_inspect_bundle, then exits. It requests no
model turn or persistent registration. Status may query the local agent.
Python separately hashes the current PDF, Word and Excel outputs against
their local receipts. The check does not authenticate the receipt writer,
validate the page layout or exercise a configured interactive client.

On 31 December, Codex CLI 0.179.0 discovered 35 tools in 0.18.1 and
verified an actual release report. An earlier temporary session also
retrieved the separate Edge print job receipt. Discovery alone does not
establish adoption by a signed-in model or the desktop app.

References: [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) and [tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools).

## Isolated Edge batches

Launch ZennyHarness.exe browser with redirected stdin and stdout. The EXE embeds Browser.js and starts the installed Program Files Node.js and Edge. The app owns a new headless profile and CDP pipes, with no debug listener. It does not inherit the user's logged-in browser. Use an existing authorized browser adapter for work requiring that session.

Each UTF-8 line is one JSON array of ordered steps. Keep the pipes open across batches to reuse the tab. Read one response per batch. Stop with the line stop or close stdin and drain output. A batch stops on the first unmet condition. Results contain ordered status codes, timing and optional element metadata, without echoing page text, URLs or submitted values. Times start inside the adapter and exclude process launch. Interrupted batches are not transactions.

| Operation | Fields and evidence |
|---|---|
| open | url, optional finalUrl for redirects. Bind the main document by loader, exact final URL and ready state. |
| inspect | selector. Returns tag, enabled, geometry presence and checkbox/radio state where applicable. No page text. |
| fill | selector, value, optional expected prior string. Dispatch input and change events and compare exact field content. Password and file inputs are unsupported. |
| toggle | selector, checked boolean, optional expected prior state. Click a checkbox only if needed and read back. |
| check | verify selector and equals string. Wait for a unique exact textContent match. |
| click | selector, verify, equals and optional expected prior witness text. Skip if the requested result is already visible in the DOM. Otherwise dispatch once and check the effect. |

Use CSS selectors in the top document. waitMs sets the polling budget for open and witness checks (default 10000), not a deadline for all browser operations. Use distinct, operation-specific witnesses. For example, a unique order reference is stronger than a generic success label. After RECONCILE or interruption, reopen and check authoritative state before any repeat. A false negative can cause duplicate writes. There is no automatic replay or guarantee of exactly-once delivery. DOM checks do not prove persistence, physical visibility or native input acceptance. Client disconnection does not revoke an already dispatched operation. Force-killing the entire process tree may leave temporary files.

The loopback integration test uses synthetic data. It independently reads the submitted Unicode value on the server, kills the launcher after commit without reading its receipt, opens a fresh profile and verifies the same save is skipped. It also checks a normal acknowledged save in a separate scenario, duplicate selectors, disabled and stale actions, timeout, checkbox state, compact output and cleanup. No external accounts or sites are involved.

## Unicode field feedback

The existing uia session accepts the following lines over stdin. Use a known field handle, identified in the intended application. Text tokens use standard Base64 of strict UTF-8, or a single hyphen for the empty string. This is encoding only. Keep the pipe local, never log requests or send credentials. No text is echoed in the JSON response.

| Line | Effect |
|---|---|
| matches HWND TOKEN [WAIT_MS] | Compare without modifying. MATCH or DIFFERENT. Default native read timeout 5000 ms. |
| text HWND TOKEN WAIT_MS [EXPECTED_TOKEN] | Replace the entire field. Optional prior value detects stale requests. Matching current content returns ALREADY_MATCHES. |

Preserve spaces, combining marks and line endings. Pass the actual CRLF for Windows multiline controls. Native EDIT uses WM_SETTEXT, with UIA ValuePattern or a length-checked native read for multiline controls. Other providers with ValuePattern use SetValue and require application-specific verification. Timeout is per native message or readback loop, not a bound on UIA provider calls. No simulated keys or clipboard writes. WM_SETTEXT may reset selection and undo history.

VERIFIED requires exact fresh readback. It does not imply submission or persistence. Inspect the application before retrying RECONCILE, including after disconnect. After client loss use matches on a newly identified target. The prior-value check is not atomic with user edits. A different or normalized result must be reconciled rather than replayed. Password fields are excluded from this comparison path.

Windows regression uses a separate offscreen Win32 process hosting standard EDIT controls. It checks native readback independently, stale state, disabled/read-only/password controls, clear, reconnect, long text, CRLF and decomposed Unicode. A development run with the app, stream and checkbox suites in parallel recorded a 2.725 ms warm median over 20 updates with native readback, p95 8.01 ms. Initial UIA-only single-line writes measured 2012 ms median on this fixture. These are not timings for Office, browsers or remote AI inference.

## Semantic control and feedback

Start ZennyHarness.exe uia HWND PID for one intended root window and its process. Redirect stdin and stdout. One request per line produces one JSON receipt. The session stays warm until stop or EOF. Decimal handles are local and short-lived. No automatic actions are read from window content.

| Request | Effect |
|---|---|
| controls | Discover same-process descendant windows with handle, UIA role, enabled flag and toggle state. No text or titles. Missing counts refer to skipped descendants. |
| read HANDLE | Query the root or one bound child again. A null state means there is no toggle information. |
| ensure HANDLE On 1500 Off | Expect Off and request On. The final expected state is optional. Use On or Off as the desired state. The number is a caller-selected wait in ms for message delivery and again for readback. UIA provider calls themselves can block. |
| stop | Exit the process. |

Identify the intended control independently when several controls share a role. The client can run watch with the same root and PID alongside uia. Native checkboxes use BM_CLICK, other toggle providers use TogglePattern. Providers can have focus effects. A command attempts at most one transition, so tri-state controls may require reconciliation. No global keyboard or mouse calls. Background UIA Toggle on the test checkbox raised InvalidOperationException without changing state. The native route is chosen before acting, never as a blind second attempt.

ALREADY_MATCHES means no action. STALE means the expected or rechecked state changed. VERIFIED means the requested state was read back on the same UIA identity. RECONCILE means an attempt was made but the resulting state is uncertain. Inspect current UI and app effects before any new action. On caller loss, query again. No persistent action journal is implied. HWND reuse inside a thread and changes between observation and dispatch remain possible.

The executable reports semantic verification. For independent visual confirmation a client must read the target effect, not merely the next frame. See feedback_test.py for an example using a synthetic form, native checkbox, application event count and exact streamed RGB. An actual Zenny run alongside the app and 1080p suites passed 20 changes, 20 no-op repeats and ignored three intermediate images. Warm median semantic latency 22.765 ms, combined median 35.45 ms, nearest-rank p95 53.04 ms. Foreground endpoints and clipboard sequence matched 20/20. These observations cannot establish continuous isolation, unrelated app compatibility or model latency. The test also forces an unchanged checkbox after dispatch and checks RECONCILE, disabled, stale, wrong PID and closed targets.

## Local realtime observation

Launch ZennyHarness.exe watch HWND PID INTERVAL_MS [png|tiles] with redirected stdin and stdout. Use decimal handles for a chosen window and its owning process. Interval is the desired minimum time between sample starts in milliseconds. The initial frame and changed frames are emitted as JSON lines. Metadata only by default. The optional png argument includes base64 client-area pixels, potentially sensitive. Keep pipes local and do not log images. No listener, microphone, desktop fallback, input injection or model calls.

Keep stdin open. Send stop followed by a newline or close stdin and drain stdout until the end record. Sequence numbers refer to changed samples within this process. captureMs and emitMs use its monotonic clock, before encoding for transmission. A writer can block on a full pipe. One pending sample is replaceable, bytes already in flight cannot be recalled. Drain continuously. A wedged target may block PrintWindow in the background capture thread. The client can terminate its own watch process. Exit 1 reports binding or capture failure.

The caller verifies window identity. PID and thread checks reduce accidental retargeting but cannot exclude handle reuse within a thread. No silent fallback to a wider region. Hidden or minimized targets are unavailable. Unsupported GPU surfaces can return blank or stale pixels. An unchanged stream is not proof of application success. The producer compares exact BGR rows before encoding. Metadata-only sessions do not encode PNGs. No desktop-scale FPS guarantee.

The Windows regression builds a separate offscreen nonactivating form and checks decoded pixels. A Zenny run at 640 by 360 and a 16 ms requested interval observed ten commanded changes with 19.18 ms median and 46.92 ms maximum command-to-PNG time via local pipes, excluding decode. Over 1513 ms including deliberate backpressure, 68 samples produced 29 changed images, 14 sent and 15 replaced. EOF, stop, target closure and incorrect PID tested. This is not model latency. See [source review](RESEARCH.md).

A repeat caught a real intermediate gray background erase in the test form. The fixture now paints in one pass. Four independent repeats on Zenny verified 40/40 requested pixel values. Pooled median 25.105 ms, nearest-rank p95 38.35 ms, max 44.94 ms. Each run replaced 15 queued changes under deliberate backpressure. Intermediate frames remain possible in real apps. Always verify the intended effect, not just any change.

## Changed regions (0.2.1)

Use watch HWND PID INTERVAL_MS tiles to request lossless partial updates. As with png this exposes the chosen window contents to the local reader. Begin with a full PNG and keep one canvas per stream. A full frame has baseSeq zero and replaces the canvas. For a delta, require baseSeq equal to the last applied seq and identical canvas dimensions. Paste each tiles entry at its physical x,y using its PNG dimensions. Edge tiles can be smaller than 128 by 128. Advance seq only after applying the entire update. Restart the stream for a new full image if the reader loses its base. Do not discard intermediate deltas independently.

When the producer replaces a pending update, resizes, or changes every tile it sends a full frame. The writer also checks base continuity. PrintWindow still renders the entire surface. High-motion content may see little benefit. This mode is opt-in. Ordinary png readers keep receiving full images.

Windows acceptance at 1920x1080. The offscreen fixture moves a 19x19 block between opposite edges. The optional measure.py uses Pillow locally to reconstruct every image and compare all RGB bytes. Run python measure.py APP_EXE FIXTURE_EXE tiles or png with the fixture compiled as in Windows CI. No additional app dependencies. Each run includes an initial image, a half-second idle period and twelve changes. Latency is from sending a change to receiving the JSON line, excluding decoding. Byte totals exclude the initial image and end record. CPU is cumulative process time for the watcher only, including startup, measured with GetProcessTimes.

| Version and mode | Median ms | Update bytes | CPU ms | Samples |
|---|---:|---:|---:|---:|
| 0.2.0 png | 77.75 | 132632 | 1703 | 36 |
| 0.2.1 png | 62.98 | 132929 | 1359 | 59 |
| 0.2.1 tiles | 18.72 | 11605 | 891 | 52 |

Single runs on Zenny with a 16 ms requested interval. All 13 images per run matched. The separate slow-reader test observed 11 replacements and a full frame after the gap. Resize to 641x361 also produced a full image. No GPU, network or model latency claim.

## Build and basic use

Build from the repository root on Windows with the .NET Framework 4.x C# compiler. Use an output directory outside the checkout.

    $app = 'agent-harness/personal-os/devices/zenny'
    $out = Join-Path $env:TEMP 'ZennyBuild'
    & "$app/build.ps1" -OutputDirectory $out
    $exe = Join-Path $out 'ZennyHarness.exe'
    python -B "$app/test.py" $exe

Launch the EXE for the dashboard. The Hide to tray button keeps the application open until Exit. Use the tray menu to reopen the window. For CLI use a pipeline in PowerShell so it waits for the Windows executable and reads JSON.

    & $exe status | ConvertFrom-Json
    & $exe receipts | ConvertFrom-Json
    & $exe copy $source $destination | ConvertFrom-Json
    & $exe tray

Copy takes a readable ordinary source file and an exact destination filename in an existing directory. Content only. A same-directory temporary file is flushed and hashed before a non-replacing move. The final destination is read back. Matching content returns ALREADY_MATCHES. Different content returns failure without overwriting. After interruption check the final file before retry. A hard stop can leave a .zh- temporary file. JSON success is on stdout, failures return nonzero. No file names or data are included in copy output.

Use the [current installation procedure](#installed-session-and-upgrade) for a dedicated worker. Legacy installations may still use a sibling ZennyUniversalAgent directory. For integrated or legacy diagnostics, python.path beside the EXE contains the absolute path to the trusted Python interpreter, UTF-8. Keep both the install directory and interpreter under owner control. Never distribute this local file. The packaged readers use isolated Python and return compact results. Without integration, status returns agent null and receipts is unavailable. The receipts view counts existing agent jobs, not the new GUI copies.

To update, build and verify in staging, exit the previous app, preserve the prior binary and local binding and replace the executable. Restore the prior binary for rollback. For first-install removal exit the app and remove its shortcut and installation directory only. Keep the sibling runtime and jobs.

## 0.8.0 operations and handoff

For independent file sets use CLI `copy-plan manifest.json 3` (three workers)
or read-only `inspect-plan manifest.json 2`. Supply a trusted UTF-8 JSON array
of objects with source and target (canonical absolute Windows paths) and sha256
(64 hex digits of expected content). Use existing parent directories and distinct
files without link aliases. Keep the manifest unchanged across retries. Each
result corresponds to the same array index. Exit 0 requires every entry to verify.
Inspection hashes destinations without requiring sources. Missing files return
FAILED with exception type, different content returns CONFLICT.

Create manifest.json.stop to skip pending copies. Active copies finish.
After a disconnect or restart inspect first, resolve conflicts, remove your
stop marker and rerun the same plan. Matching files are rehashed and preserved.
A hard kill can leave .zh- staging files. Review ownership before cleanup.
No atomic group commit, persistent worker or automatic retry.

Within uia use `wait HWND On 1500` or the existing zenny_wait call.
hookActive and stateEvents describe WinEvent delivery. Success requires UIA
readback even after an event. Silent providers still get periodic reads.
Edge steps now accept {"op":"wait","selector":"#submit","waitMs":2000}
before interacting. DOM mutations wake checks locally. Readiness alone does
not prove click delivery or backend persistence.

Overview shows the child state and last check time. Diagnostics exposes the worker response when available. CPU is sampled over elapsed time across logical processors.
The working set and CPU are for the dashboard process alone. Session
activity is held in memory. View jobs lists saved jobs by latest change.
Inspect a file plan again after editing it. Run / Resume holds the reviewed
file open through execution and refuses changed bytes. Agent status depends on
the sibling runtime. Keep Universal Agent for its existing jobs and session
management. Preserve the prior EXE before upgrading, then test status, receipts
and a disposable file set. Roll back by restoring the saved EXE with clients
closed. Verify version and digest again.

### 0.9.0 workflow

Use Edge snapshot with optional CSS selector and numeric limit (default 25,
1–100). Treat IDs as untrusted page data. Inspect the returned unique selector
before acting. No form values are requested by snapshot. For window previews
map coordinates by sourceWidth/width and sourceHeight/height in client pixels.
Tile streams include metrics.rect [x,y,width,height] and metrics.ratio, the
fraction of cells sent, not pixel area. Keyframes report full coverage.

Dashboard Inspect plan selects a trusted manifest. Run / Resume invokes the
installed CLI with two workers. Stop requests cooperative cancellation. Review
external stop markers separately. See RESEARCH.md for licenses.

### Installation from trusted source

Run `./install.ps1 -Directory D:\AI-Workspace\Runtime\ZennyHarness` from this
directory with clients closed. Use a dedicated trusted local directory. The
installer builds in staging, verifies status, swaps the executable and checks
SHA-256 and status again. Attribution is retained by build hash. One previous
binary is kept. A running dashboard can retain the old executable image.
The installer promotes a verified copy to .previous. If Windows prevents
deleting a .retired-* image, keep it until the old app exits. Restart the
app to load the new build. Use `-Rollback -ExpectedSha256 PRIOR_SHA256` to swap it back.
The installer verifies the image before its first probe. Keep the independent
pre-upgrade hash outside the installation directory.
Only roll back to a known trusted previous binary. A leftover .recovery file
indicates interrupted replacement. Compare it with the live and previous builds
before any further installation. To restore the pre-swap image close clients
and run `./install.ps1 -Directory DIRECTORY -Recover -ExpectedSha256 PRE_SWAP_SHA256`.
Use a digest independently recorded before the upgrade. Recovery verifies
the staged and restored images, keeps a displaced image under a unique name,
leaves .previous as found and clears .recovery last. If recovery itself is
interrupted, inspect the files again before using the same digest. Retain
displaced images and staging directories until reconciled. A previous image
may already match the restored executable. No client settings are changed.

### Checking a release and its runtime

For a read-only release check from the matching trusted checkout run
`python -B deployment_audit.py DIRECTORY LIVE_SHA256 VERSION --previous PRIOR_SHA256`.
Use the install result and the independently recorded pre-upgrade hash.
The check compares the live and rollback files, version, absence of a recovery
marker and the five bundled notices. It uses inspect-plan plus separate file
hashing. Omit --previous for a first install only. An existing unpinned backup
returns PARTIAL. The 0.20.0 audit invokes native-status without Python. A legacy image with
a configured interpreter fails this audit with its version unverified. No rollback is performed.

For an older installation using agent.py, supply `-PythonPath PATH -PythonSha256 HASH
-AgentSha256 HASH` at build or install. Compare the canonical interpreter
path and both SHA-256 digests against trusted installation and manifest
evidence before use. Keep python.path on device. A mismatch leaves the
diagnostic unavailable. A change to the interpreter or agent requires
refreshing the reviewed pins. Tool discovery reflects the filtered worker environment. The secondary agent’s Python imports and the OS account still need
their own protection. Child environment filtering limits inheritance, with
no claim of same-account isolation.

For a configured Windows installation add the runtime checks from the
same trusted source. Use an independently reviewed Python and Windows
PowerShell. Keep the previous build's version and SHA-256 in a separate
trusted record. Two builds with identical versions can require different
runtime files.

```text
python -EsB deployment_audit.py DIRECTORY LIVE_SHA256 VERSION --runtime --previous PRIOR_SHA256 --previous-version PRIOR_VERSION
python -EsB deployment_audit.py DIRECTORY VERSION --observe --previous-version PRIOR_VERSION --posture
```

The first form adds reflection-only inspection of embedded bindings before
the existing EXE probes. It checks the interpreter path and bytes, the
legacy dispatcher or both manifests and their files plus the integrated
backend. An unconfigured build cannot satisfy this runtime check. Compare
both images with the current dependencies before a swap. A conflict may
require restoring the earlier dependencies and notices alongside the image.
Never take pins from an unreviewed package.

The second form checks local consistency only. It skips EXE execution,
notice comparison and worker queries. Without independent anchors it
returns at most PARTIAL and a nonzero exit code. Both forms require trusted
local directories, manifests and an ordinary filesystem. Reparse points
in runtime paths are rejected. A matching process path does not establish
what is loaded. A process predating the installed file may have retained an
older image. Check actual worker state separately after verifying the inputs.
Signature verification, prior notices and reproducible build evidence
remain independent of this check.

Optional `--posture` projects native security indicators separately from
the deployment verdict. It changes no settings. Missing access or commands
leave UNKNOWN. The latest reported hotfix and update service state cannot
establish patch coverage. Connection profile totals, enabled inbound allows
from ActiveStore and Windows Firewall COM policy counts cover different
observations. Do not add them. The COM counters flag wildcard remote scope on
Public rules and the subset without application or service conditions. Other
conditions can still apply. Counts do not establish socket reachability.
No address, application name, interface identity or rule label is printed.

`ipv4` and `ipv6` count connected ActiveStore interfaces separately, including
virtual or loopback interfaces. Each counts once even with multiple non-dead
default routes. `defaultWithForwarding` counts those default-route interfaces
reporting forwarding enabled. `defaultWithDns` counts those with one or more
configured DNS server entries in the same address family. The resolver and
DNS-over-HTTPS (DoH) counts cover all connected interfaces. They count entries,
including repeated servers on different interfaces. A unique same-address
DoH template, automatic upgrade and upgrade without UDP fallback are successive
subsets. Missing DoH support leaves these three UNKNOWN. These observations
do not show route selection, resolver use, application overrides, encrypted
traffic or external reachability. The audit sends no test traffic.

`secureBootOsState` reads the Windows registry boot state. `shellBitLockerCode`
reports the raw Windows Shell property for the system volume. These are
secondary observations. They leave any unavailable firmware and volume
protection queries UNKNOWN. `defenderActive` counts active entries currently
reported by Defender without querying names or paths. Zero entries do not
establish the outcome of earlier detections. None of these fields changes
the deployment verdict.

#### Extension declarations

The normal posture report reads only Chrome and Edge force-install policy
counts. To review static extension manifests, append one or more explicit
local Extensions directories to a deployment audit. For example, substitute
the current installation and browser directories in these PowerShell commands.

```powershell
python -EsB deployment_audit.py $app $version --observe --extensions chrome $chrome --extensions edge $edge
python -EsB deployment_audit.py $app $version --observe --extensions chrome $chrome --extensions edge $edge --extension-baseline $privateReport $reviewedSha256
```

Use the same selection as the prior review. Keep that entire JSON report
privately as UTF-8, with a separately retained SHA-256 of the actual file.
The comparison reports changes to the selected manifests and declared host
patterns independently. Renaming, moving or updating a package can change
the result. A missing or changed baseline, different roots or an incomplete
read leave the comparison UNVERIFIED. The deployment exit status still
describes the application check.

The reader visits only the standard extension ID and numeric version folder
layout. Multiple versions can be present. Counts are per parsed manifest,
including Manifest V2 host declarations in permission arrays. Required,
optional and content-script categories overlap. All-host patterns include
`<all_urls>` and wildcard hosts across a scheme. Domain wildcards are
separate. Content-script exclusions may narrow access. Update URL labels only
recognize two literal store endpoints and do not authenticate a publisher.
The report omits extension names, IDs and URLs. Even aggregate fingerprints
can identify a collection and belong outside Git.

No profile settings, browsing history or session data are read. Check actual
enabled versions, site access, incognito access and sync independently in
the intended browser. READ means the selected manifest files were inspected.
It cannot establish coverage of unpacked extensions, other locations or
grants. Stop passing the optional flags to omit these on-demand checks.

### 0.10.0 hardware and report workflows

Run `python -B gpu_feedback_test.py EXE FIXTURE` with hardware capture on a
composed Windows desktop. One persistent MCP session checks each UIA
transition against a subsequent frame, rejects stale repeat requests and
checks the actual event count. Timings cover the local action through pixel
verification. A matching synthetic pixel does not establish a remote effect.

Run `gpu HWND PID [CHANGES-or-live [tiles]]` for a single PNG or a bounded sequence of
distinct PNGs. WGC uses hardware D3D11 and a free-threaded frame pool.
Size changes require rebinding. No new frame for three seconds ends the
sequence with TIMEOUT. On a slow reader the frame pool can drop changes.
A capture is not proof of a UI effect. Fully offscreen Zenny windows
returned black pixels during testing. Prefer watch or frame for these targets.
Keep Windows capture indicators enabled. No desktop-wide fallback.
Run gpu_test.py EXE FIXTURE --require for pixel checks on a hardware device.
Times in ms refer to stages on the device, not model or IPC latency.

`word SOURCE.txt TARGET.docx` builds a fresh Open XML document. It reads the
paragraphs, tabs and spaces back through the document relationship before
publication and verifies the published bytes. For a trusted document,
`inspect-word SOURCE.txt TARGET.docx` adds a separate readback through installed
Word. Editing and Word PDF printing also use Word. Edge batches accept pdf(target) for
an absolute new PDF path. A print receipt verifies file bytes, not page layout.

`bundle SOURCE.txt DIRECTORY SHA256 both` produces HTML, Edge PDF then Word
DOCX. Fresh DOCX and XLSX exports work without Office. Supply canonical absolute paths,
a dedicated existing trusted folder, strict UTF-8 text and its lowercase
SHA-256. Do not share this folder with untrusted writers. The intent and
receipts are local recovery data, not authentication. Create an empty stop
file there to stop before the next export. After interruption, run
`inspect-bundle` with the same arguments, check conflicts, remove your stop
marker and rerun bundle. Matching outputs are reused. Staged files with
matching receipts are promoted. Unreceipted pending files are preserved
for review before regenerating local exports. Published files without a
receipt require reconciliation. Never replay external sends using this model.
Run bundle_test.py EXE --word on a machine with Word, or omit --word for PDF.

With `gpu HWND PID 5 tiles` the first record is a full PNG, then sparse
changes use the same 128 px tiles and metrics as watch. Apply patches only to
baseSeq in the current stream. A missing base or resize requires a fresh call.
A full frame has baseSeq zero. Patches have no standalone image token. One
D3D11 staging texture is reused at constant size. Readback still transfers
the full texture. The savings are in PNG encoding and client traffic.

Use `gpu HWND PID live tiles` to keep the hardware session open across idle
periods. Read stdout continuously. Write newline-delimited key to request a
new full frame at the next WGC sample. The sample may precede a concurrent
repaint. Verify the effect separately. A key request cannot force an idle
provider to produce a new frame. Write stop or close stdin to finish with
STOPPED and counters. Drain pending records before closing stdout. On resize
or target loss, rediscover and rebind. Every new process starts at a keyframe.

### Working with real reports

1. Pin a trusted UTF-8 .txt or .tsv source. Preserve the original and use
   one dedicated output directory per input and audience. Select **both**
   for Word and PDF or **office** for Word, PDF and Excel. Use separate
   source files for a student handout and a teacher key. Check that answers
   and unseen prompts are absent from the student's copy.
2. In **Export reports** choose the file, directory and format. For a job
   that must survive closing the client, use `zenny_bundle_start` and save
   the returned ID. A fresh client can use `zenny_bundle_status` followed by
   `zenny_inspect_bundle` with the original source, directory, hash and format.
   Stop is cooperative. Wait for a terminal status and inspect actual files.
3. If the pinned PDF matches and only the Office outputs are missing, resume
   in that same folder with the same inputs. A new job ID is expected.
   Investigate conflicts first. Keep styled copies outside the receipt folder.
4. Use `inspect-word` and `inspect-excel` on trusted exports for content
   readback. For a formatted tracker with new formulas or moved cells, compare
   the source fields by row key and verify calculated counts separately.
   Test a change on an unsaved copy, including the missing-evidence case.
   Inspect the printed pages for clipping and unintended answers.
5. For multiple related outputs, pin each final digest in a trusted copy plan.
   Use `inspect-plan` from a fresh client and compare the destination files
   before handing them over. Keep approval and sending separate.

See [local acceptance evidence](../ZENNY.md#31-december-2026-local-workflow-acceptance)
for the exercised paths and limits.

### 0.11.0 Excel and report controls

Select Export reports in the dashboard. Choose a trusted UTF-8 .txt or .tsv file,
an existing dedicated subfolder, and PDF, PDF + Word or PDF + Word + Excel.
The WPF tool hashes the selected file while holding it open at dispatch. Inspect and resume using the same
input, folder and format. Stop is cooperative between exports. Closing the
dialog does not kill active work. External stop markers require separate review.

For CLI bundle and MCP zenny_bundle use format office to include report.xlsx
after the PDF and DOCX. Both existing modes remain supported. For a single
workbook use excel SOURCE.txt TARGET.xlsx or inspect-excel with the same
arguments. Tabs delimit columns and newlines delimit rows. Data is literal
text, including leading zeros and formula-like strings. No quoting dialect.
The writer checks workbook relationships, cell addresses and shared strings
in the staged XLSX and rechecks the published digest. `inspect-excel` and
existing workbook edits require initialized Excel. An Office dialog may
block them. The worker records the failure phase, HRESULT, rejected-call
retries and observed modal state. It never clicks a consent dialog or
repeats a write after an uncertain result. Use trusted workbooks only.

Starting in 0.18.1, empty fields produce genuinely blank cells. Spaces
remain literal. An empty desired value in zenny_excel_replace clears the
cell in the new copy. Old workbooks may contain zero-length strings that
Excel counts as values. Inspect trusted source data with inspect-excel
before relying on nonblank counts. Export to a new destination if needed.
A matching bundle receipt only verifies the original bytes.

Direct Word and Excel commands and `both` and `office` exports
accept UTF-8 `.txt` and `.tsv` files. For example, run
`bundle HISTORY.tsv DIRECTORY SHA256 office`. A `.csv` extension is rejected.
Read-only `inspect-bundle` can still check an older job against the original
source regardless of extension. PDF-only export is unchanged.
Word retains the tabs as text. Excel uses the same tab and line delimiters
for either extension.

After checking the source digest, bundle preflight rejects an unsupported
Office extension or XML-invalid text in a new DOCX. It checks new Excel
exports against the worksheet limits
of 1,048,576 rows, 16,384 columns and 32,767 UTF-16 code units per cell.
These failures return `INVALID_INPUT` with phase `preflight` and an error
identifying the failed check before any new intent, HTML or PDF is written.
Inspection and reuse of receipted workbooks skip the table scan.

Office operations use a separate invocation of the same EXE with a 90 second
budget per call. On timeout only that worker is terminated. An Office process
may remain. Inspect the job folder and actual application state before retrying.
Do not terminate Office instances by name. Run office_test.py EXE on Windows
with initialized Excel, Word, Node and Edge. CI tests timeout with a synthetic
worker, and runs hidden report dialog event handlers with the PDF route.

### 0.11.1 MCP hardware subscription

Explicitly open a visible composed target. WGC stays active across calls,
retaining only its latest changed PNG in memory. Next compares the last token
with that PNG. An empty token requests the latest full frame. ageMs measures
time since the retained image was published, not input latency. skipped counts
changed samples superseded before delivery. A change that returned to the
original image may produce UNCHANGED. On resize or target loss rebind.
Close when done. Opening a new target replaces this connection's previous
capture. EOF cleans up after the current synchronous call returns. Use finite
wait budgets as the connection processes one request at a time.

### 0.12.0 disconnected reports and list interaction

Use bundle-start with the same arguments as bundle. It starts a separate
invocation of the installed EXE. Keep directory and job from STARTED. Use
bundle-status DIRECTORY JOB from another client. UNKNOWN means no local
evidence yet, including the race before startup. A locked zh-ID.run indicates
RUNNING. An abandoned marker without zh-ID.json needs reconciliation. A
terminal receipt is historical. Use inspect-bundle for current hashes.
The folder must be trusted. Keep the small run and result files for handoff.
A disconnected client does not cancel the job. Host shutdown or a parent job
object can still terminate it. No automatic restart. Use bundle-stop DIRECTORY
JOB during execution. STOP_REQUESTED allows the current export to finish,
so the job may still complete. Run bundle again after inspection to resume.
The stop request only targets that ID. Job history in Export reports scans
immediate subfolders of an explicitly chosen directory. Counts are unverified
until inspection. Select the original text file to match the saved digest.

In a bound uia session use list HWND, scroll HWND EXPECTED DESIRED or
select HWND EXPECTED DESIRED. Indexes are zero based and -1 is no selection.
ListBox selection does not dispatch a parent change notification. Verify the
application separately. In Edge batches use scroll(selector) for nested
containers. The browser checks layout, identity, viewport hit and focus.
This operation does not click. Test with list_test.py EXE FIXTURE,
job_test.py EXE and browser_test.py EXE.

### 0.13.0 edits and isolation

Pass absolute paths and literal strings to the two MCP replacement tools.
Office opens the original read-only in a separate, hidden COM instance.
The edit travels to the bounded worker over stdin. Both routes verify a staged
copy before publication and reopen the final document. Inspect a target left
after a timeout or error before retrying. Use only trusted documents. Excel
edits are for plain data workbooks, excluding formulas, defined names, external
relationships and active parts. They verify the target cell. Word verifies
the main body text, not layout, fields or other stories. Separate COM instances
still share the user session. Run edit_test.py EXE with initialized Office
to exercise two concurrent edits, stale/ambiguous values, OOXML verification
and foreground sampling without printing window titles or clipboard contents.

Run desktop charmap to probe native interaction on a fresh, non-input
desktop object in the current Windows session and window station. It starts
a disposable Character Map, binds to its PID, sets one combo-box selection,
reads it back and cleans up the job. This confirms control state, not that
the parent processed a notification. No desktop switch. Desktop objects
do not isolate the clipboard, filesystem, credentials or user profile.
Run desktop_test.py EXE FIXTURE --require-charmap with a sibling Fixture.exe.

### 0.13.1 dedicated desktop reports

Run desktop-pdf SOURCE.txt DIRECTORY SHA256 or use zenny_desktop_pdf with
the same trusted inputs as a PDF bundle. Each launch creates a uniquely
named desktop object. The worker checks its own binding. Before publishing
a newly rendered PDF it confirms that at least one thread of the spawned
Edge browser process is on that desktop. No silent fallback on mismatch.
Use bundle-status and bundle-stop with the directory and returned job ID.
The terminal receipt records the desktop name and matching thread count for
new renders. Existing verified files can be reused without launching Edge.
Check current hashes separately with inspect-bundle and format pdf.

This separates UI surfaces, not Windows sessions, profiles, network access,
clipboard or credentials. Edge still uses a disposable profile. No switch to
the new desktop. No requirement to start another Windows login session.
desktop_pdf_test.py EXE launches two disposable jobs through CLI and MCP.

### 0.14.0 desktop actions

Use desktop-browser SOURCE DIRECTORY SHA256 with absolute paths, a trusted
UTF-8 JSON array of Edge steps and its lowercase SHA256. Use a local NTFS
job directory for atomic progress updates. The worker checks Edge thread
binding before each step. Use bundle-status DIRECTORY JOB after disconnect,
or bundle-stop DIRECTORY JOB to stop between steps. A live completed count
is a lower bound. After worker loss, RECONCILE requires independent readback
of the next effect before submitting any more work. Resubmission starts a
fresh profile and can duplicate effects. Receipts omit form values and URLs.
See desktop_browser_test.py for a loopback example with cancellation.

Use desktop fonts and desktop font "Arial" for the actual Character Map
combo on a temporary desktop. Selection is local to that control. No glyph
is copied. The dashboard offers a separate desktop for PDF-only reports.
All of these share the account, filesystem and station clipboard.
Office automation still uses hidden COM on the ordinary desktop.
Run office_recovery_test.py EXE on an initialized Office device to exercise
a conflicting workbook, preserve it, resume, and read both OOXML outputs.

### 0.15.0 file selection and uncertain effects

Use dialog PATH SHA256 with a full local path. The worker accepts its own
Windows Open dialog on a private desktop and checks the returned path and
digest. It does not attach to another application's dialog.

Edge upload(selector, source, sha256) selects a file in one empty, enabled
single-file input. Use an absolute path, lowercase SHA256 and a secure
context with Web Crypto. The page can consume the bytes immediately.
The driver reads the file into memory and stages it until session cleanup.
A failed post-selection check leaves the effect uncertain.

For a desktop-browser click, optionally include a witness pinned in the same
JSON plan. Use a trusted observation URL that works without the initial
cookies and an operation-specific, unique record, for example

    "witness": {"url":"https://example.org/receipts/42","verify":"#receipt","equals":"saved-42"}

After RECONCILE use desktop-readback SOURCE DIRECTORY SHA256 JOB and poll
bundle-status for the returned child job. In the dashboard, choose
Toolbox → Detached job recovery, select the trusted job folder and the RECONCILE job, then
choose Check receipt and select the original plan. A digest mismatch blocks
launch. The view follows the new child ID. Once the worker publishes
progress, even a missing final child receipt retains the parent ID and
checked step. An interrupted check leaves the effect UNCONFIRMED. The fresh worker
only opens the supplied URL and checks the DOM. Page scripts can run.
MATCH describes the observed state, AMBIGUOUS flags duplicate matching
elements, and UNCONFIRMED leaves the outcome unresolved. The original
receipt stays unchanged. Avoid automatic resubmission. A single click can
cause multiple HTTP attempts after connection loss. Use service-supported
idempotency keys where available. The loopback test models this server
behavior and verifies request counts before and after readback.

### 0.15.1 interrupted desktop workers

A dedicated browser driver observes worker pipe closure even during a pending
page check. Run readback_test.py EXE --kill-worker on Windows to terminate
the owned worker after the loopback POST and check profile removal, partial
progress and fresh readback. Ordinary CLI batches still drain after EOF.

### Print an existing Word document

    word-pdf SOURCE.docx NEW_TARGET.pdf SHA256

Use trusted files and absolute local paths. Supply the SHA-256 of the DOCX.
Word opens it read-only with macro automation disabled. The worker compares
the repaginated Word page count with the Windows PDF reader. Only the
launcher can move the staged output to a new final name. It checks the
digest before and after that move. Files with different formatting may
have equal page counts. Check layout, text and any sensitive metadata before
sharing. The source pin does not cover linked content, templates or add-ins.

After a lost connection, inspect the final path and any private `.zh-*.pdf`
stages. An interrupted run can leave a finished PDF or a temporary file.
Never automatically replace an existing destination. Run
`python -B word_pdf_test.py EXE --word` on a configured Office machine.
CI omits `--word` and tests stale inputs, conflicts and MCP validation.

### Interruptions and concurrent requests

The Office worker for a bundle retains the original intent lock and source
handle. It must receive both before starting COM. Another writer must wait
until the last holder exits. Recovery preserves a pending file with no
receipt and can regenerate a local export from verified input. Check
`inspect-bundle` first. The backup timeout for a lost launcher applies
to the harness worker. COM servers or a late external effect can outlive it.

    python -B office_recovery_test.py EXE --kill-parent
    python -B isolation_test.py EXE EXE_SHA256

The first opt-in check terminates its own launcher once the DOCX has been
staged. Timing can miss the intended interruption. The second runs IDLE and
Edge on separate desktops alongside verified DOCX and XLSX exports. It checks outputs, foreground events, clipboard notifications and
sequence numbers, plus last-input time changes. No clipboard data or input
payloads are read. An unavailable counter remains null. A listener can
observe changes independently. Overlap is between requests. An input time
change cannot identify a person. Zero observations cannot prove isolation
for other sessions or workloads.

For an opt-in series of four concurrent operations use this Windows command
from a fresh interpreter and a new private receipt path.

```text
python -B sustained_test.py EXE EXE_SHA256 RUN.jsonl --seconds 7200 --interval 120
```

The first batch starts immediately. Create the sibling RUN.stop to stop
between batches. A failed operation stops the series. A partial observation
stays partial even when every output passes. The collector uses
`GetRawInputData` with RID_HEADER during the bursts and reports only counts.
The header does not contain typed text, button data or pointer coordinates.
Device handles can represent virtual hardware. A missing handle or unclassified
event cannot establish physical input. There is no observation between batches.

### Open text in a disposable IDLE editor

Run `desktop idle PYTHON_EXE PATH.txt SHA256` with absolute local paths to a
trusted CPython installation (python.exe with IDLE and Tk) and a trusted
UTF-8 text file with consistent line endings. This CLI command launches the
IDLE editor in a new process and temporary profile on a separate desktop.
It targets only the new process's Tk-owned native Open dialog and sends
one Open request after reading back the filename. The editor checks the
selected file's identity and its actual text against the pinned file after
newline and UTF-8 BOM decoding. It exits without saving or running the file.
Use `python -B idle_test.py EXE` with that Python installation.

This covers one cooperative application, with no attachment to existing
editors. Different Tk control layouts can fail. A desktop object still
shares the Windows account, shell history and clipboard. Abrupt termination
can leave a ZennyIdle-* temporary profile.

### Disclosure checks in 0.21.0

The embedded Edge worker checks fill text and the actual upload basename and bytes before
selection. It rejects recognized credentials on the CLI, batch, desktop and scoped routes.
For an Edge task launched with mcp-task, it also checks every selection before navigation.
A step defaults to public. Set classification on the pinned fill/upload step to internal,
personal or sensitive for reviewed nonpublic data. Only the sensitive class accepts
explicitly confidential markers. The reviewed upload step can set opaque to true for
a known binary format. The byte pin still applies. A blocked task can surface as
RECONCILE. Inspect receiver state before any repeat. Generic Edge jobs preserve binary
support. Each browser child gets a separate temporary directory within its disposable
profile. Same-user processes retain OS access.

Use the same local detector with `node agent-harness/personal-os/sensitive.mjs NAME < FILE`.
Exit 0 means no recognized signal in UTF-8, 1 blocks, 2 marks unsupported or invalid input.
An email in a public sample, example key syntax or a private filename can be a false
positive. Encoded text, images, archives, unrecognized formats and novel secrets can
escape detection. The check cannot authenticate a signed-in site, establish a server's
final recipient or control independent browser targets. It does not inspect local copies.
