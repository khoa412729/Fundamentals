# Autonomous Operations v2.3

User-activated read-only recovery facade over v2.1 operational engine. No installed Chat runtime, scheduler, automatic cross-chat wakeup or background activity. External signal may identify work but cannot authorize execution.

## Resume
Read current accepted release, verify reviewed engine pins, exact main/branch head and current registry blob. Verify the snapshot chain against actual parent blobs (v2.1 accepted revision 12 is the historical anchor; v2.3 extends to revision 22). Verify current explicit user authority and connector permissions. Do not reuse stored grants as authorization. Call trigger with exact current registry identity, then next. NONE is terminal; NEEDS_AUTHORITY requires user input; RECONCILE requires evidence lookup first, not immediate handoff.

For an EXECUTE decision persist START and read back its registry. NEW_HELD_INTENT is permitted only for a just-created, independently verified intent that the trusted host knows has not yet called its adapter. Do not reassert it after interruption or uncertainty. No exactly-once claim. Before any recovered read, check the exact receipt location and current committed registry. Existing receipt: verify Git blob, receipt digest, state, domain gate and source scope; finish from it without rereading the business source. Verified absence: persist a READ_INTERRUPTED observation and use recover-read to consume the interrupted attempt before another start. Retry only within original scope and budget. Never recover a write using this read-only path. If evidence is ambiguous, reconcile or escalate only when unresolved. At final QA reread receipt and verify final criteria before completing.

All registry transitions use verified actual prior Git blob, verifyLink, commit snapshot and registry, compare-and-swap branch head, and read back before next external effect. Classify true authority blockers, evidence reconciliation and terminal states distinctly. Continue same-turn when tools permit. If a tool fails, verify what persisted before retrying. No promise of work after turn ends.

## Evidence
Two deliberate interruption trials used actual GitHub and ACC reads; both completed, one without repeated business read and one with bounded second attempt. See evidence/, test-evidence.json, regression-v2.3.json, acceptance-v2.3.0.json. An organic connector disconnect and a tool-call cap were also handled in this development turn. The learning sidecar remains anchored to historical v2.1; it cannot authorize current execution. Rollback: stop new recovery actions, inspect historical v2.2 read-only; preserve all v2.3 history, never downgrade/replay the extended ledger through an older engine that cannot interpret recover-read.

Future activation mechanisms require explicit separate authorization, actual trigger integration and evidence. No new scheduler or workflow added in this release.
