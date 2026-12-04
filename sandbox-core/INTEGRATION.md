# Integration 1.3
This optional layer wraps the 1.2 kernel; existing campaigns and core.mjs are unchanged. Use integration.mjs for new adapter-managed campaigns. Existing saves without adapter identity need explicit mapping, not automatic conversion. No real campaign was migrated.

## API
- validateAdapter: JSON descriptor with id/version, setting.genre, declared cadence names, resource definitions (unit, initial integer, optional min), allowedOps and bindingOps. No implicit money, AP or combat.
- startCampaign(adapter,{id,player,seed,minute,initialOps}): creates isolated state; choose unique seed and campaign ID. applyCommand validates adapter boundary then calls transactional kernel. It is not an authorization engine; binding classification and domain semantics still require GM.
- makeCheckpoint / loadCheckpoint: self-contained GM-only JSON with full state, adapter, scene references, revision, time, canon flag, deterministic checksum. Checksum is not cryptographic authentication. Keep full packet private; never publish to player-facing chat. Load against expected adapter content/version and campaign ID. No automatic replay or time advance. Store immutable checkpoint alongside source save. Noncanon marker is metadata, not sandbox isolation; use distinct campaign IDs/storage for branches.
- selectContext: read-only bounded selection by scene actors/facts, pending agenda, related records and recent history; explicit focus and due agenda have priority. maxChars is serialized JS string length, not token count; maxRecords caps records. Large records may be skipped, truncated flag means retrieve narrower scope before consequential decisions. GM context includes hidden fields. Player context uses record visibility and a shallow allowlist of primitive display fields; authors must not embed secret information in visible summary/text/name/etc. Player cannot request another viewer. This is spoiler hygiene, not a security boundary. No automatic search of external storage.
- historyDigest: derived chronological excerpts, with limits, no pruning. Existing summary strings only; no AI-generated canon. Ledger, applied, rolls, history remain intact. Physical compaction deferred until replay and archive protocol proven.
- fixtures.mjs: three synthetic adapters, institutional management, esports and personal exploration. These are technical examples, not full game rules or actual saves.

## Run
node sandbox-core/benchmark.mjs
node sandbox-core/reliability.test.mjs
node sandbox-core/integration.test.mjs

The v1.3 evaluation executed fetched source and candidate modules in V8 with import/export wiring and an assertion shim; not Node CLI or CI. 18 regression + 18 reliability + 28 integration groups passed. 200 transactions do not equal 200 chat turns. Golden scenarios and subjective experience remain untested. Context selection does not itself run a GM or AI.
