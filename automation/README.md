# AI Command Center — v0.1

Status: source committed and native Sheets queue provisioned; Apps Script runtime installation and live acceptance pending owner authorization.

[Command Center](https://docs.google.com/spreadsheets/d/1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ/edit)

## Install
1. Open the linked spreadsheet, Extensions > Apps Script.
2. Replace the default Code.gs with [Code.gs](apps-script/Code.gs); save.
3. Select `install`, click Run, review and grant only the permissions required by this script. This processes the initial test and installs a five-minute trigger. No deployment as a web app or API key is needed.
4. Verify Commands row PING-001 shows DONE / PONG and a UTC timestamp. Append PING-002, PING, PENDING with blank output; confirm a scheduled execution changes it to DONE / PONG without manually running it.
5. To stop, run `uninstall`. The owner may also remove the trigger in the Apps Script Triggers panel.

## Queue protocol
Commands columns A:E: ID, Command, Status, Result, Processed UTC. Append new rows with a unique literal ID, exact allowlisted command, PENDING, and blank D:E. Never edit/reorder queue rows during execution; read back the submitted ID and later its actual result. Never fabricate DONE. Terminal statuses DONE and ERROR are not reprocessed. A retry requires a new ID. No credentials, student records, personal data, code execution, network access, or public sharing. Keep the spreadsheet owner-only. Script lock serializes worker executions but not manual edits; do not sort or edit active rows.

Commands: PING returns PONG; TIME_UTC returns UTC time. Other commands fail closed. Only these two harmless operations are enabled. Max 20 pending rows per invocation. The GitHub file is source of truth; the Sheets Registry is informational, not executable configuration. Changes to source do not deploy automatically.

Acceptance: connector write/readback, manual runtime PING, scheduled PING, unknown command rejection, duplicate ID rejection, uninstall. Only mark the runtime operational after actual readback. See Google documentation: https://developers.google.com/apps-script/guides/triggers/installable
