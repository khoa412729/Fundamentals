# Fundamentals — Integrated Roadmap

Updated 1 January 2027 ICT (UTC+7) for Security & Sovereignty and Zenny Harness 0.27.0. Usage Economy moved to operational monitoring on 30 December 2026. Other operational checkpoints retain their own dates. The [portfolio](agent-harness/operational/PORTFOLIO.md) is the canonical index across projects: its [current progress](agent-harness/operational/PORTFOLIO.md#current-progress--25-december-2026-1525-ict) is replaced at each checkpoint and wins over this page. This is a roadmap, not a release authorization.

| Track | Where it stands | Next |
|---|---|---|
| [POCO](agent-harness/operational/POCO-PRE-UXUI.md#current-state) | **OPERATIONAL / MAINTENANCE** · POCO Harness 6.0.2-poco/145 signed and installed. Phases 1–4 done, offline phase 5 closed. | [Scoped guest recovery](https://github.com/khoa412729/POCO/pull/113) installed without changing the APK. Maintain on demand. |
| [Rift Suite](https://github.com/khoa412729/Rift-suite) | One offline champion-select app since 25 December 2026, with four pages | The owner's use of the app and fixes to it ([decisions](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md)) |
| [Personal AI OS](agent-harness/ROADMAP.md) | v3.2 Production Adoption, PASS_LIMITED_SCOPE | Practical use, Usage Economy monitoring and maintenance on demand |
| [Zenny](agent-harness/personal-os/devices/OPERATIONAL-STATUS.md) | Accepted for practical use on 15 December 2026 | Windows tasks on demand |
| [Sandbox](https://github.com/khoa412729/Sandbox) | Private; holds its own roadmaps | See that repository |

## Cross-track direction — 28 December 2026

The owner approved recording these directions in the integrated roadmap. Usage Economy is now in operational use. Security & Sovereignty started on 30 December. The remaining directions are for future investigation. See the [portfolio](agent-harness/operational/PORTFOLIO.md#cross-track-direction--28-december-2026) for the current disposition.

| Direction | State | Scope and next step |
|---|---|---|
| [Usage Economy](agent-harness/resource/USAGE-ECONOMY.md) | MONITORING — [UE-00–UE-05](agent-harness/resource/USAGE-ECONOMY.md#master-roadmap--ue-00-to-ue-05) and [UE-06](agent-harness/resource/README.md#ue-06-attribution) | [Two-hour cache observations](agent-harness/resource/USAGE-ECONOMY.md#two-hour-cache-observations) and [natural quota continuation](agent-harness/resource/USAGE-ECONOMY.md#natural-usage-limits-and-continuation) recorded. Observe default compaction during ordinary work. Follow the [handoff](agent-harness/resource/USAGE-ECONOMY.md#handoff) for observed gaps, regressions and maintenance. |
| [Security & Sovereignty](agent-harness/operational/SECURITY-SOVEREIGNTY.md) | SS-00–06 retained · SS-07–27 scoped delivery · SS-28–60 PARTIAL | [Ecosystem checks and gaps](agent-harness/operational/SECURITY-SOVEREIGNTY.md#ecosystem-evidence) · [Earlier evidence](agent-harness/operational/SECURITY-SOVEREIGNTY.md#delivery-evidence). SS-20 remains a draft. |
| [Zenny Harness](agent-harness/personal-os/devices/ZENNY.md) | ACTIVE | [0.27.0 installed, scoped clients and archived history](agent-harness/personal-os/devices/ZENNY.md#installed-0270). [Art Studio](agent-harness/personal-os/devices/zenny/ART-STUDIO.md). [Acceptance scope](agent-harness/personal-os/devices/ZENNY.md#current-acceptance-scope) and [local test results](agent-harness/personal-os/devices/ZENNY.md#local-test-results). [0.25.1 session startup and measurements](agent-harness/personal-os/devices/ZENNY.md#session-startup-and-measurements). [0.24.1](agent-harness/personal-os/devices/ZENNY.md#worker-and-report-reliability) adds verified DOCX and XLSX exports, a dedicated worker package, lost acknowledgement recovery and per-monitor layout. [Child session](agent-harness/personal-os/devices/ZENNY.md#child-session-display-and-input) verified at 2304 × 1440 with resizing, native input, Notepad and Explorer. [0.23.0 acceptance](agent-harness/personal-os/devices/ZENNY.md#0230-continuity-checks) includes two-way report transfer, 21 concurrent batches and recovery after a Windows restart. |
| Public Internet Agent | LONG-TERM — concept | Explore a public-facing agent that uses specifically authorized capabilities without exposing the private workspace, credentials or device authority to public input. No public deployment or external posting is authorized by this roadmap. |

**SS-27 controlled handoff, 1 January 2027.** Codex on Zenny copied a synthetic fixture with the [single-task tool](agent-harness/personal-os/devices/zenny/client_task_test.py) and refused a duplicate. The [scoped recovery](agent-harness/resource/README.md#task-handoff-and-user-memory) on POCO Debian rejected a modified packet and another turn. It recovered the verified bytes and decision in 493 ms without granting authority. Claude Code SDK initialization and context inspection took 2,133 ms and confirmed the disposable memory file was active. This exercise used no model turn. Interpretation by the model and a real quota-driven switch remain unverified.

The current design is hosted model inference with distributed local execution on POCO and Zenny. Local offline inference phase 5 remains closed; the POCO 6.0 operational/maintenance disposition and the independent product/version tracks remain unchanged. No new scheduler, policy engine, runtime, paid provider, discretionary quota or blanket restriction is implied.

[Historical snapshot](https://github.com/khoa412729/Fundamentals/blob/a8e930851773ac0743490fd3d6104a7c100e29de/ROADMAP.md) · consult only for historical questions or relevant dependencies.

## Responsibility boundaries

Personal AI OS is the Chat-first cognitive and coordination layer. Specialized systems own their domain logic. Version numbers are independent. Integration does not imply a new engine, a new permission, automatic Chat activation or a continuously running model.
