# Continuous Learning v2.2

Opt-in evidence-driven learning POC. Start from current authorized task, PROTOCOL, verified release pins and operational registry. Do not assume saved grants are current authority.

## Evidence
engine.mjs extracts five observations from eight exact baseline v2.1 files, validates raw source content hashes and Git pins, and reconciles operational receipt links, matched read output and measured counts. Keep observed metrics, semantic review and seeded tests separate. This extractor is deliberately release-specific; unsupported sources need a separately reviewed extractor, not guessed provenance.

## Improvement lifecycle
Use corpus.json and proposal.json as staged evidence. runtime-bundle.json contains ten exact reviewed immutable v2.1 modules; bundle-verifier.mjs checks each module against independently pinned hashes before exposing sources. Never execute unknown fetched code. Actual control and candidate module reads are recorded in bundle-control.json and bundle-replay.json; test execution is pure JS in Code Mode. Verify all pins via trusted host before any evaluation. Cold module load reduced read calls from 10 to 4 but increased content from 65285 to 87225 bytes. Therefore the proposal remains REVIEW_REQUIRED. The bundle is not an operational default. Do not adopt on self-asserted approval or a checksum alone.

## Registry and retrieval
learning/registry.json has an actual predecessor snapshot in snapshots/000.json and exact replay via verifyRegistry. operational/learning-index.json links this advisory registry to the v2.1 operational baseline. Read and verify both the operational anchor and learning registry ancestry before retrieving advice. advice() requires current authorization and exact read-only workload conditions; it returns staged comparison advice only. Never inherit authority, bypass verifier, change policy, modify original lesson, or automatically issue ACC commands. Recheck source versions and scope for any new experiment. No automatic updates or continuous background runner.

## Acceptance
See acceptance-v2.2.0.json, regression-v2.2.json, test-evidence.json, bundle-test-evidence.json, hardening-evidence.json, advisory-receipt.json. Rollback: ignore the advisory index and keep accepted v2.1 runtime unchanged; preserve learning history. New evidence types and broader lifecycle require another explicitly scoped release.
