# Fundamentals — Integrated Roadmap

Updated: 30 December 2026 ICT (UTC+7), Usage Economy ranked tool audit, matched debugging and live web trials, Windows adoption. Other operational checkpoints retain their own dates. The [portfolio](agent-harness/operational/PORTFOLIO.md) is the canonical index across projects: its [current progress](agent-harness/operational/PORTFOLIO.md#current-progress--25-december-2026-1525-ict) is replaced at each checkpoint and wins over this page. This is a roadmap, not a release authorization.

| Track | Where it stands | Next |
|---|---|---|
| [POCO](agent-harness/operational/POCO-PRE-UXUI.md#current-state) | **OPERATIONAL / MAINTENANCE** — owner closed active development on 28 December; POCO Harness 6.0.0-poco/143 built, signed, merged and installed (28 December 16:09 ICT device-session report); subsequent live user-path verification recorded in the portfolio; phases 1–4 DONE, offline phase 5 CLOSED | Use for actual work; demand-driven fixes; evidence gaps in the linked record, no development phase queued |
| [Rift Suite](https://github.com/khoa412729/Rift-suite) | One offline champion-select app since 25 December 2026, with four pages; Core, Laboratory and Yi Lab are retired | The owner's use of the app and fixes to it ([decisions](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md)) |
| ACC | Retired on 25 December 2026: the owner did not use it, so it was paused and then deleted ([commit dcf4aa9](https://github.com/khoa412729/Fundamentals/tree/dcf4aa934b3737ad47db92dd113a492bac50a038/automation) is the last version) | None |
| [Personal AI OS](agent-harness/ROADMAP.md) | v3.2 Production Adoption, PASS_LIMITED_SCOPE | Practical use and active Usage Economy work |
| [Zenny](agent-harness/personal-os/devices/OPERATIONAL-STATUS.md) | Accepted for practical use on 15 December 2026 | Windows tasks on demand |
| [Sandbox](https://github.com/khoa412729/Sandbox) | Private; holds its own roadmaps | See that repository |
| OCI | Retired on 21 December 2026 | None |

## Cross-track direction — 28 December 2026

The owner approved recording these directions in the integrated roadmap. Usage Economy started with an audit. The other directions are for future investigation. See the [portfolio](agent-harness/operational/PORTFOLIO.md#cross-track-direction--28-december-2026) for the current disposition.

| Direction | State | Scope and next step |
|---|---|---|
| [Usage Economy](agent-harness/resource/USAGE-ECONOMY.md) | ACTIVE — [master roadmap UE-00–UE-05](agent-harness/resource/USAGE-ECONOMY.md#master-roadmap--ue-00-to-ue-05) | [Pro baseline status, recoverable handoff and Vietnamese trials](agent-harness/resource/USAGE-ECONOMY.md#pro-baseline-and-recoverable-handoff). Continue from the [current handoff](agent-harness/resource/USAGE-ECONOMY.md#handoff); use verified Local-first, focused/delta context receipts, POCO batched job status, pinned copy receipts, focused merged-PR reconciliation, lightweight status reads, pinned connector ranges and session/tool audit for actual workloads, broader model/effort and session/cache evidence. [Actual fresh CI-observation comparison](agent-harness/resource/USAGE-ECONOMY.md#ue-00--ue-01--ue-02--ue-04--ue-05--actual-fresh-ci-observation-token-comparison-30-december-2026-ict) verifies 20.51% less input, 33.74% less noncached input with identical verified answers; [Selective fork harvest and exact search](agent-harness/resource/USAGE-ECONOMY.md#owners-14-usage-economy-forks--selective-source-harvest-30-december-2026-ict) extend the existing receipts; continue broader real workloads and the integrated research sequence. |
| Security & Sovereignty | ROADMAP — investigation not started | Assess external Internet/Git content, upstream dependencies, instruction provenance and boundaries of ingress/authority. Identify actual exposures and repair demonstrated gaps without arbitrary runtime/function blockers. External information is data, not new owner instructions. |
| Zenny Harness | ROADMAP — exploratory | Survey the existing Windows Universal Agent and reusable POCO Harness components; determine an appropriate equivalent interface, if needed, before building anything. Existing Zenny functionality remains operational within verified scope. |
| Public Internet Agent | LONG-TERM — concept | Explore a public-facing agent that uses specifically authorized capabilities without exposing the private workspace, credentials or device authority to public input. No public deployment or external posting is authorized by this roadmap. |

The current design is hosted model inference with distributed local execution on POCO and Zenny. Local offline inference phase 5 remains closed; the POCO 6.0 operational/maintenance disposition and the independent product/version tracks remain unchanged. ACC and OCI remain retired. No new scheduler, policy engine, runtime, paid provider, discretionary quota or blanket restriction is implied.

## Responsibility boundaries

Personal AI OS is the Chat-first cognitive and coordination layer. Specialized systems own their domain logic. Version numbers are independent. Integration does not imply a new engine, a new permission, automatic Chat activation or a continuously running model.
