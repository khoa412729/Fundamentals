# ACC v2.1 governed development — single pilot

Historical, merged bounded pilot only. For the current source inventory use [ACC current state](../../CURRENT.md) and its status CLI, not the rev16-pinned pilot report. Read scope.json. This branch is not a production release, and the policy is a host instruction, not a technical ACL. Automation must enforce it and stop on any scope mismatch. No scheduled run or code implementation is claimed by this bootstrap. Existing v2.0 host integration and v1.1.1 production worker remain unchanged. The first task is a read-only offline status report over accepted artifacts, not a new runtime or registry.

## Owner-requested source unification review — 2026-12-11

Keep the original pilot scope and checkpoint as historical evidence. The compatibility update synchronizes this draft with current main 5837d9061fb44a75f2c75bad92305408b97f5442. Reuse the same host, worker, registry, schedules and bridges. The archived v2 accepted release (rev15) is checked separately from the repository release manifest and actual source bytes (rev16). CLI now reports both; current production telemetry and end-to-end integration remain unverified by this report. The revision transition is intentionally pinned; unexpected future releases fail closed. No new runtime, no scheduler, no release promotion, no deployment, no registry mutation, no Rift experiments. This update does not grant recurring automation or merge authority.

Run `node --test automation/development/pilot/report.test.mjs` and `node automation/development/pilot/report.mjs` from the repository. Existing Apps Script CI is separate and does not run the pilot test file. Native test evidence and exact candidate CI must be reviewed before merge; no release pointer change is proposed.
