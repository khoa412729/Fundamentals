# Fundamentals — Integrated Roadmap

Updated: POCO disposition 28 December 2026 ICT (UTC+7); other tracks retain their 25 December checkpoint. The [portfolio](agent-harness/operational/PORTFOLIO.md) is the canonical index across projects: its [current progress](agent-harness/operational/PORTFOLIO.md#current-progress--25-december-2026-1525-ict) is replaced at each checkpoint and wins over this page. This is a roadmap, not a release authorization.

| Track | Where it stands | Next |
|---|---|---|
| [POCO](agent-harness/operational/POCO-PRE-UXUI.md#current-state) | **OPERATIONAL / MAINTENANCE** — owner closed active development on 28 December; POCO Harness 6.0.0-poco/143 built, signed and merged; Android install confirmation pending, installed 5.7.0-poco/142; phases 1–4 DONE, offline phase 5 CLOSED | Confirm Android install and verify live artifact, then use for actual work; demand-driven fixes; evidence gaps in the linked record, no development phase queued |
| [Rift Suite](https://github.com/khoa412729/Rift-suite) | One offline champion-select app since 25 December 2026, with four pages; Core, Laboratory and Yi Lab are retired | The owner's use of the app and fixes to it ([decisions](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md)) |
| ACC | Retired on 25 December 2026: the owner did not use it, so it was paused and then deleted ([commit dcf4aa9](https://github.com/khoa412729/Fundamentals/tree/dcf4aa934b3737ad47db92dd113a492bac50a038/automation) is the last version) | None |
| [Personal AI OS](agent-harness/ROADMAP.md) | v3.2 Production Adoption, PASS_LIMITED_SCOPE | Use what exists and expand only for a demonstrated need |
| [Zenny](ai-skills/local/universal-hci/OPERATIONAL-STATUS.md) | Accepted for practical use on 15 December 2026 | Windows tasks on demand |
| [Sandbox](https://github.com/khoa412729/Sandbox) | Private; holds its own roadmaps | See that repository |
| OCI | Retired on 21 December 2026 | None |

## Responsibility boundaries

Personal AI OS is the Chat-first cognitive and coordination layer. Specialized systems own their domain logic. Version numbers are independent. Integration does not imply a new engine, a new permission, automatic Chat activation or a continuously running model.
