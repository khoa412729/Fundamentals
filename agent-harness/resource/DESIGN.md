# v1.2 design — resource optimization

## Components
- Measurement: observed, estimated, unavailable records; nonnegative safe integers; same-unit, same-kind and same-source comparison; zero baseline yields null percentage. UTF-8 content length is measured separately from token estimate.
- Immutable read planner: exact repo/path/ref/blob identity, unique logical IDs, conservative explicit support budget, no mutable reads/writes or cross-batch caching. A duplicate request is coalesced only within one batch.
- Execution observer: per-attempt event, source/content identity, bytes and logical delivery mapping. Fail closed on errors or pin mismatch. Adapter retains raw response only as needed; no raw response in receipt.
- Context packer: task-selected exact fields, full source pin, omitted-field manifest, optional fields admitted within byte budget; required overflow blocks. No claim of semantic equivalence outside the task contract.
- Matched gate: complete ordered logical IDs, source keys and SHA-256 content digests must agree. Metrics retain provenance. No uncontrolled promotion.

## Compatibility and governance
v0.6 ACC remains unchanged; v0.7 controller and v0.8 persistent registry are unchanged; v0.9 orchestration and v1.0 unified routing remain authoritative. v1.1 proposal stays STAGED_NOT_ADOPTED. This is an additive utility, not an automatic middleware installed into Chat or unified engine. The v1.2 development branch checkpoint is separate from the legacy PGE registry to avoid mutating accepted historical state. It is not a PGE-native transition replay; no claim of a v1.2 cross-chat recovery test. Scope: new resource module and navigation only.

## Acceptance gates
1. Provenance and metric types: actual/estimated/unavailable never conflated.
2. Fail-closed optimization: exact pins, no writes/mutable reads, budget including support, errors counted, mismatch rejected.
3. Actual matched GitHub trial and task-specific context projection; equal logical outputs and exact retained values.
4. Regression: v0.7–v1.1 suites and new tests; red-green source identity correction.
5. Documentation, readback and scope-preserving GitHub publication. No measured model tokens, latency or financial savings required to close limited POC; those remain unverified.

Default design decisions: 8-call planning cap inherited as local conservative convention, 4096-byte context trial budget, ceil(bytes/4) illustrative heuristic, direct fast-forward publication if expected main head unchanged. No paid services or new runtime.
