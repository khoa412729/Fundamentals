# Chat-first Personal Agent Harness — Roadmap

Updated 30 December 2026 ICT. v3.2 remains the latest version; no new version is scheduled. See the [portfolio](operational/PORTFOLIO.md) for operational work and owner-directed cross-track planning. This is a planning document, not a release announcement or authorization to implement every future milestone.

## Baseline

- Agent Harness v0.7.0: autonomous execution batching in Chat, [POC acceptance](acceptance-v0.7.0.json): PASS_LIMITED_SCOPE; 8/8 tasks, 6/6 final gates, 0 additional user continuation turns, 3 checkpoint restores. A real per-batch tool-call limit was recovered within the same turn. No matched empirical baseline for intervention reduction.

## Version roadmap

| Version | Focus | Status | Intended outcome |
|---|---|---|---|
| v0.6 | Operational Hardening | Accepted | Reliable bounded workflow execution, checkpoint, retry, recovery and CI/CD |
| v0.7 | Autonomous Execution Batching | POC accepted | Continue selecting, executing and validating tasks within a single Chat turn |
| v0.8 | Persistent Goal Engine | Accepted — limited-scope fresh-chat POC | Resume a known goal across sessions using an external durable state |
| v0.9 | Multi-Workflow Orchestration | Accepted — limited-scope cooperative POC | Coordinate several goals, dependencies, priorities and conflicting writes |
| v1.0 | Unified Personal Agent Harness | Accepted — limited-scope two-domain POC | Integrate execution, goals, governance, recovery and reusable capabilities |
| v1.1 | Workflow Self-evaluation & Improvement | Accepted — limited-scope evaluation and staged improvement POC | Identify recurring failures and propose evidence-based process improvements |
| v1.2 | Resource & Token Optimization | Accepted — limited-scope matched read and context POC | Measure resource use and reduce redundant context, work and tool calls |
| v1.3 | Experience Reuse | Accepted — limited-scope POC | Reuse validated patterns and lessons from prior projects |
| v2.0 | Adaptive Personal AI System | Accepted — limited-scope POC | Adapt workflows to varied domains and goals under user-controlled governance |
| v2.1 | Operational Integration | Accepted — limited-scope POC | Common ledger, structured intent dispatch and actual workflow metrics |
| v2.2 | Continuous Learning | Accepted — limited-scope POC | Verified operational observations, controlled experiments and staged advice |
| v2.3 | Autonomous Operations | Accepted — limited-scope POC | Bounded user-activated recovery and blocker classification |
| v3.0 | Personal AI Operating System | Accepted — limited-scope POC | Unified bounded cross-domain facade, two live connectors, common ledger |
| v3.2 | Production Adoption | Accepted — limited scope | Three scoped production artifacts |

## Proposed acceptance gates (to refine before implementation)

### v0.8 — Persistent Goal Engine
- Goal registry with stable IDs, scope, acceptance criteria, budgets, decisions, evidence and next action.
- Versioned checkpoint and resume protocol; explicit ownership and permission checks; avoid duplicate or ambiguous effects.
- Verify a real cross-conversation continuation using saved state, without requiring the original transcript. Distinguish manual activation of a new chat from automatic activation.
- Reject invalid or conflicting checkpoints and preserve completed evidence. A failed or blocked goal must remain distinguishable from a completed goal.

### v0.9 — Multi-Workflow Orchestration
- Goal selection, dependency graph, priority, shared-resource conflict detection and bounded execution.
- Demonstrate at least two independent goals and one dependency or contention case; prevent duplicate writes and unsafe scope escalation.

### v1.0 — Unified Personal Agent Harness
- Integrate accepted v0.7–v0.9 capabilities.
- Validate end-to-end workflows in at least two distinct domains with recorded outcomes, human-intervention counts and failure recovery.
- Publish a reproducible operating guide and acceptance record; retain versioned rollback and clear human approval gates.

### v1.1–v2.0
- v1.1: measure and compare recurring QA failures; propose bounded revisions; regressions must be checked before adopting changes.
- v1.2: establish measurement coverage before asserting savings; distinguish serialized context length from model tokens and subscription usage.
- v1.3: version and retrieve proven patterns with source provenance, validity conditions and privacy safeguards.
- v2.0: demonstrate controlled adaptation across domains; keep human authority, auditable state and explicit resource limits.

## Architecture constraints

Chat remains the primary cognitive and coordination environment. Work, Codex, paid AI API and Scheduled Tasks are not dependencies of the main execution path. External tools may be used only within authorized scope. Prefer single-turn batching, then durable continuation in a later authorized turn. Persistent goals do not automatically wake Chat; native automatic cross-turn activation remains unresolved. No claim of account-wide instruction installation, continuous model runtime, unlimited usage, guaranteed latency or provider/model independence without validation.

## Development policy

Advance versions after evidence-based acceptance, not simply because the version is on the roadmap. Record limitations, actual failures, corrections and measured metrics separately from estimates. Future milestones have no committed dates; proposed gates and sequencing may change after real use. v0.8 is accepted within its [documented POC scope](persistent-goals/acceptance-v0.8.0.json), including a real user-activated new-conversation continuation with explicit user attestation. v0.9 is accepted within the [cooperative serial POC scope](orchestration/acceptance-v0.9.0.json); independent and dependent goals, shared path arbitration, stale CAS and predecessor replay verified. v1.0 is accepted within the [documented two-domain scope](unified/acceptance-v1.0.0.json); unified routing, seeded QA repair, bounded reads and GitHub checkpoint replay verified. v1.1 is accepted within the [documented scope](improvement/acceptance-v1.1.0.json): pinned incidents, matched model fixtures, actual bounded read-only replay and gated staged improvement. Production adoption remains unapproved. v1.2 is accepted within the [limited POC scope](resource/acceptance-v1.2.0.json): matched live immutable reads, exact-field context projection and regression checks. Provider token use and broader operational savings remain unverified; opt-in utility, no production policy change.


v1.3 Experience Reuse: [acceptance](experience/acceptance-v1.3.0.json). Opt-in, three pinned patterns; trusted adapter required.


v2.0 accepted within the [bounded read-only POC scope](adaptive/acceptance-v2.0.0.json). Broader autonomous adaptation, cross-domain matched evaluation and end-to-end resource benefit remain unverified.


v2.1 accepted within the [three-intent operational POC](operational/acceptance-v2.1.0.json); zero additional user turns observed in this execution, not a generalized autonomy claim. Broader workflow adoption, continuous learning and automatic activation remain unverified.


v2.2 accepted within the [learning POC](learning/acceptance-v2.2.0.json). Runtime bundle remains REVIEW_REQUIRED due to increased cold-load bytes. Broader learning and production adoption remain unverified.


v2.3 accepted within [bounded recovery POC](autonomous/acceptance-v2.3.0.json). Automatic activation and expanded workflow coverage remain unverified.


## v3.0 release boundary

[Acceptance](personal-os/acceptance-v3.0.0.json): 400 checks, two completed actual jobs, five source-review domains, two connectors. General workflow/skill orchestration, broader administrative outcomes, fresh-chat v3 test, native activation and end-to-end resource measurements remain open. No automatic authorization or policy change.

## v3.2 — Production Adoption

PASS_LIMITED_SCOPE: three scoped production artifacts, 265 pinned baseline blobs and 13 local methods, 34 historical plan rows. [Acceptance](production/acceptance-v3.2.0.json). No classroom pilot, external administrative signoff, upstream skill installation, new engine or automatic activation. Next: use artifacts and measure actual outcomes; no speculative version growth.

## Cross-track direction

Reuse existing Personal AI OS v3.2 and specialized systems through authorized adapters; no speculative OS version increment or duplicate engines. See [integrated roadmap](../ROADMAP.md#cross-track-direction--28-december-2026).

[Version history](https://github.com/khoa412729/Fundamentals/blob/a8e930851773ac0743490fd3d6104a7c100e29de/agent-harness/ROADMAP.md)

**30 December — Usage Economy · MONITORING.** The current development phase is closed. Use the [adopted practices](resource/README.md) in everyday work. Record new evidence when it arises and maintain the tools on demand. The [current handoff](resource/USAGE-ECONOMY.md#handoff) covers open observations and the scope of [Claude Code adoption](resource/USAGE-ECONOMY.md#claude-code-startup). Subscription savings remain unverified.

**31 December — [Security & Sovereignty](operational/SECURITY-SOVEREIGNTY.md) · runtime adoption PARTIAL.** Extend the verified foundation at individual execution boundaries. SS-07–11 cover scoped execution, credential isolation, provenance, disclosure and regression recovery. [Current evidence](operational/SECURITY-SOVEREIGNTY.md#runtime-handoff) separates hosted tests, device results and outstanding work.

[Zenny Harness](personal-os/devices/ZENNY.md) is consolidating Windows execution into one application. [Version 0.20.0](personal-os/devices/ZENNY.md#runtime-acceptance) adds a single-task MCP mode and pinned diagnostics to the existing 36 MCP tools, a report-only client mode, Word PDF export, isolated Edge batches, Unicode field verification, UIA state and [local realtime observation](personal-os/devices/zenny/README.md) alongside dashboard, tray, CLI, verified copy and diagnostics. Public Internet Agent remains a long-term concept. Native device execution with hosted inference continues. Offline POCO phase 5 and active POCO development remain closed.

[Architecture reassessment and provider portability](operational/ARCHITECTURE-REASSESSMENT.md) · Design proposal in Vietnamese with source evidence and acceptance scenarios. Consult for architecture decisions. Current work remains in the [portfolio](operational/PORTFOLIO.md).
