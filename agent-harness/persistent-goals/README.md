# Persistent Goal Engine v0.8.0 — accepted within cross-chat POC scope

PGE wraps the accepted v0.7 controller; ACC v0.6 remains an optional external adapter and is unchanged. GitHub private main is the trusted durable store. No Work, Codex, AI API, scheduled task or continuous model runtime. Chat is the orchestrator, the pure engine supplies deterministic state decisions; no tool sandbox or model wake-up.

## Entry points

- [SOP](SOP.md) — bootstrap, execution, authorization, CAS and recovery.
- [Engine](engine.mjs), [self-test](self-test.mjs) — Node ESM, no dependencies. Run `node agent-harness/persistent-goals/self-test.mjs` and `node agent-harness/self-test.mjs`.
- [Live registry](registry.json) — authoritative checkpoint after migration.
- [Development checkpoint](dev-checkpoint.json) — historical v0.7 development ledger, frozen at migration; do not write after registry exists.
- [Test evidence](test-evidence.json), [acceptance](acceptance-v0.8.0.json).

## Architecture

User-activated Chat -> owner/scope/bootstrap check -> verified GitHub registry + predecessor -> PGE select/compact -> v0.7 next/action -> authorized tool -> readback -> PGE transition -> GitHub CAS -> repeat. Each registry snapshot has schema, revision, previous digest/blob, operation and goals. Every goal has stable ID, owner, objective, authority, scope, provenance, decisions, full task/event ledger, budgets, acceptance criteria and evidence. Next action is derived, not stored as an independently mutable field. A compact context is a view; keep the full snapshot and Git history. Single selected active goal; multiple active goals require explicit ID (no orchestration until v0.9). Limit 16 goal records, 64 decisions per record, 240000 canonical characters and 10000 revisions, plus v0.7 limits. No deletion or implicit reopen. Use a new authorized goal when a terminal or exhausted one needs further work.

## Trust boundaries

SHA-256 of canonical JSON is an unkeyed integrity check, not a signature. GitHub blob identity and trusted main history anchor it. Replay the predecessor operation to catch altered completed evidence or scope. Privileged history rewrite or malicious trusted writers are outside the guarantee; compare to a pinned known good commit when suspected. Adapter must verify real GitHub login, repository/path authority, blob identity, evidence and external effects; the engine cannot authenticate an actor string or enforce semantic scope. MigrationRef and evidence refs are claims until adapter verifies them. No exactly-once guarantees across GitHub and another tool. Ambiguous prior effect blocks. No secret, student data, or broad context in registry.

## Bootstrap

In a fresh Chat with GitHub access, invoke: `PGE resume khoa412729/Fundamentals`. Fetch this file and SOP, discover active goal from verified registry, not from the previous transcript. This does not install automatic activation. If connector is absent or access fails, stop. Fresh-chat continuation was observed and documented in the [receipt](cross-chat-receipt.json) with explicit user attestation. The live registry is authoritative for terminal state; the [acceptance record](acceptance-v0.8.0.json) documents gate evidence. A completed goal is not selected again.

