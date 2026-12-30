# Fundamentals — Integrated Roadmap

Updated: 30 December 2026 ICT (UTC+7), Usage Economy moved to operational monitoring. Other operational checkpoints retain their own dates. The [portfolio](agent-harness/operational/PORTFOLIO.md) is the canonical index across projects: its [current progress](agent-harness/operational/PORTFOLIO.md#current-progress--25-december-2026-1525-ict) is replaced at each checkpoint and wins over this page. This is a roadmap, not a release authorization.

| Track | Where it stands | Next |
|---|---|---|
| [POCO](agent-harness/operational/POCO-PRE-UXUI.md#current-state) | **OPERATIONAL / MAINTENANCE** — owner closed active development on 28 December; POCO Harness 6.0.0-poco/143 built, signed, merged and installed (28 December 16:09 ICT device-session report); subsequent live user-path verification recorded in the portfolio; phases 1–4 DONE, offline phase 5 CLOSED | Use for actual work; demand-driven fixes; evidence gaps in the linked record, no development phase queued |
| [Rift Suite](https://github.com/khoa412729/Rift-suite) | One offline champion-select app since 25 December 2026, with four pages; Core, Laboratory and Yi Lab are retired | The owner's use of the app and fixes to it ([decisions](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md)) |
| ACC | Retired on 25 December 2026: the owner did not use it, so it was paused and then deleted ([commit dcf4aa9](https://github.com/khoa412729/Fundamentals/tree/dcf4aa934b3737ad47db92dd113a492bac50a038/automation) is the last version) | None |
| [Personal AI OS](agent-harness/ROADMAP.md) | v3.2 Production Adoption, PASS_LIMITED_SCOPE | Practical use, Usage Economy monitoring and maintenance on demand |
| [Zenny](agent-harness/personal-os/devices/OPERATIONAL-STATUS.md) | Accepted for practical use on 15 December 2026 | Windows tasks on demand |
| [Sandbox](https://github.com/khoa412729/Sandbox) | Private; holds its own roadmaps | See that repository |
| OCI | Retired on 21 December 2026 | None |

## Cross-track direction — 28 December 2026

The owner approved recording these directions in the integrated roadmap. Usage Economy is now in operational use. Security & Sovereignty started on 30 December. The remaining directions are for future investigation. See the [portfolio](agent-harness/operational/PORTFOLIO.md#cross-track-direction--28-december-2026) for the current disposition.

| Direction | State | Scope and next step |
|---|---|---|
| [Usage Economy](agent-harness/resource/USAGE-ECONOMY.md) | MONITORING — [UE-00–UE-05](agent-harness/resource/USAGE-ECONOMY.md#master-roadmap--ue-00-to-ue-05) | [Two-hour cache observations](agent-harness/resource/USAGE-ECONOMY.md#two-hour-cache-observations) and [natural quota continuation](agent-harness/resource/USAGE-ECONOMY.md#natural-usage-limits-and-continuation) recorded. Observe default compaction during ordinary work. Follow the [handoff](agent-harness/resource/USAGE-ECONOMY.md#handoff) for observed gaps, regressions and maintenance. |
| [Security & Sovereignty](agent-harness/operational/SECURITY-SOVEREIGNTY.md) | ACTIVE · PARTIAL — SS-00 through SS-06 | Git receipt recovery corrected. POCO memory blocks and deployment evidence verified. Connector review partial. [Resume](agent-harness/operational/SECURITY-SOVEREIGNTY.md#handoff) with device evidence and release provenance. |
| Zenny Harness | ROADMAP — exploratory | Survey the existing Windows Universal Agent and reusable POCO Harness components; determine an appropriate equivalent interface, if needed, before building anything. Existing Zenny functionality remains operational within verified scope. |
| Public Internet Agent | LONG-TERM — concept | Explore a public-facing agent that uses specifically authorized capabilities without exposing the private workspace, credentials or device authority to public input. No public deployment or external posting is authorized by this roadmap. |

The current design is hosted model inference with distributed local execution on POCO and Zenny. Local offline inference phase 5 remains closed; the POCO 6.0 operational/maintenance disposition and the independent product/version tracks remain unchanged. ACC and OCI remain retired. No new scheduler, policy engine, runtime, paid provider, discretionary quota or blanket restriction is implied.

## Responsibility boundaries

Personal AI OS is the Chat-first cognitive and coordination layer. Specialized systems own their domain logic. Version numbers are independent. Integration does not imply a new engine, a new permission, automatic Chat activation or a continuously running model.
