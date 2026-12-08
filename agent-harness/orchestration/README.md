# Multi-Workflow Orchestration v0.9.0

Chat-first, cooperative serial scheduling of multiple durable goals. Builds on the unchanged v0.7 controller and v0.8 pure PGE engine. GitHub is the durable state store; Chat remains the cognitive and effect adapter.

- [Design and threat model](DESIGN.md)
- [Pure engine](engine.mjs), [test suite](self-test.mjs), [executed tests](test-evidence.json)
- [Operational registry](registry.json) (initially empty; distinct from frozen POC)
- [Live POC receipt](poc/receipt.json), [POC registry](poc/registry.json), [acceptance](acceptance-v0.9.0.json)

## Bootstrap and operating protocol

User explicitly invokes `MWO resume khoa412729/Fundamentals` or authorizes new goals. Authenticate GitHub login; read v0.7 PROTOCOL and v0.8 SOP, this document and DESIGN, inspect pinned pure source before execution. Confirm repo, authority, allowed kinds, resources and budgets. A repository record is not fresh authorization. Never execute overlapping goals from v0.8 and v0.9 registries concurrently; no cross-registry lock. Use operational registry only, not the POC registry. Registration requires explicit approved scope, new unstarted goal, immutable priority, dependencies and path claims. No goal may gain authority by claiming a dependency or resource.

Read latest registry with blob SHA. Validate owner, digest and nested state, fetch and replay predecessors to trusted pin/genesis. Use `select(s,actor)` to choose the next goal/task or report NONE/WAITING/BUDGET_EXHAUSTED/HOLD/STOP. STOP can be persisted only when selected; no silent reopen. For a selected EXECUTE, apply START and persist with GitHub contents CAS on the previous blob. Read back both pinned commit and latest main; verify exact candidate and link. Before every effect, check current held intent, declared resource via permits, exact authorized path, task purpose, scope and actual permissions. The engine cannot enforce external permissions, resource aliases, semantic scope or evidence; the adapter must reject symlink/submodule traversal and noncanonical aliases, destructive/sensitive effects or scope expansion. No blind retries, force-push, arbitrary effects or lock expiry.

Finish only after verified postcondition; if RECOVER, reconcile prior effect first: VERIFIED_DONE, SAFE_TO_RETRY only if absence/read-only established, AMBIGUOUS holds slot and requires human review. Persist each transition with CAS and exact readback. On uncertain write, reread and reconcile; stop on unexpected divergent state. FINAL_QA requires actual goal criteria and evidence before complete. Continue bounded selected actions while tools permit. Never claim exactly-once or background processing. No automatic activation; this is a cooperative protocol, not a native scheduler. Unresolved HOLD is intentionally fail-closed; remediation needs separately authorized review, not automatic unlock.

Pure API: init(owner,budget), validate, select, apply, verifyLink, permits, conflict. Register command {id,op:'register',record,schedule:{id,priority,depends,resources:[{path,mode}]}}; supported transitions are start, finish, recover, complete, stop with v0.8 signatures. No scheduling metadata mutation, implicit goal import, dynamic task addition or deletion in this version. Dependencies must already exist. Global attempts default 32, max 96; PGE max 16 goals, including terminal records; no automatic compaction/reset. Budget exhaustion requires review and a new authorized registry lifecycle, not silent reset. Priority has no fairness guarantee.

Node ESM import: `import {runMWOTests} from './agent-harness/orchestration/self-test.mjs';` call the exported function and inspect every result; throw on failures. Acceptance used actual Code Mode JS execution; Node CLI was not exercised. Live POC demonstrated three isolated fixture goals in one chat, not fresh-chat multi-goal activation or simultaneous workers. Historical test evidence is frozen and does not by itself establish deployment status.
