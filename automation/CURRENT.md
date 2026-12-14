# ACC — one system, one entry point

ACC is a single operational system in Fundamentals. Main contains the six historical ACC branches; they have no unique commits relative to the reviewed main baseline 5d470fc2529363da98b77f9631d247c154087af0. Retain historical branches, source files, receipts and acceptance records. Do not remerge or delete them.

## Current production identity (2026-12-13)

The canonical source identity is [`release.json`](release.json), currently **v1.1.8 / revision 22**. Live workbook Health observed v1.1.8 and Ops RUN/OK at 20:13 ICT on 2026-12-13. This observation is historical, not a substitute for live telemetry. The inventory and candidate descriptions below are retained as a dated migration record; they are not current deployment claims. Use `node automation/status.mjs` for the current source report and Health/Ops for deployment state.

## Historical component inventory (2026-12-12)

| Component | State | Authoritative source |
| --- | --- | --- |
| Production worker | v1.1.3 / rev17, last recorded RUN/OK 13:08 ICT; not live telemetry | [release.json](release.json), live Health/Ops |
| Host integration | v2.0 accepted technical scope on historical rev15 | [acceptance](unified-runtime/acceptance.json) |
| Governed development pilot | v2.1 source merged; finite pilot closed | [pilot](development/pilot/README.md), [PR #1](https://github.com/khoa412729/Fundamentals/pull/1) |
| Android integration | v1.1.4 / proposed rev18 candidate, not deployed | [integration](android-node/v02/integration/README.md) |
| Forward recovery | v1.1.5 / proposed rev19 candidate, only if needed after rev18 | [recovery](android-node/v02/recovery/README.md) |

Run `node automation/status.mjs` for one read-only repository report, and `node --test automation/status.test.mjs` for its checks. The report verifies the current manifest against the actual worker source Git blob and version marker, and reuses the existing historical host acceptance verifier. It does not contact a provider, execute jobs, assert live state or grant authorization. The rev15→rev16 pilot report remains an immutable narrow historical verifier, not the current status entry.

## Operating contract

One existing worker, queue, registry, scheduling system and release pointer. Use current release.json for source identity; verify live Ops and provider readback separately. Reuse the accepted host, Zenny, Zalo and Android adapters only within their separately verified scopes. No duplicate scheduler, no arbitrary background model and no blanket grant. Do not collapse historical component versions into an invented product release. Never replace pinned historical evidence with newer source.

Rev18/19 are not merged into the deployed worker by this organizational/source consolidation. Before any production promotion, verify all consumer compatibility, current deployment/queue, exclusive Android routing, forward recovery and explicit scoped approval. Keep OAuth, triggers, existing schedules, runtime receipts and release manifest unchanged. No new CI dispatch or rearm. See [portfolio](../agent-harness/operational/PORTFOLIO.md) for current authorized work, [roadmap](ROADMAP.md) for history, and [deployment procedure](CI-CD.md) for release gates.

## Unified release and routing candidate

Use `node automation/release-bundle.mjs` to verify the single candidate release 18 and its existing worker, host, Zalo and Android pins. `release.json` remains the sole active deployment pointer; release 19 is forward recovery only. `routing-policy.mjs` is a pure selector shared by the existing Zenny/Cloud CI routing entry; it does not dispatch or grant permission. Android and Zalo routes remain explicitly held pending their existing scoped admission. Run `node --test automation/routing-policy.test.mjs` for candidate-level checks. No new worker, registry, scheduler, or production authority. A verified bundle is not live integration.

## Release 18 readiness review — 2026-12-12

Direct read-only Health/Ops observation at 15:33 ICT: worker 1.1.3 RUN/OK, 127 queue rows (114 DONE, 13 ERROR, zero pending/other), Monitor/Task/Reliability ON. This is not a fresh PAUSE attestation or remote source readback. The exception inbox recorded fund:IN_PROGRESS, not a worker failure. Existing bridge task paused; no task schedule changed. On Zenny, all 13 exact staged consumer files matched the local SHA-256 manifest; native compatibility fixtures 28/28, observer 30/30, sealed recovery fixtures 13/13 and three worker selfTests 77/77 each passed. A limited search of Runtime, Workflows and Governance did not locate v113 caller references; this does not prove all live consumers were inventoried. No phone v0.2, actual release promotion, new credential, registry mutation or live recovery. The bundle verifies the exact three reviewed profiles without authorizing their transition; unreviewed release identities fail closed. Add the existing candidate regression suites to Apps Script CI; no new workflow, schedule, or deployment trigger. Production remains rev17 until all remaining live admission and release gates are satisfied.

## CI execution consolidation — 2026-12-13
The canonical ACC inventory now includes [CI host execution](zenny-ci/host-runtime/README.md). The checked-in exact source mirror is verified by the existing status report and regression checks. The CI host manifest records its finite grant against v1.1.6 revision 20. This is a historical host release identity, not the active v1.1.8 revision 22 worker. The status report exposes the mismatch; no claim of compatibility or new authority follows from a production worker upgrade. The existing finite scheduler and private host state remain unchanged. No new execution authority, dispatch, deployment, or independent CI product roadmap. The legacy Node route remains compatibility/diagnostic only; no second scheduler.

## rev26 remediation candidate
The active release remains determined by `release.json`. The tested rev26 source removes fixed routine data/workflow/storage ceilings, retains optional owner caps and historical receipts, and distinguishes a verified read-only daily recovery from a historical blocked run. It does not automatically rearm rev25 Android grants; the new source-bound profile uses separately enrolled rev26 properties. No new OAuth scopes, trigger, or external dispatch authority. Host source compatibility is not live host readback.
