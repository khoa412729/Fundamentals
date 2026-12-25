# ACC — one system, one entry point

**Owner-directed research reopened 2026-12-17:** [ACC Fundamental Research & Exploration](RESEARCH.md) — ongoing evidence-led exploration, separate from production maintenance and deployment. Resume research from its dated findings and open questions; no architecture or version target selected.

ACC is a single operational system in Fundamentals. Main contains the six historical ACC branches; they have no unique commits relative to the reviewed main baseline 5d470fc2529363da98b77f9631d247c154087af0. Retain historical branches, source files, receipts and acceptance records. Do not remerge or delete them.

## Current operational disposition — 2026-12-15

**ACC v1.1.12 / revision 26 — OPERATIONAL_ACCEPTANCE_LIMITED_SCOPE; MAINTENANCE.** The current ACC development/remediation effort is provisionally concluded at the owner's direction. Continue ordinary use, existing worker/scheduler/monitoring and demand-driven maintenance. No speculative upgrade, reimplementation, repeat acceptance or independent ACC project solely because an older chat or historical roadmap says work is pending. Reopen for a demonstrated incident, new functional requirement, or owner request. This disposition is not an execution denial, freeze, extra runtime gate, or grant extension.

- Canonical [release](release.json): v1.1.12 rev26, exact source blob `c4a1046d5f0401f5b8336833922142e939973467`, [PR #14](https://github.com/khoa412729/Fundamentals/pull/14) merged, [CD run 49348172319](https://github.com/khoa412729/Fundamentals/actions/runs/49348172319) source readback PASS, manifest/scopes unchanged.
- Production smoke tests PING, SYSTEM_HEALTH, OPS_STATUS and WORKFLOW_LIST: 4/4 DONE on 2026-12-14 17:33 UTC (00:33 ICT on 15 Dec). One worker trigger, RUN/OK, zero deferred errors. Latest follow-up 18:13 UTC (01:13 ICT): 164 queue rows, 150 DONE, 14 historical ERROR, zero pending/other; both monitors SUCCESS; archive READY, exception inbox NONE. The earlier BLOCKED daily review is preserved; the later exact completed receipt is recognized as RECOVERED. These are timestamped observations, not perpetual live status.
- Fixed discretionary data/workflow/storage ceilings addressed in rev26; owner-selected optional append/data caps retained. Platform cell, execution and result limits and existing scoped admissions remain. Source-level regression suite and production smoke acceptance do not establish unlimited workload capacity. Historical numeric fields may remain advisory or compatibility metadata.
- Three current CI host consumers synchronized on Zenny; exact source hashes read back again in this handover; controller fixtures 27/27 PASS. No new dispatch or cloud fallback exercised. The rev26 profile and [Personal OS compatibility adapter](../agent-harness/runtime/compat.mjs) recognize the exact source. Existing finite grants and explicit freezes unchanged; rev25 Android grant not automatically rearmed.
- Residual evidence limits: long-term uptime/soak not certified, very large real workloads not stress-tested, signed live cross-device relay and new dispatch/fallback not re-accepted on rev26. These remain scope boundaries, not blockers to ordinary accepted ACC use. Zenny and POCO are provisionally accepted for practical use within their verified scope; see the [device operational checkpoint](../ai-skills/local/universal-hci/OPERATIONAL-STATUS.md). Cross-device cooperation remains a scope-specific capability to use and assess on demand, not an active development mandate. Preserve each component's current disposition and permissions.

**Latest readback, 25 December 2026, 12:25 ICT** (Health and Ops, read only): v1.1.12, worker RUN/OK, both repository monitors SUCCESS, the 25 December daily task completed, archive READY, exception inbox NONE. Nothing was changed.

**Not in use (25 December 2026).** The owner said so, and the queue agrees: the last command from anyone but ACC itself is of 15 December 2026, 00:33 ICT, a release check. Since then it holds only the daily `AUTO-V09` self-check, one a day. The Rift monitor still reports a run of 8 December. This replaces "continue ordinary use" above; whether ACC keeps running is the owner's decision. `Ops!B2` = `PAUSE` stops the worker's work and keeps all records; the five-minute trigger itself can only be removed in Apps Script.

The dated inventory, older promotion prerequisites and candidate sections below are historical, not active work orders. Use `node automation/status.mjs` for current source identity and Health/Ops for fresh telemetry.

## Historical component inventory (2026-12-12)

| Component | State | Authoritative source |
| --- | --- | --- |
| Production worker | v1.1.3 / rev17, last recorded RUN/OK 13:08 ICT; not live telemetry | [release.json](release.json), live Health/Ops |
| Host integration | v2.0 accepted technical scope on historical rev15 | [acceptance](unified-runtime/acceptance.json) |
| Governed development pilot | v2.1 source merged; finite pilot closed | [pilot](development/pilot/README.md), [PR #1](https://github.com/khoa412729/Fundamentals/pull/1) |
| Android integration | v1.1.4 / proposed rev18 candidate, not deployed | [integration](android-node/v02/integration/README.md) |
| Forward recovery | v1.1.5 / proposed rev19 candidate, only if needed after rev18 | [recovery](android-node/v02/recovery/README.md) |

Run `node automation/status.mjs` for one read-only repository report, and `node --test automation/status.test.mjs` for its checks. The report verifies the current manifest against the actual worker source Git blob and version marker, and reuses the existing historical host acceptance verifier. It does not contact a provider, execute jobs, assert live state or grant authorization. The rev15→rev16 pilot report remains an immutable narrow historical verifier, not the current status entry.

## Operating contract and historical migration notes

One existing worker, queue, registry, scheduling system and release pointer. Use current release.json for source identity; verify live Ops and provider readback separately. Reuse the accepted host, Zenny, Zalo and Android adapters only within their separately verified scopes. No duplicate scheduler, no arbitrary background model and no blanket grant. Do not collapse historical component versions into an invented product release. Never replace pinned historical evidence with newer source.

At the dated rev17 consolidation checkpoint, rev18/19 were not merged into the deployed worker. This historical statement does not describe rev26. Before any production promotion, verify all consumer compatibility, current deployment/queue, exclusive Android routing, forward recovery and explicit scoped approval. Keep OAuth, triggers, existing schedules, runtime receipts and release manifest unchanged. No new CI dispatch or rearm. See [portfolio](../agent-harness/operational/PORTFOLIO.md) for current authorized work, [roadmap](ROADMAP.md) for history, and [deployment procedure](CI-CD.md) for release gates.

## Unified release and routing candidate

Use `node automation/release-bundle.mjs` to verify the single candidate release 18 and its existing worker, host, Zalo and Android pins. `release.json` remains the sole active deployment pointer; release 19 is forward recovery only. `routing-policy.mjs` is a pure selector shared by the existing Zenny/Cloud CI routing entry; it does not dispatch or grant permission. Android and Zalo routes remain explicitly held pending their existing scoped admission. Run `node --test automation/routing-policy.test.mjs` for candidate-level checks. No new worker, registry, scheduler, or production authority. A verified bundle is not live integration.

## Release 18 readiness review — 2026-12-12

Direct read-only Health/Ops observation at 15:33 ICT: worker 1.1.3 RUN/OK, 127 queue rows (114 DONE, 13 ERROR, zero pending/other), Monitor/Task/Reliability ON. This is not a fresh PAUSE attestation or remote source readback. The exception inbox recorded fund:IN_PROGRESS, not a worker failure. Existing bridge task paused; no task schedule changed. On Zenny, all 13 exact staged consumer files matched the local SHA-256 manifest; native compatibility fixtures 28/28, observer 30/30, sealed recovery fixtures 13/13 and three worker selfTests 77/77 each passed. A limited search of Runtime, Workflows and Governance did not locate v113 caller references; this does not prove all live consumers were inventoried. No phone v0.2, actual release promotion, new credential, registry mutation or live recovery. The bundle verifies the exact three reviewed profiles without authorizing their transition; unreviewed release identities fail closed. Add the existing candidate regression suites to Apps Script CI; no new workflow, schedule, or deployment trigger. Production remains rev17 until all remaining live admission and release gates are satisfied.

## CI execution consolidation — 2026-12-13
The canonical ACC inventory now includes [CI host execution](zenny-ci/host-runtime/README.md). The checked-in exact source mirror is verified by the existing status report and regression checks. The CI host manifest records its finite grant against v1.1.6 revision 20. This is a historical host release identity, not the active v1.1.8 revision 22 worker. The status report exposes the mismatch; no claim of compatibility or new authority follows from a production worker upgrade. The existing finite scheduler and private host state remain unchanged. No new execution authority, dispatch, deployment, or independent CI product roadmap. The legacy Node route remains compatibility/diagnostic only; no second scheduler.

## rev26 remediation — historical candidate record (now deployed)
The active release remains determined by `release.json`. The tested rev26 source removes fixed routine data/workflow/storage ceilings, retains optional owner caps and historical receipts, and distinguishes a verified read-only daily recovery from a historical blocked run. It does not automatically rearm rev25 Android grants; the new source-bound profile uses separately enrolled rev26 properties. No new OAuth scopes, trigger, or external dispatch authority. Host source compatibility alone is not live host readback. The later rev26 readback and acceptance are recorded in the current operational disposition above.
