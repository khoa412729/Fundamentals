# AI Command Center — v0.2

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

[Bootstrap and release protocol](CI-CD.md): GitHub Actions and clasp, gated by explicit release pointer. Current v0.2 runtime remains accepted; CI/CD authentication and remote verification pending.
