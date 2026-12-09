# AI Command Center (ACC) — Roadmap

Updated: 2026-12-09. Milestone direction supplied by the owner. Proposed gates below refine that direction for review; they do not authorize implementation, permission expansion or deployment.

| Version | Focus | Intended outcome | Status |
|---|---|---|---|
| v1.0 | Production Reliability | Sufficient stability for sustained operation | Functional PASS_LIMITED_SCOPE; 24h soak open |
| v1.1 | Autonomous Execution | Expand real operational tasks within granted permissions | Candidate CI PASS; production promotion blocked pending soak review |
| v2.0 | Unified Runtime | Deep integration of ACC, Personal AI OS and specialized systems such as Rift Suite, without duplicate engines | Read-only rehearsal CI PASS; production blocked |

## v1.0 — Production Reliability

Current deployed baseline: 1.0.0, revision 13. [Acceptance](reliability/acceptance.json), [checkpoint](reliability/checkpoint.json), [runbook](reliability/README.md). Live functional closure includes archive integrity and next-slot recovery. Original soak has one recorded exception; preserve it. Assess a separately baselined clean observation window under guarded controls, with at least 24 hours, at least 276 distinct five-minute cycles, at most 12 missed slots, zero exception cycles and no current issues. Do not equate a 24h pass with indefinite stability. Same-slot retry and forced live crash recovery remain unverified in production.

## v1.1 — Autonomous Execution

Proposed acceptance gates:
- Inventory useful recurring work; prioritize measurable operational needs, not engine growth.
- Register bounded task types using existing queue, scheduler, checkpoints, task registry, health and recovery. Validate inputs, permissions, idempotency, resource budgets and terminal outcomes.
- Execute representative real tasks with receipts, negative authorization tests, regression checks and measured manual interventions. Separate simulated faults from live observations.
- No arbitrary commands, unauthorized dispatch, runtime GitHub write access, OAuth expansion, additional triggers or paid AI API dependencies under current constraints. Block and record tasks outside authorized scope.

## v2.0 — Unified Runtime

Proposed acceptance gates:
- Preserve distinct responsibilities: Personal AI OS supplies host-activated intent, goal and governance coordination; ACC supplies bounded durable execution; Rift Suite retains its specialized domain logic.
- Inventory existing contracts and capabilities; reuse engines, registries and checkpoints through explicit adapters. Do not duplicate schedulers, workflow engines or domain logic.
- Demonstrate end-to-end authorized cross-system workflows with stable identities, evidence, conflict handling, recovery and regression tests; record capability and permission boundaries.
- No claim of automatic Chat activation, continuous model runtime, unrestricted cross-repository execution or expanded permissions. Infrastructure changes require independent validation and authorization.

## Sequencing

Close or explicitly review v1.0 reliability gates before production promotion of v1.1. Use real workflow evidence to scope v1.1 and use its results to refine v2.0. Planning and read-only inventory may proceed without changing the production runtime. No committed dates.

Related: [Personal AI OS roadmap](../agent-harness/ROADMAP.md) (independent version numbering), [repository roadmap](../ROADMAP.md).

[v2.0 read-only integration rehearsal](unified-runtime/README.md) — CI PASS (11/11); no production release.
