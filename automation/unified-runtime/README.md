# ACC v2.0 — Unified Runtime integration rehearsal

Historical rehearsal status: READ_ONLY_CANDIDATE / NOT_DEPLOYED. Current technical acceptance and worker source identity: [ACC current state](../CURRENT.md). Baseline 110cca1d32e833f05e0ecd0ce149f71b8611641b; Rift Suite main observed at 61f4dca16caa202c73925f9608a6fe8a0a3ca0e1.

The existing Personal AI OS compatible facade remains the host coordinator; the bound ACC v1.0 worker remains the durable executor; Rift Suite retains independent domain logic and release gates. No second scheduler, new registry or model runtime. The current monitored Rift target is Suite Yi Lab QA (workflow 444998482), not the entire suite. Workflow allows blocked game-evidence gate; CI success is not release approval. Rift active plan remains prematch-first Strategist; no change to its priorities.

## Inventory and integration boundary

- OS: agent-harness/runtime/compat.mjs, operational registry, existing intent/preflight/reconciliation and permissions. Current source pair and explicit fresh grant required; do not reopen historical goals.
- ACC: v1.0 exact source; v1.1 CI candidate not promoted. Reuse monValidate_, relDecode_ and existing soak evaluator. No new queue or external effects.
- Rift: Core knowledge/provenance; Strategy standalone prematch product; Laboratory simulation/QA; Yi Lab specialized research. Read selected CI metadata and source pins; no execution or change to module gates. No direct domain integration beyond observation yet.
- Future v2.0 requires actual v1.1 runtime receipts and separately authorized cross-system tasks; keep existing registries and reconcile uncertain effects via existing interfaces. This candidate is not a release or complete Unified Runtime.

## Evidence and replay

[ACC readback](acc-snapshot.json) records Health/Ops, Monitor and archive reads at 2026-12-09T05:43:10.543Z, with repeated identical Health and matching ledger lengths. [GitHub readback](github-snapshot.json) contains exact independent run metadata, workflow scopes, matching scoped tree pins at observed run and previously observed Rift head, and the pinned debt source. Capture is point-in-time, not a cross-system transaction. observe.mjs uses the existing compatible facade and exact deployed validation code in Node VM; it is a host-side offline verifier, not a new engine. The grant argument is a trusted-host assertion, not authentication. It checks ledger integrity, exact selected run, scope pins and separately blocked domain gate, evaluates existing soak counters. It never produces write requests or invokes any network API. Tree projections rely on trusted connector capture, not cryptographic proof of GitHub identity.

Run node automation/unified-runtime/self-test.mjs in the existing Apps Script CI. Actual readback replay and synthetic negative cases; not production execution. No new trigger, GitHub dispatch, runtime permission or AI API. Do not promote v2.0.

Next: v1.0 soak endpoint review, guarded v1.1 production acceptance, then choose a real authorized integration use case under measured scope.

## CI verification

READ_ONLY_REHEARSAL_CI_PASS_PRODUCTION_BLOCKED. [CI](https://github.com/khoa412729/Fundamentals/actions/runs/48238386710) completed successfully; 11/11 checks. [Checkpoint](checkpoint.json). No operational registry transition or domain execution was tested. No production change.

## v2.0 accepted-baseline read-only integration

ACC v1.1.1 revision 15 remains production. Host adapter `createUnifiedRuntime` reuses the existing Personal AI OS facade and exact deployed validators. `rà soát vận hành hợp nhất` selects the bounded read-only workflow. Actual ACC and GitHub captures verified by CI: 19/19 new checks and historical 11/11. 144 ledger rows verified; exact current selected CI runs matched; no additional worker GET, new trigger or expanded scope. Native audit was in progress (8/9); offline full-chain validation succeeded. Rift Yi Lab QA CI success is not domain acceptance; B01–B04 remain blocked. No OS registry transition, domain execution or v2 production promotion claimed. [Checkpoint](checkpoint.json).

## Actual operational lifecycle

Job `acc-v2-unified-operations-review` completed in existing Operational Registry revision 34. CI verified all 34 links and exact six-source receipt; no duplicate registry. Review uses immutable captured evidence, not current provider telemetry. Final Personal AI OS regression pending; Rift domain gate remains BLOCKED.

2026-12-10: **Unified Runtime host lifecycle PASS_LIMITED_SCOPE.** Existing Operational Registry revision 34, job `acc-v2-unified-operations-review` COMPLETED, four real persisted transitions, six pinned evidence reads and six independent connector readbacks. All 34 registry links verified. Apps Script CI 48555470460 and Personal AI OS Runtime CI 48555470355 SUCCESS. v1.1.1 revision 15 remains deployed. Rift domain execution and production v2 promotion remain blocked; no new scheduler, registry, permissions or dispatch. Immutable evidence review is not fresh telemetry.

## Native Rift gate integration

Use `kiểm tra cổng nghiệp vụ Rift` for the host-only native gate descriptor. With fresh read-only authorization, provide an exact local snapshot of the three pinned Yi Lab files and run `python -I -B automation/unified-runtime/native_rift_gate.py <snapshot-root>`. Adapter verifies all blobs, executes original gate in an isolated temporary directory, and preserves strict exit 2/BLOCKED. Do not treat diagnostic `--allow-blocked` success as release acceptance. No new worker or runtime permission. Actual Python 3.13.5 execution and five negative controls passed locally. Native input files are not stored in Fundamentals. CI only replays receipt and guards, not private native inputs. Strategist execution, simulation and client validation remain separate. Zenny was offline, so the native gate was run in the current isolated execution environment.

## Owner scope correction — 2026-12-10 (supersedes earlier gating language)

ACC v2.0 acceptance concerns technical integration and orchestration, not in-game experiments, empirical calibration, or Rift product release. B01–B04 are retained as Rift's internal evidence limitations and do not block ACC. Existing accepted ACC worker v1.1.1 revision 15 and operational registry revision 34 remain unchanged. No extra trigger, new engine, permissions, or Rift write. The earlier native-gate local execution claim is not supported by independently recorded execution output; the retained expected-result artifact is a fixture, and CI 48566390844 verified fixture and route guards only. Native execution is optional and not an ACC gate. Historical commits remain intact. Host integration version and Apps Script source version are independent; no redundant worker promotion implied.

2026-12-10: **ACC v2.0 Unified Runtime — PASS_ACCEPTED_TECHNICAL_SCOPE.** Corrected owner scope verified by CI 48587442471 SUCCESS, exact persisted lifecycle revision 34 and existing source pins retained. Rift empirical validation is out of scope. Native gate fixture is not an executed native receipt. Host integration accepted; existing Apps Script worker remains v1.1.1 revision 15, no worker v2 deployment claimed. No new permissions, trigger or production cutover required to accept this host integration. Next: actual routine use and demand-driven maintenance, not additional speculative infrastructure.

## CI execution capability — 2026-12-13
[ACC host CI execution](../zenny-ci/host-runtime/README.md) is an inventoried capability in the existing unified runtime. Source verification is part of automation/status.mjs. Retain the currently admitted Windows host controller and finite schedule; no second runtime, new deployment, or standing permission. Live new dispatch and fallback are not claimed.
