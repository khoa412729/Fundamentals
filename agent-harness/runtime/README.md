# Personal AI OS v3.1 — Runtime Integration

Baseline d6df5a72e18e0ea9f28df0a8d2f57c956424880a. Preserves v3.0 release, operational registry and ACC 0.6.0 deployment. `createRuntimeOS` composes the v3.0 read-only facade with a narrow ACC execution adapter. The new routes are `chạy kiểm tra ACC` and `chạy rà soát dữ liệu mẫu ACC`. Both submit existing fixed synchronous workflows, not arbitrary code. Data route is specifically the accepted synthetic fixture (4×4, missing note, column 3 mean 25). No personal or student data.

Host responsibilities: obtain fresh scoped user grant; verify main, accepted release source pin, workbook metadata; persist exact immutable intent in Git before submission; read Commands A1:G1000 as FORMULA and Ops A1:B7; inspect blank target cells A:G with userEnteredValue/dataValidation/chipRuns; invoke preflight. Apply only the returned bounded Sheets request. Read back exact IDs and use observe. Never repeat uncertain writes; reconcile absence/partial results, no CAS across Sheets and Git. Exclusive submitter assumption; worker only writes C:G after observing PENDING. Terminal history is preserved. No auto-resubmission. WAITING_EXTERNAL is not completion and cannot wake Chat. New runtime receipts live in a separate append-only Git evidence directory; v3.0 registry is unchanged, not a unified transactional ledger. Rollback by stopping new submissions and using v3.0 entrypoint; retain queue history and evidence.

GitHub CI is read-only and does not deploy Apps Script or use new secrets; standard runner minutes may consume existing plan quota. Accepted within bounded scope: two actual ACC workflows, six worker steps and 119 executed CI checks; see [acceptance](acceptance-v3.1.0.json). No paid AI API or background inference.

## Resume
Use the existing `Personal AI OS resume` convention. Read current main README, this guide, acceptance and checkpoint, then v3.0 guide and protocol; verify source pins, registry lineage, and fresh current user scope. Runtime routes use the dedicated `runtime.preflight` / `runtime.observe` path, not the inherited read-only register API. POC IDs are terminal; do not resubmit them. The host must reconcile saved submissions by exact IDs before any further write.


## Current ACC compatibility

ACC v0.7 monitoring is accepted. Use `createCompatibleRuntimeOS(release)` from `compat.mjs` for current release pair and `reconcileCompatibleReceipt` for captured receipts. Existing v0.6 adapter remains immutable for historical replay. Read [monitoring acceptance](../../automation/github-bridge/monitoring-acceptance.json). Dispatch remains outside granted scope.


## Current autonomous runtime

ACC v0.8.1 revision 11 uses compatible facade with exact release pair; dispatch denied by runtime and facade. Monitor runs independently from Commands, with first real slot accepted. [Acceptance](../../automation/autonomous/acceptance.json). Read Monitor and Ops for status rather than submitting redundant reads; no automatic Chat activation.


## v0.9.0 — registered orchestration accepted

Revision 12; first daily review COMPLETED 3/3, bootstrap 3/3, 9/9 offline evidence checks. [Acceptance](../../automation/orchestration/acceptance.json). Existing monitor and trigger retained; no dispatch. Pending admission not directly captured; circuit and recovery fault cases fixture-tested.

## ACC v2.0 bounded Unified Runtime lifecycle

Existing operational registry advanced from revision 30 to 34 via actual persisted register/start/finish/complete transitions; historical 30 and all predecessor links preserved. One completed immutable evidence audit using six pinned Git source reads, independently checked through the connector. No claim of fresh telemetry, new domain execution, automatic activation, new worker trigger or expanded permissions. ACC v1.1.1 remains production. The added job kind requires the compatible lifecycle-aware operational engine; do not downgrade. See [checkpoint](../../automation/unified-runtime/checkpoint.json). Personal AI OS regression is required before final scoped acceptance.

2026-12-10: **Unified Runtime host lifecycle PASS_LIMITED_SCOPE.** Existing Operational Registry revision 34, job `acc-v2-unified-operations-review` COMPLETED, four real persisted transitions, six pinned evidence reads and six independent connector readbacks. All 34 registry links verified. Apps Script CI 48555470460 and Personal AI OS Runtime CI 48555470355 SUCCESS. v1.1.1 revision 15 remains deployed. Rift domain execution and production v2 promotion remain blocked; no new scheduler, registry, permissions or dispatch. Immutable evidence review is not fresh telemetry.
