# ACC v1.1 — Autonomous Execution: discovery and staging

Status: DISCOVERY_COMPLETE / implementation not started / production promotion blocked by v1.0 soak review.
Baseline: 4b9f1cd75fa3c5c2c9715024c1c3311188ad77c7. Owner roadmap: [ACC milestones](../ROADMAP.md). No runtime mutation in discovery.

## Verified inventory

- Existing [v1.0 Apps Script source](../apps-script/Code-v1.0.gs) and live Registry list 27 commands (including disabled JOB_GH_CROSS_CI). Existing queue limit 1000, soft threshold 900. Monitor GET reservation cap 240 per UTC day. Daily JOB_OPS_REVIEW already runs, with health, monitor freshness and capacity checks. Do not create a parallel scheduler or duplicate this job.
- [v0.9 registry](../orchestration/registry.json) has one daily UTC task, stable ID, no backfill. [v3.1 compatible adapter](../../agent-harness/runtime/compat.mjs) explicitly pins the v1.0 release; existing host routes require scoped grants. It does not automatically wake Chat.
- [v3.2 catalog](../../agent-harness/production/catalog.json) contains education, administration, knowledge and operations routes. The first three require host reasoning or external connectors; ACC does not inherit those connector permissions.
- Live snapshot: 98 queue rows, 32 reserved GETs, both monitor targets SUCCESS, daily job COMPLETED. See [soak baseline](../reliability/soak-baseline.json). No student data inspected.

## Candidate tasks, prioritized for review

| ID | Task | Existing reuse | Decision |
|---|---|---|---|
| A11-01 | Daily operations review | JOB_OPS_REVIEW, Ops, Health | Already automated; retain, do not duplicate |
| A11-02 | Capacity and lifecycle review | OPS_CAPACITY, archive integrity, queue counters | First candidate: add actionable capacity trend/maintenance finding to existing review if evidence shows a gap; no automatic deletion |
| A11-03 | Exception triage and recovery review | Health exception inbox, monitor diagnostics, retry and checkpoint policy | First candidate: classify existing receipts and produce owner-action findings; no additional GET, no credential changes |
| A11-04 | Authorized data quality review | JOB_DATA_AUDIT / JOB_DATA_REVIEW, bound Data tab | Opt-in only with real approved non-sensitive dataset; currently historical synthetic fixture, no recurring job until use case verified |
| A11-05 | Cross-repository status review | Existing monitor and JOB_GH_CI_REVIEW | Reuse current monitor receipts; avoid redundant GETs |
| A11-06 | Education, administration, knowledge | v3.2 catalog and host connectors | Host-activated; not autonomous ACC jobs; no Drive/Gmail permissions inherited |
| A11-07 | GitHub dispatch, arbitrary code, messaging, external resource creation | None authorized | Excluded |

## Proposed implementation boundary

Reuse autoTick_, jobPlan_, durable queue and receipt schema, monitor snapshot, reliability dashboard, compatibility facade. First inspect whether A11-02/03 need any additional code at all. Prefer one enhanced registered review over additional periodic jobs. Retain historical IDs and receipts; any versioned plan must preserve v0.9 terminal validation. No new triggers, runtime GitHub writes, OAuth scopes, paid AI API, or arbitrary execution. Do not delete evidence. No release pointer changes before guarded promotion.

## Proposed acceptance

1. Close or explicitly review v1.0 observed counter window. No claim of full production reliability solely from 24h.
2. Prove task gap with real receipts and specify fixed schemas, budgets, stable identities, gate and ownership.
3. Run existing regression CI and new negative/compatibility fixtures, including old checkpoint replay, duplicate admission, interrupted attempts, capacity and authorization.
4. Before promotion: fresh queue drain, PAUSE, guarded release, exact source readback; then actual task receipts, outcome and no new scope. Measure queue growth, GET delta and manual interventions. Never equate simulated faults with real production outcomes.
5. Persist actual acceptance and checkpoint; v2.0 convergence design follows measured results.

No new task registered or authorized by this discovery document.

## Candidate v1.1.0 (not deployed)

The candidate is derived from v1.0.0, extends the registered daily job with one independent read-only step `OPS_EXECUTION_REVIEW`, and preserves legacy three-step receipt validation by checkpoint version. It adds capacity headroom and actionable sanitized exception categories without changing admission, schedule, token, archive or monitor network policy. Findings are review advice, not automatic repair. Existing daily quality gates still determine COMPLETED/BLOCKED/FAILED; the independent review runs even after a blocked monitor gate. Existing task ID prefix is intentionally retained for UTC-day deduplication. New candidate does not add a public queue command. Historical v0.9 and v1.0 terminal receipts are replayed with their original plan. No active checkpoint migration; drain required before any release. CI test includes actual historical monitor snapshot replay and synthetic faults. Production release remains 1.0.0 revision 13; candidate must not be promoted during soak. Host adapter compatibility with 1.1.0 and full candidate worker regression must be separately verified before promotion.

## Candidate regression and adapter boundary

The same reliability fixtures now run against both deployed-source v1.0 and candidate v1.1. The candidate adapter pins its exact source blob and preserves the existing scoped preflight; v1.0 live evidence cannot authorize v1.1 submission. The new step stays worker-owned, not a host command. No permission is added. Existing admission soft caps still block a new daily task before the review step if exceeded; in that case Ops/Health remain the owner-facing capacity signal. The review is a bounded snapshot, not trend prediction; archive history may contain older faults not in its last-five active fault list. No production promotion.

## Candidate CI acceptance

CANDIDATE_CI_PASS_PRODUCTION_BLOCKED. [Checkpoint](checkpoint.json). Verified source 4a063e2e8eec3bd9c35c21c698ef54aff5aa4a00; [Apps Script CI](https://github.com/khoa412729/Fundamentals/actions/runs/48235852707) 14 candidate checks, 37 candidate reliability fixtures, 35 deployed-version fixtures; [Personal AI OS Runtime CI](https://github.com/khoa412729/Fundamentals/actions/runs/48235852763) 45 compatibility fixtures. Production remains v1.0.0 revision 13. Await real soak endpoint and guarded readiness review; no candidate production acceptance.

Owner-approved 2h short-soak promotion gate supersedes the prior 24h prerequisite for guarded v1.1 promotion only; see [reliability runbook](../reliability/README.md). Long-term reliability remains separately open.

## Guarded v1.1 cutover

Validate the actual short-soak endpoint via existing CI, preserve v1.0 release revision 13 and historical receipts, verify current queue and exact legacy daily row, drain and confirm PAUSE at a subsequent worker observation, then promote revision 14 using existing CD only. Preserve the manifest, source readback and zero new permissions. Resume with three bootstrap receipts; the existing daily task already completed on 2026-12-09 UTC, so do not duplicate or backdate its identity. The first genuine v1.1 daily review is due in the next UTC-day slot (2026-12-10 07:00 ICT). Full feature acceptance requires that actual four-step receipt. Do not downgrade after any v1.1 daily receipt/checkpoint; v1.0 cannot validate those. Fail closed with PAUSE and forward repair in that case; before any such receipt, rollback requires verified source match, drained queue and preserved ledger. Do not reset cumulative soak counters; use a separate post-cutover anchor for version-specific long observation. A short-soak pass is not a native 24h pass.

## Actual activation

Release revision 14 source synchronized and read back at 2026-12-09T07:36:22.558976Z ([CD](https://github.com/khoa412729/Fundamentals/actions/runs/48253297315)); regression CI success. RUN restored with three bootstrap commands. Live smoke receipts pending. First genuine four-step registered daily receipt remains open. No new triggers, credentials or runtime write scope. [Checkpoint](checkpoint.json) and [activation readback](activation-readback.json).

Live bootstrap: 3/3 PASS at 07:43:06 UTC; Health and Ops readback confirms v1.1.0, RUN, worker OK. Monitor recorded transient HTTP retry on both targets; recovery not yet verified. Preserve planned maintenance gaps and historical exceptions. [Live evidence](bootstrap-live.json).

## Limited acceptance

[Acceptance](acceptance.json): PASS_LIMITED_SCOPE for deployed source and live bootstrap. Actual v1.1 daily execution and monitor recovery remain OPEN. Long-term observation is separate. No duplicate daily admission or artificial historical evidence.
