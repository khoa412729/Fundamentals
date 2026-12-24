# Chat-first Personal Agent Harness — Roadmap

Updated: 24 December 2026. v3.2 is the latest version and nothing newer is planned; see the [portfolio](operational/PORTFOLIO.md) for what is being worked on. This is a planning document, not a release announcement or authorization to implement every future milestone.

## Baseline

- Historical ACC v0.6.0 baseline: operational hardening, revision 8. [Acceptance](../automation/acceptance-v0.6.0.json). Current ACC deployment: v1.1.12 revision 26, in maintenance ([current state](../automation/CURRENT.md)). [ACC roadmap](../automation/ROADMAP.md) · [v1.0.0 acceptance](../automation/reliability/acceptance.json). Independent version numbering.
- Agent Harness v0.7.0: autonomous execution batching in Chat, independent from the Apps Script release. [POC acceptance](acceptance-v0.7.0.json): PASS_LIMITED_SCOPE; 8/8 tasks, 6/6 final gates, 0 additional user continuation turns, 3 checkpoint restores. A real per-batch tool-call limit was recovered within the same turn. No matched empirical baseline for intervention reduction.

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
| v3.1 | Runtime Integration | Accepted — limited scope | Submit and reconcile work through the existing ACC queue; two actual workflows |
| v3.2 | Production Adoption | Accepted — limited scope | Four scoped production artifacts and one real ACC health workflow |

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
- Integrate accepted v0.7–v0.9 capabilities with ACC v0.6 as an optional execution adapter.
- Validate end-to-end workflows in at least two distinct domains with recorded outcomes, human-intervention counts and failure recovery.
- Publish a reproducible operating guide and acceptance record; retain versioned rollback and clear human approval gates.

### v1.1–v2.0
- v1.1: measure and compare recurring QA failures; propose bounded revisions; regressions must be checked before adopting changes.
- v1.2: establish measurement coverage before asserting savings; distinguish serialized context length from model tokens and subscription usage.
- v1.3: version and retrieve proven patterns with source provenance, validity conditions and privacy safeguards.
- v2.0: demonstrate controlled adaptation across domains; keep human authority, auditable state and explicit resource limits.

## Architecture constraints

Chat remains the primary cognitive and coordination environment. Work, Codex, paid AI API and Scheduled Tasks are not dependencies of the main execution path. External tools may be used only within authorized scope. The existing Apps Script release is separate and must not be changed implicitly. Prefer single-turn batching, then durable continuation in a later authorized turn. Persistent goals do not automatically wake Chat; native automatic cross-turn activation remains unresolved. No claim of account-wide instruction installation, continuous model runtime, unlimited usage, guaranteed latency or provider/model independence without validation.

## Development policy

Advance versions after evidence-based acceptance, not simply because the version is on the roadmap. Record limitations, actual failures, corrections and measured metrics separately from estimates. Future milestones have no committed dates; proposed gates and sequencing may change after real use. v0.8 is accepted within its [documented POC scope](persistent-goals/acceptance-v0.8.0.json), including a real user-activated new-conversation continuation with explicit user attestation. v0.9 is accepted within the [cooperative serial POC scope](orchestration/acceptance-v0.9.0.json); independent and dependent goals, shared path arbitration, stale CAS and predecessor replay verified. v1.0 is accepted within the [documented two-domain scope](unified/acceptance-v1.0.0.json); unified routing, seeded QA repair, real bounded ACC reads and GitHub checkpoint replay verified. ACC command submission remains outside scope. v1.1 is accepted within the [documented scope](improvement/acceptance-v1.1.0.json): pinned incidents, matched model fixtures, actual bounded read-only replay and gated staged improvement. Production adoption remains unapproved. v1.2 is accepted within the [limited POC scope](resource/acceptance-v1.2.0.json): matched live immutable reads, exact-field context projection and regression checks. Provider token use and broader operational savings remain unverified; opt-in utility, no production policy change.


v1.3 Experience Reuse: [acceptance](experience/acceptance-v1.3.0.json). Opt-in, three pinned patterns; trusted adapter required.


v2.0 accepted within the [bounded read-only POC scope](adaptive/acceptance-v2.0.0.json). Broader autonomous adaptation, cross-domain matched evaluation and end-to-end resource benefit remain unverified.


v2.1 accepted within the [three-intent operational POC](operational/acceptance-v2.1.0.json); zero additional user turns observed in this execution, not a generalized autonomy claim. Broader workflow adoption, continuous learning and automatic activation remain unverified.


v2.2 accepted within the [learning POC](learning/acceptance-v2.2.0.json). Runtime bundle remains REVIEW_REQUIRED due to increased cold-load bytes. Broader learning and production adoption remain unverified.


v2.3 accepted within [bounded recovery POC](autonomous/acceptance-v2.3.0.json). Automatic activation and expanded workflow coverage remain unverified.


## v3.0 release boundary

[Acceptance](personal-os/acceptance-v3.0.0.json): 400 checks, two completed actual jobs, five source-review domains, two connectors. General workflow/skill orchestration, broader administrative outcomes, fresh-chat v3 test, native activation and end-to-end resource measurements remain open. No automatic authorization or policy change.

## v3.1 — Runtime Integration

PASS_LIMITED_SCOPE: bounded ACC queue submission/reconciliation through existing v0.6 worker; two actual workflows, six verified steps, 119 native CI checks including 46 v3.0 regressions. Existing v3.0 registry unchanged. [Acceptance](runtime/acceptance-v3.1.0.json). No general runtime, automatic Chat activation or new permissions. Next: real-world adoption and evidence-based workflow expansion, not version growth for its own sake.

## v3.2 — Production Adoption

PASS_LIMITED_SCOPE: four scoped production artifacts, 265 pinned baseline blobs and 13 local methods, 34 historical plan rows, one real ACC health workflow and 142 native CI checks. [Acceptance](production/acceptance-v3.2.0.json). No classroom pilot, external administrative signoff, upstream skill installation, new engine or automatic activation. Next: use artifacts and measure actual outcomes; no speculative version growth.

## Cross-track direction

ACC v1.1 Autonomous Execution and v2.0 Unified Runtime were accepted in their defined scopes on 10 December 2026 ([ACC roadmap](../automation/ROADMAP.md)). Reuse existing Personal AI OS v3.2 and specialized systems through authorized adapters; no speculative OS version increment or duplicate engines. See [integrated roadmap](../ROADMAP.md).
