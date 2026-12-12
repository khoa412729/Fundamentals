# AI Command Center

[ACC current state — canonical entry](CURRENT.md) · [manifest](release.json) · [roadmap history](ROADMAP.md). The sections below are historical instructions and evidence; do not reinstall, deploy or reset based on them.

Status: v0.1 runtime verified on 2026-12-08 (PING-001 manual; PING-002 and TIME-001 scheduled, worker start 03:33:04 UTC, successful execution 1.761 s). v0.2 installed and live functional acceptance passed 9/9 on 2026-12-08 (six valid commands, three expected rejections). Runtime reports one worker trigger.

[Command Center](https://docs.google.com/spreadsheets/d/1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ/edit)

## Install
1. Open the linked spreadsheet, Extensions > Apps Script.
2. Replace the default Code.gs with [Code.gs](apps-script/Code.gs); save.
3. Select `install`, click Run, review and grant only the permissions required by this script. This processes the initial test and installs a five-minute trigger. No deployment as a web app or API key is needed.
4. Verify Commands row PING-001 shows DONE / PONG and a UTC timestamp. Append PING-002, PING, PENDING with blank output; confirm a scheduled execution changes it to DONE / PONG without manually running it.
5. To stop, run `uninstall`. The owner may also remove the trigger in the Apps Script Triggers panel.

## Queue protocol
Commands columns A:E: ID, Command, Status, Result, Processed UTC. Append new rows with a unique literal ID, exact allowlisted command, PENDING, and blank D:E. Never edit/reorder queue rows during execution; read back the submitted ID and later its actual result. Never fabricate DONE. Terminal statuses DONE and ERROR are not reprocessed. A retry requires a new ID. No credentials, student records, personal data, code execution, network access, or public sharing. Keep the spreadsheet owner-only. Script lock serializes worker executions but not manual edits; do not sort or edit active rows.

Commands: PING returns PONG; TIME_UTC returns UTC time. Other commands fail closed. Only these two harmless operations are enabled in legacy v0.1. Max 20 pending rows per invocation. The GitHub file is source of truth; the Sheets Registry is informational, not executable configuration. Changes to source do not deploy automatically.

Acceptance: connector write/readback, manual runtime PING, scheduled PING, unknown command rejection, duplicate ID rejection, uninstall. Only mark the runtime operational after actual readback. See Google documentation: https://developers.google.com/apps-script/guides/triggers/installable

## v0.2 — installed and functionally accepted
Source: [Code-v0.2.gs](apps-script/Code-v0.2.gs). Keep the stable [v0.1 Code.gs](apps-script/Code.gs) for rollback. v0.2 uses the same bound document and permissions; no broad Drive access, external network calls or AI API. Existing queue schema is unchanged.

| Command | Output |
|---|---|
| PING | PONG |
| TIME_UTC | UTC timestamp |
| SYSTEM_HEALTH | JSON with version, trigger count visible to executing account, timestamp and queue counts |
| QUEUE_SUMMARY | JSON status counts |
| LIST_SHEETS | Up to 50 tab names in this spreadsheet only |
| GENERATE_REPORT | JSON snapshot of counts and counts by known command, grouped unknowns |

The report is a snapshot in the Result cell, not a separate document. It includes the reporting command itself as PENDING, and reflects earlier results in the same batch. Overview sheet is a live spreadsheet-formula dashboard, independent of Apps Script.

### Upgrade and acceptance
1. Open the existing bound Apps Script editor from the Command Center (do not create a second project or add a second Code.gs). Replace its entire source with Code-v0.2.gs, save.
2. Run `selfTest` (8 pure assertions; no queue writes). Run `install` once to verify the sheet and retain the existing trigger if present.
3. Once installed, submit unique PENDING test IDs with SYSTEM_HEALTH, QUEUE_SUMMARY, LIST_SHEETS and GENERATE_REPORT. Do not submit candidate commands to a v0.1 worker: it rejects unknown commands.
4. Verify actual DONE output, version 0.2.0, and a time-driven execution. Test unknown and duplicate ID rejection before broader use.
5. Roll back by replacing source with stable Code.gs, saving, and running install. Do not retry terminal rows; submit new IDs.

Pure selfTest was executed against the candidate source in a JavaScript environment (8 assertions passed); all nine live queue tests passed, including actual Apps Script service calls and negative queue tests. Scheduled execution is consistent with the observed worker trigger and timestamps, but the v0.2 time-driven execution log was not directly inspected. Rollback, uninstall, sustained load and long-term reliability remain unverified. LIST_FILES, CREATE_DOC, CREATE_SHEET (new spreadsheet), EXPORT_PDF, BACKUP_DATA, SYNC_DATA intentionally deferred until a scoped permission design exists.

### Live acceptance evidence

- [Machine-readable acceptance record](acceptance-v0.2.json), 9/9 PASS, 2026-12-08 03:43:06–03:43:09 UTC.
- Commands!A5:E13: six DONE, three expected ERROR, zero PENDING. Including the three v0.1 tests, the queue contains 12 rows: nine DONE and three expected ERROR.
- Do not interpret the dashboard's 75% raw DONE rate as an acceptance failure; negative cases are intentionally retained.

## CI/CD

[Bootstrap and release protocol](CI-CD.md): GitHub Actions and clasp, gated by explicit release pointer. CI/CD v0.2.1 deployment and runtime accepted; see [acceptance evidence](acceptance-v0.2.1.json). For current release use release.json; historical manual instructions above are not the active deployment method.

## v0.3.0 — bounded Data Processing Engine (accepted)
 
Source: [Code-v0.3.gs](apps-script/Code-v0.3.gs). Existing queue format and permissions unchanged. Only the Data tab in the bound workbook is read by these new commands. Row 1 is the header; maximum 500 data rows and 20 columns. No personal records or credentials; the initial example is synthetic. Do not edit Data during the worker's run. No arbitrary target, external data or file access.
 
- DATA_PROFILE: active row and column counts, per-column counts of blank, number, text, boolean, date, formula and other values. Positions are one-based; no raw cell values or headers returned.
- DATA_VALIDATE: strict completeness gate. Empty dataset, invalid or case-insensitive duplicate headers, missing cells within active rows, interior entirely blank rows, formulas or other cell types make valid=false. A validation finding is a successful command execution (DONE), not a transport error. Formulas are detected, not evaluated by the script; Sheets may already have calculated them.
- DATA_SUMMARY: numeric count/min/max/mean per column; numbers only, excludes formula results, blank and nonnumeric values. No numeric values returns count=0 and null min/max/mean. Nonfinite mean returns null.
- Missing or oversized Data sheet: ERROR. Command exceptions isolated to the affected row with a generic error. Result and Processed UTC format enforced as literal text per processed row.
 
Self-test: 23 assertions. Runtime accepted 7/7; see [v0.3 evidence](acceptance-v0.3.0.json). Synthetic fixture: four records, numeric column 3 values 10/20/30/40; one missing Note. Expected validation valid=false with missingCells=1; summary mean 25. Previous release retained. Rollback and load testing not claimed.

## v0.4.0 — Multi-step Workflow Engine (accepted)

[Source](apps-script/Code-v0.4.gs). Uses existing Commands A:E and bound workbook only. No OAuth expansion, new trigger, arbitrary script execution, external access or new file creation. All plans are fixed in versioned source, not editable from queue cells. Max five steps; dependencies must refer to earlier unique step IDs; no recursive workflows or dynamic expressions. One worker invocation executes the workflow; step results and terminal outcome are recorded in the queue Result JSON. No durable per-step checkpoints, resumption, retry, parallelism or compensation yet. Do not edit the input tab during a run.

| Command | Purpose |
|---|---|
| WORKFLOW_LIST | Lists three plans and dependencies |
| WF_SYSTEM_CHECK | VERSION → PING → SYSTEM_HEALTH; each step gated |
| WF_DATA_AUDIT | DATA_PROFILE → DATA_VALIDATE (strict valid=true gate) → DATA_SUMMARY |
| WF_DATA_REVIEW | DATA_PROFILE → DATA_VALIDATE → DATA_SUMMARY; findings allowed, step execution errors still block dependencies |

Data workflows reuse a single bounded analysis of the Data tab; no raw values returned. Reads of values/formulas are separate API calls, not a transactional snapshot. Queue DONE means the workflow ran and reached COMPLETED or BLOCKED; ERROR means FAILED (step execution error). Inspect outcome and per-step DONE/BLOCKED/ERROR/SKIPPED. A blocked gate preserves findings, dependent steps are not invoked. New IDs required for reruns. Existing commands unchanged.

Acceptance plan: CI 41 assertions; CD source readback; live version, health, ping, catalog, system check, strict audit blocked on existing synthetic missing cell, review completes with numeric mean 25, unknown command rejection. Pure test also covers clean audit and execution failure, invalid plan, gate and bounded shared read. Live clean branch and failure scenarios require separate controlled tests; no load or rollback claims.


## v0.5.0 — Scheduling & Error Recovery (accepted)

[Source](apps-script/Code-v0.5.gs). Commands A:E unchanged; F = Not Before UTC (optional canonical UTC ISO timestamp with milliseconds), G = Checkpoint JSON (worker-owned; never edit). Keep owner-only edit access. All old commands remain synchronous; new JOB commands are persistent. One step or recovery transition per job per worker invocation. Existing five-minute trigger; no precise-time guarantee. Queue status stays PENDING until completion, BLOCKED or FAILED; inspect G during progress and D on terminal status. Only literal IDs/commands and timestamps; no formulas. Never edit, sort or delete active rows or checkpoints. Drain active jobs before release/rollback; checkpoint schema and runtime version pinned.

| Command | Purpose |
|---|---|
| SCHEDULER_STATUS | Counts active, scheduled, waiting retry, interrupted and invalid pending jobs |
| JOB_SYSTEM_CHECK | Persistent version, ping, health |
| JOB_DATA_AUDIT | Persistent strict audit |
| JOB_DATA_REVIEW | Persistent permissive review |
| JOB_DEMO_RETRY | Explicit test only: first PING attempt fails synthetically, then succeeds |
| JOB_DEMO_EXHAUST | Explicit test only: all three PING attempts fail synthetically; dependent health skipped |

Retry: max 3 attempts total per step; minimum backoffs 60s, 120s, rounded up to trigger availability. Retry only conservatively recognized transient exceptions or interrupted in-flight attempts; ordinary ERROR output, nontransient exceptions and quality gate findings are not retried. No raw exception text stored. Persist attempt intent, then completed step; read-only operations may be repeated if interrupted between execution and checkpoint. Completed steps are not replayed with intact checkpoint. No exactly-once guarantee or transactional protection against concurrent manual edits. Snapshot is aggregate-only, frozen after the first successful data step; underlying Sheets values/formulas read separately. Per-checkpoint size max 40k chars; max 20 transitions/commands per invocation, 240s soft budget between rows. Checkpoint stored in G even at terminal state. No recurring job schedules, parallelism, arbitrary plans, cancellation, or compensation yet. Existing trigger is reused. Demo failures do not alter real Google services.

Self-test: 61 assertions. Live acceptance requires source readback, normal job progress across distinct worker invocations, not-before time, retry success and exhaustion, strict audit blocked with dependent skip and permissive review completes. Synthetic faults only; crash interruption tested in self-test, not by terminating live worker. No load, rollback or quota guarantees.


## v0.6.0 — Operational Hardening (accepted)

[Source](apps-script/Code-v0.6.gs). Existing Commands A:G unchanged. Ops A1:B2 contains literal Setting/Value and Worker mode RUN or PAUSE; missing/malformed/formula control fails closed. Worker checks before each pending row, finishes an in-progress transition, records generic telemetry in Ops B4:B7. PAUSE is honored only by v0.6+; prior runtime ignores it. Drain all jobs and stop submissions before release or rollback. No new scopes or triggers.

Checkpoint schema 2: SHA-256 of JSON.stringify(state), with envelope {algorithm,state,digest}; verify checksum, identity, version, step definition, gate and event trace before resuming. SHA-256 is an unkeyed integrity check, not authentication; trusted owner-only edit access required. No active schema-1 migration; drain before upgrades, keep terminal records unchanged. CHECKPOINT_CHECK inspects pending jobs (no raw results); OPS_STATUS reports mode and limits. 1000 queue rows hard cap, 20 transitions/commands per invocation, 240-second soft budget checked between rows, 40000-char result and checkpoint limits. Queue over cap fails closed with Ops telemetry; do not delete history without backup. Individual row failures are deferred with checkpoint preserved; no guarantee of recovery from quota or storage outage. No automatic deletion or compaction.

Release manifest revision>=6 requires intent (promote/rollback), previousVersion, and recent drained-queue attestation; CD verifies attestation shape and age (15 minutes), direction and baseline source before pushing. Attestation is supplied by the orchestrator after reading Sheets; GitHub cannot independently access live queue with existing OAuth scope. Old runtime ignores PAUSE, so no concurrent submissions during rollback. Source readback and manifest comparison remain. No atomic remote CAS. Regression: previous sources continue to run self-tests, target 77 assertions plus six release guard checks. Actual source rollback and re-promotion readbacks passed; runtime smoke acceptance passed 30/30 on 2026-12-08 at 17:33:06 ICT. All six terminal persistent checkpoint SHA-256 values independently recomputed and matched; observed prefixes, event traces, retry backoffs, dependency skips, scheduling and batch continuation verified. 26 DONE and 4 expected ERROR; zero unexpected failures. See [final acceptance evidence](acceptance-v0.6.0.json). Rollback runtime probe, actual worker interruption, sustained load and long-term OAuth remain untested.


## v0.7.0 — GitHub monitoring (accepted within scope)

Revision 9, existing trigger, read-only GitHub bridge; [acceptance](github-bridge/monitoring-acceptance.json). 26 registered commands include three newly verified monitoring commands and one unauthorized dispatch command. 6/6 live smoke, checkpoint integrity and exact GitHub run readback verified. Historical v0.6 acceptance preserved. No new write grant, dispatch or recurring schedule.


## v0.8.1 — autonomous monitoring (accepted within scope)

Revision 11; [runbook](autonomous/README.md), [acceptance](autonomous/acceptance.json). Monitor ON with fixed 30-minute slots through existing trigger. Worker reserves budget, reads and corroborates run, closes attempt, logs change/exception in Monitor. Dispatch is hard disabled. Initial v0.8.0 integration defect repaired. First real slot and legacy bootstrap accepted; later slots and fault recovery verified in fixtures only.


## v0.9.0 — registered orchestration accepted

Revision 12; first daily review COMPLETED 3/3, bootstrap 3/3, 9/9 offline evidence checks. [Acceptance](orchestration/acceptance.json). Existing monitor and trigger retained; no dispatch. Pending admission not directly captured; circuit and recovery fault cases fixture-tested.


## v1.0.0 — production reliability (runtime acceptance open)

Revision 13, CD source readback PASS; existing worker RUN and Reliability ON confirmed. [Runbook](reliability/README.md), [checkpoint](reliability/checkpoint.json), [acceptance](reliability/acceptance.json). Archive and live health verification depend on worker receipts; 24h soak separate. Preserve all historical receipts.


Revision 13 live smoke 3/3; actual archive movement and independent replay 8/8. All 12 pre-archive rows preserved; 14/14 receipts validated. PASS_LIMITED_SCOPE; recovery and runtime incremental audit remain open. 24h soak began with a transient exception; no 24h acceptance. [Acceptance](reliability/acceptance.json).


Functional scope closed after observed next-slot recovery and runtime archive full-chain audit. Original soak retains one exception; 24h acceptance remains separate. [Recovery evidence](reliability/recovery-evidence.json).
