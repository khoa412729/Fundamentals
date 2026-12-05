# Sandbox Core development roadmap
Current kernel 1.2; integration 1.3; Living World 2.0 + Adaptive Human 2.1 + Organizational Intelligence 2.2 + Faction & Institutional Dynamics 2.3 + World Orchestration 2.4; previous suites retained. Preserve existing campaign saves.

## Reliability 1.2 — implemented; V8 checks passed
P0: K13 nonnegative revisions; K14 explicit array of ops; K15 consistent nonempty string approval references across all binding operations (not semantic verification); K16 explicit completed tick identity, validate rule/tick IDs and define migrations for historical ticks. Test rollback, stale state, duplicates and malformed input; no weakening of existing checks. Verify semantic compatibility before adopting tick policy.
P1: K17 controlled actor updates with recorded history and field constraints; K18 cancellation with reason, authority and immutable audit trail. Add relationship/event lifecycle only after defining contracts.
Exit evidence: 18/18 original groups and 18/18 added boundary/migration groups pass in V8 with assertion shim; Node CLI/CI still to run. No narrative maturity claim.

## Integration 1.3 — implemented; V8 checks passed
Checkpoint/load fidelity, state schema and migration fixtures, explicit campaign adapter interface, safe projections, compaction preserving replay evidence, bounded context. Three genres, at least one non-management. Separate actual chat trials from synthetic transactions. No per-message Git calls.

Integration evidence: 28/28 synthetic integration checks, 36/36 prior groups; three genre fixtures. Actual campaign mapping, Node CLI/CI, physical compaction and chat replay remain open.

## Living world 2.0 — autonomy foundation implemented
Actor intent and constraints, temporal memory retrieval, autonomy, causal world changes, delegation, evidence-driven progression. Prioritize failures in golden scenarios. AI owns qualitative reasoning; kernel owns invariant checking and deterministic transitions.

Evidence: 31/31 new and 64/64 prior synthetic test groups passed in V8 with assertion shim. Golden chat scenarios remain unrun.

## Adaptive Human 2.1 — implemented
Evidence-backed evolution of declared goals, skills and beliefs; optional relationship/memory utility effects, gates and goal windows. 30/30 new and 95/95 prior synthetic checks passed in V8. No psychological calibration or chat playtest claim.

## Organizational Intelligence 2.2 — implemented
Scoped mandates, resource-backed tasks, cooperative work with evidenced consent, motive gates, player escalation and reports. See test evidence; no chat playtest claim.

## Faction & Institutional Dynamics 2.3 — implemented foundation
Evidence-backed groups, membership network, issue positions, bilateral pacts and advisory collective decisions. No automatic formation, formal legitimacy or influence weights. See benchmark evidence.

## World Orchestration 2.4 — implemented foundation
Unified explicit interval with deadline barriers, cross-phase participation, bounded causal effects and resumable checkpoints. See evidence; not a gameplay maturity claim.

## Decision lifecycle 2.4.1 — playtest-driven patch
GL-001-G01: preserve nonbinding approvals, schedule review, supersede and resubmit with fresh final approval. Continue interactive validation.

## Next: Golden Scenario Playtesting & validation
Pause feature expansion. Execute the 16 golden scenarios on isolated fixtures with actual chat transcripts, distinguish technical assertions from human experience, compare against plain chat where feasible, and prioritize observed failures. Run native Node suites/CI when available. Dynamic option generation and broader progression deferred until evidence supports them.

## Experience 3.x+
Pacing, ordinary life, consequence chains and emergent arcs. Ablations against plain chat. Long-run replay, evaluation, user playtesting. Iterate based on results rather than arbitrary version milestones.

## Release gate
Every change: test case, actual result, version, evidence, limitations, compatibility/migration notes. Keep baseline immutable. Critical agency, ledger, state, visibility errors block promotion. Benchmark suite intentionally exits nonzero on v1.0. No automatic deployment or simulation between chat turns.
