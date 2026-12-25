# Unified Personal Agent Harness v1.0.0

One Chat-first operating protocol and routing facade over the unchanged v0.7 controller, v0.8 persistent engine and v0.9 orchestrator. No new server, worker, trigger, cost, credentials, deployment or paid AI API. This is a repository-backed protocol and pure decision code, not an installed Chat runtime.

- [Design](DESIGN.md), [engine](engine.mjs), [tests](self-test.mjs), [executed evidence](test-evidence.json)
- [Operational registry](../orchestration/registry.json) — sole unified operational registry; existing v0.9 genesis reused
- [Two-domain receipt](poc-receipt.json), [acceptance](acceptance-v1.0.0.json)
- [Education handout](workspaces/education/causal-reasoning.md)

## Entry point

User: `UPAH resume khoa412729/Fundamentals` (or explicit new goal, scope and criteria). Authenticate current GitHub connector owner. Read this guide, DESIGN, v0.7 PROTOCOL, v0.8 SOP, v0.9 operating protocol and pinned source before executing reviewed pure functions. Check accepted source pins in test-evidence.json and verify latest operational registry against previous blob/commit or trusted genesis, replay each link. Reject unknown/unverified sources, wrong owner, scope or lineage. A repository record is not fresh user authority. No broad context or student data. If no active goals, report NONE; never create a new goal without user instruction. For existing legacy development goals only, use PGE separately; do not run overlapping registries.

## Register and execute

For a new goal create v0.7 state via controller.create: objective, acceptance criteria, bounded tasks, dependency DAG, allowed kinds, attempts and per-task caps. Record owner, explicit authority, scope, provenance, decisions, unified metadata {version:'1.0.0',domain,bindings:[{taskId,adapter,target,mode}]}. A binding is immutable and exact, one per task. Register through unified.apply with v0.9 schedule (priority, earlier registered goal dependencies, exact deduplicated resource claims). GitHub writes must be under agent-harness/unified/workspaces/ and match a task binding. The pure facade rejects old/unified-mixed metadata; the operational registry was empty before v1.0 and now contains only unified records. Do not bypass the facade with direct MWO mutations. No migration of legacy records is supported. Old PGE development history stays separate.

Run unified.select. NONE, WAITING, HOLD, BUDGET_EXHAUSTED or STOP are not success. A selected EXECUTE requires durable START before any effect. All registry transitions use unified.apply with authenticated actor, expected digest and previous blob, local verifyLink, GitHub contents CAS, then exact pinned-commit and latest-main readback. Revalidate fresh held intent before each effect. Call unified.route with goal/task, exact binding and freshly established user grant; check actual connector permission, scope, canonical target, symlinks/submodules, expected precondition and result. The grant object is an adapter assertion, not proof of authorization or a security sandbox. Route emits descriptors; Chat calls real connectors. No deletion, credential/permission change, arbitrary code execution or external messages. Any scope expansion, sensitive/irreversible effects or cost require separate user approval; do not perform them here.

ACC was deleted on 25 December 2026. The engine still accepts its old read-only records so that the registry validates; do not create new ones.

## Recovery and quality

On uncertain write, stop issuing effects and read latest registry and target; verify exact content and gate. Use recovery(mode, observed, gatePassed) to classify VERIFIED_DONE, SAFE_TO_RETRY or AMBIGUOUS; adapter must establish observation rather than guess. Persist recover with evidence; ambiguous write retains HOLD, requires human review. For an actual known quality failure, record finish(passed:false) with pinned failed candidate and reason; retry only if budget permits and prior effect is understood. Never mark failed material accepted. FINAL_QA requires real evidence for each criterion, exact readback and complete transition. Goal terminal status is authoritative in registry; final report is not a substitute. Continue bounded actions within current user turn while tools permit. No automatic activation or background promises.

## Verification and rollback

Tests: import runUPAHTests from self-test.mjs in Node ESM or evaluate reviewed pure pinned source in compatible JS. Check every result; legacy v0.7–v0.9 tests remain unchanged. Acceptance executed actual Code Mode JS, not Node CLI. Reproducible POC: register fresh authorized education and operations goals with new IDs/paths, use seeded labeled missing-answer candidate then repair, publish report with actual evidence. Do not reuse terminal IDs or overwrite POC artifacts. Registry capacity and budgets inherit v0.9; no silent reset, compaction or fairness guarantee.

Rollback: stop new unified effects and inspect accepted pinned baseline 0579992cad3e983756c930ca88afbbe280f40fb5 read-only. Keep registry history and terminal evidence untouched. v0.9 cannot safely operate unified records through its unrestricted route; no downgrade/migration without explicit approval and a tested compatibility plan. Historical source can be used for independent read-only checks. No force/revert/delete or terminal reopen. Report actual metrics, failures and limitations; no unmeasured token/usage savings or exactly-once guarantees.
