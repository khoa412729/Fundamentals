# Fundamentals — Integrated Roadmap

Updated: 30 December 2026 ICT (UTC+7), Usage Economy moved to operational monitoring. Other operational checkpoints retain their own dates. The [portfolio](agent-harness/operational/PORTFOLIO.md) is the canonical index across projects: its [current progress](agent-harness/operational/PORTFOLIO.md#current-progress--25-december-2026-1525-ict) is replaced at each checkpoint and wins over this page. This is a roadmap, not a release authorization.

| Track | Where it stands | Next |
|---|---|---|
| [POCO](agent-harness/operational/POCO-PRE-UXUI.md#current-state) | **OPERATIONAL / MAINTENANCE** — owner closed active development on 28 December; POCO Harness 6.0.0-poco/143 built, signed, merged and installed (28 December 16:09 ICT device-session report); subsequent live user-path verification recorded in the portfolio; phases 1–4 DONE, offline phase 5 CLOSED | Use for actual work; demand-driven fixes; evidence gaps in the linked record, no development phase queued |
| [Rift Suite](https://github.com/khoa412729/Rift-suite) | One offline champion-select app since 25 December 2026, with four pages | The owner's use of the app and fixes to it ([decisions](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md)) |
| [Personal AI OS](agent-harness/ROADMAP.md) | v3.2 Production Adoption, PASS_LIMITED_SCOPE | Practical use, Usage Economy monitoring and maintenance on demand |
| [Zenny](agent-harness/personal-os/devices/OPERATIONAL-STATUS.md) | Accepted for practical use on 15 December 2026 | Windows tasks on demand |
| [Sandbox](https://github.com/khoa412729/Sandbox) | Private; holds its own roadmaps | See that repository |

## Cross-track direction — 28 December 2026

The owner approved recording these directions in the integrated roadmap. Usage Economy is now in operational use. Security & Sovereignty started on 30 December. The remaining directions are for future investigation. See the [portfolio](agent-harness/operational/PORTFOLIO.md#cross-track-direction--28-december-2026) for the current disposition.

| Direction | State | Scope and next step |
|---|---|---|
| [Usage Economy](agent-harness/resource/USAGE-ECONOMY.md) | MONITORING — [UE-00–UE-05](agent-harness/resource/USAGE-ECONOMY.md#master-roadmap--ue-00-to-ue-05) | [Two-hour cache observations](agent-harness/resource/USAGE-ECONOMY.md#two-hour-cache-observations) and [natural quota continuation](agent-harness/resource/USAGE-ECONOMY.md#natural-usage-limits-and-continuation) recorded. Observe default compaction during ordinary work. Follow the [handoff](agent-harness/resource/USAGE-ECONOMY.md#handoff) for observed gaps, regressions and maintenance. |
| [Security & Sovereignty](agent-harness/operational/SECURITY-SOVEREIGNTY.md) | FOUNDATION VERIFIED · limited scope, maintenance on demand | Zenny and POCO device tests passed. [Handoff](agent-harness/operational/SECURITY-SOVEREIGNTY.md#handoff) covers release provenance, live peer behavior and remaining evidence. |
| [Zenny Harness](agent-harness/personal-os/devices/ZENNY.md) | ACTIVE | Unified Windows app 0.10.0 with eighteen local MCP tools. Isolated Edge batches, lost-receipt recovery and native field feedback verified on controlled targets. Hardware WGC and Word report recovery tested on Zenny. Broader app coverage pending. |
| Public Internet Agent | LONG-TERM — concept | Explore a public-facing agent that uses specifically authorized capabilities without exposing the private workspace, credentials or device authority to public input. No public deployment or external posting is authorized by this roadmap. |

The current design is hosted model inference with distributed local execution on POCO and Zenny. Local offline inference phase 5 remains closed; the POCO 6.0 operational/maintenance disposition and the independent product/version tracks remain unchanged. No new scheduler, policy engine, runtime, paid provider, discretionary quota or blanket restriction is implied.

[Historical snapshot](https://github.com/khoa412729/Fundamentals/blob/a8e930851773ac0743490fd3d6104a7c100e29de/ROADMAP.md) · consult only for historical questions or relevant dependencies.

## Responsibility boundaries

Personal AI OS is the Chat-first cognitive and coordination layer. Specialized systems own their domain logic. Version numbers are independent. Integration does not imply a new engine, a new permission, automatic Chat activation or a continuously running model.
