# AI Command Center (ACC) — Roadmap

Historical milestones (2026-12-09 onward). For current component identity, see [ACC current state](CURRENT.md) and [release manifest](release.json). Milestone direction supplied by the owner. Proposed gates below refine that direction for review; they do not authorize implementation, permission expansion or deployment.

| Version | Focus | Intended outcome | Status |
|---|---|---|---|
| v1.0 | Production Reliability | Sufficient stability for sustained operation | Accepted for function and the short soak; the formal long soak test was retired by the owner, not passed |
| v1.1 | Autonomous Execution | Expand real operational tasks within granted permissions | v1.1.1 accepted in its defined scope on 10 December 2026; the installed worker is now v1.1.12 revision 26, in maintenance |
| v2.0 | Unified Runtime | Deep integration of ACC, Personal AI OS and specialized systems such as Rift Suite, without duplicate engines | Host integration accepted in its technical scope on 10 December 2026; no v2 worker was needed or deployed |

## v1.0 — Production Reliability

Historical deployed baseline: 1.0.0, revision 13. [Acceptance](reliability/acceptance.json), [checkpoint](reliability/checkpoint.json), [runbook](reliability/README.md). Live functional closure includes archive integrity and next-slot recovery. Original soak has one recorded exception; preserve it. Assess a separately baselined clean observation window under guarded controls, with at least 24 hours, at least 276 distinct five-minute cycles, at most 12 missed slots, zero exception cycles and no current issues. Do not equate a 24h pass with indefinite stability. Same-slot retry and forced live crash recovery remain unverified in production.

## v1.1 — Autonomous Execution

Proposed acceptance gates:
- Inventory useful recurring work; prioritize measurable operational needs, not engine growth.
- Register bounded task types using existing queue, scheduler, checkpoints, task registry, health and recovery. Validate inputs, permissions, idempotency, resource budgets and terminal outcomes.
- Execute representative real tasks with receipts, negative authorization tests, regression checks and measured manual interventions. Separate simulated faults from live observations.
- No arbitrary commands, unauthorized dispatch, runtime GitHub write access, OAuth expansion, additional triggers or paid AI API dependencies under current constraints. Block and record tasks outside authorized scope.

## v2.0 — Unified Runtime

Proposed acceptance gates:
- Preserve distinct responsibilities: Personal AI OS supplies host-activated intent, goal and governance coordination; ACC supplies bounded durable execution; Rift Suite retains its specialized domain logic.
- Inventory existing contracts and capabilities; reuse engines, registries and checkpoints through explicit adapters. Do not duplicate schedulers, workflow engines or domain logic.
- Demonstrate end-to-end authorized cross-system workflows with stable identities, evidence, conflict handling, recovery and regression tests; record capability and permission boundaries.
- No claim of automatic Chat activation, continuous model runtime, unrestricted cross-repository execution or expanded permissions. Infrastructure changes require independent validation and authorization.

## Sequencing

Close or explicitly review v1.0 reliability gates before production promotion of v1.1. Use real workflow evidence to scope v1.1 and use its results to refine v2.0. Planning and read-only inventory may proceed without changing the production runtime. No committed dates.

Related: [Personal AI OS roadmap](../agent-harness/ROADMAP.md) (independent version numbering), [repository roadmap](../ROADMAP.md).

[v2.0 read-only integration rehearsal](unified-runtime/README.md) — CI PASS (11/11); no production release.

## Owner decision — short soak promotion gate (2026-12-09)

Owner approved a separate two-hour short observation gate for guarded v1.1 promotion. Keep the original first exception and the immutable 05:18:09.270Z counter anchor. Earliest endpoint 2026-12-09T07:18:09.270Z (14:18:09 ICT). Require >=24 new worker slots, zero gaps/exceptions, >=4 complete successful paired 30-minute monitor slots, preserved original ledger prefix, valid full archive/checksums, budget <=240 reserved GETs, unchanged queue, healthy controls. Use `node automation/reliability/short-soak.mjs <endpoint.json>`. PASS_PENDING_HOST_REVIEW is not deployment approval or proof of continuous uptime. Verify fresh release/source, queue/checkpoint integrity, control continuity and absence of intervention via host evidence; then drain/PAUSE and guarded promotion. Counters cannot independently prove absence of all same-slot faults or manual edits. Preserve 24h criterion separately; if v1.1 is promoted, record v1.0 long window as incomplete and observe a new version-specific long window rather than combining versions. No new trigger, scope or auto promotion.

Run Now v1.1.1 revision 15 deployed; owner-requested review submitted. Same-slot v1.1 recovery verified. Live manual receipt and independent daily admission remain open.

2026-12-10: v1.1.1 independently scheduled review completed 4/4 at 00:23 UTC; replay pending. Long observation anchored to immutable 2026-12-09 08:28:14.814 UTC snapshot; 24h gate remains open.

2026-12-10: v1.1.1 scheduled execution CI passed. Post-24h observation 28h20m, 339 worker cycles, one gap, zero added exception cycles. Final replay pending; no production changes.

2026-12-10: **ACC v1.1.1 accepted (defined scope).** Scheduled review 4/4 verified; post-24h observed counter window 28h20m, 339 worker cycles, 1 missing slot, zero new exception cycles; 144 Monitor receipts (134 archived) replay verified. CI 48549987942 SUCCESS. Production remains RUN, revision 15. No continuous uptime claim; v2.0 release gates remain separate.

## v2.0 accepted-baseline read-only integration

ACC v1.1.1 revision 15 remains production. Host adapter `createUnifiedRuntime` reuses the existing Personal AI OS facade and exact deployed validators. `rà soát vận hành hợp nhất` selects the bounded read-only workflow. Actual ACC and GitHub captures verified by CI: 19/19 new checks and historical 11/11. 144 ledger rows verified; exact current selected CI runs matched; no additional worker GET, new trigger or expanded scope. Native audit was in progress (8/9); offline full-chain validation succeeded. Rift Yi Lab QA CI success is not domain acceptance; B01–B04 remain blocked. No OS registry transition, domain execution or v2 production promotion claimed. [Checkpoint](unified-runtime/checkpoint.json).

2026-12-10: **Unified Runtime host lifecycle PASS_LIMITED_SCOPE.** Existing Operational Registry revision 34, job `acc-v2-unified-operations-review` COMPLETED, four real persisted transitions, six pinned evidence reads and six independent connector readbacks. All 34 registry links verified. Apps Script CI 48555470460 and Personal AI OS Runtime CI 48555470355 SUCCESS. v1.1.1 revision 15 remains deployed. Rift domain execution and production v2 promotion remain blocked; no new scheduler, registry, permissions or dispatch. Immutable evidence review is not fresh telemetry.

## Owner scope correction — 2026-12-10 (supersedes earlier gating language)

ACC v2.0 acceptance concerns technical integration and orchestration, not in-game experiments, empirical calibration, or Rift product release. B01–B04 are retained as Rift's internal evidence limitations and do not block ACC. Existing accepted ACC worker v1.1.1 revision 15 and operational registry revision 34 remain unchanged. No extra trigger, new engine, permissions, or Rift write. The earlier native-gate local execution claim is not supported by independently recorded execution output; the retained expected-result artifact is a fixture, and CI 48566390844 verified fixture and route guards only. Native execution is optional and not an ACC gate. Historical commits remain intact. Host integration version and Apps Script source version are independent; no redundant worker promotion implied.

2026-12-10: **ACC v2.0 Unified Runtime — PASS_ACCEPTED_TECHNICAL_SCOPE.** Corrected owner scope verified by CI 48587442471 SUCCESS, exact persisted lifecycle revision 34 and existing source pins retained. Rift empirical validation is out of scope. Native gate fixture is not an executed native receipt. Host integration accepted; existing Apps Script worker remains v1.1.1 revision 15, no worker v2 deployment claimed. No new permissions, trigger or production cutover required to accept this host integration. Next: actual routine use and demand-driven maintenance, not additional speculative infrastructure.
