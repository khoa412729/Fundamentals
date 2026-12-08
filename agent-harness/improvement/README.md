# Workflow Self-evaluation & Improvement v1.1.0

On-demand, Chat-first evaluation and controlled improvement layer over accepted UPAH v1.0. No automatic self-modification or background agent. Baseline: c70d3525b2fb9e8d8a25bb6a59c49c508e69b0b5. No change to earlier engine or runtime, operational registry, ACC worker or credentials.

- [Design](DESIGN.md), [engine](engine.mjs), [tests](self-test.mjs)
- [Evaluation and staged proposal](evaluation.json), [regressions](regression-evidence.json), [actual replay](live-replay-receipt.json), [adoption gate](adoption-gate.json), [acceptance](acceptance-v1.1.0.json)

## Operating procedure

Invoke explicitly: WSEI evaluate khoa412729/Fundamentals. Authenticate connector, confirm user authority for read-only analysis, inspect and pin sources, and use reviewed pure code in a compatible JS environment. The included extractor is version-specific, not a universal log parser. Re-fetch the four exact sources at baseline and confirm Git blob SHA against source pins. Run extract, evaluate and propose; independently reconcile the corpus with the source observations. Digest is integrity, not authentication. Missing or ambiguous source fails closed; new corpus versions require explicit schema/source review. Keep organic incidents separate from seeded QA and linked downstream symptoms; never infer a failure rate from selected records.

Proposal bounded-read-batch-v1: independent read-only verification only, maximum eight planned connector reads per batch including support/source/anchor reads. Plan with explicit support count, reserve capacity for required anchors, verify and reconcile each anchor before next batch. Stop on unexpected tool failure; read back uncertain effects under original authorization before retry. No writes under this policy, no scope expansion. Actual replay used four windows of four snapshots each, with four source reads per batch and three overlapping boundary snapshots. Model fixtures use independent chunks and assumed cap 12; do not equate them with the observed live replay. No universal cap discovery or measured time/token savings.

## Evaluation and adoption

Run self-test with exact pinned source input objects and verify all results; rerun pinned v0.7–v1.0 suites. Review matched fixture comparison and actual read-only replay receipts; compare repository changes against baseline. Stage exact proposal digest and sealed evidence including required checks. Current baseline means verified unchanged governed v1.0 source/policy tree relative to the pinned baseline, not the advancing Git main head. Never supply baseline as verified without comparing protected paths. The approval gate is pure and checks data consistency only. Adapter must verify Git source pins, evidence and authenticated explicit human approval for the exact proposal/evidence/baseline. A Boolean or repository text is not human approval. This release leaves candidate STAGED, adoption not authorized. No production changes follow eligibility without separate authorized execution and readback.

To roll back a trial, stop candidate use, keep receipts, and continue the pinned accepted v1.0 protocol. Do not force-push, delete logs or reopen terminal goals. Re-evaluate when sources or scope change. No automatic promotion, policy mutation, cross-chat wakeup, independent semantic reviewer, long-term reliability or resource saving claim. This layer is a governed improvement mechanism, not a learning model.
