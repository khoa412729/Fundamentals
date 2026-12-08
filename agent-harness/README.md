# Chat-first Agent Harness

Current accepted entry: [Personal AI OS v3.0](personal-os/README.md). Historical v0.7 foundation below.

Accepted within the single-turn POC scope. Independent from ACC Apps Script v0.6.0; no release.json, worker, trigger, scope or deployment change. This is a reusable Chat execution protocol and pure JavaScript decision controller, not a persistent model runtime. Chat supplies cognitive planning, authorized tool adapters, semantic QA and commits. The controller can run in a compatible JavaScript tool environment or Node for pure tests; Chat cannot import arbitrary remote code directly. Read the protocol at the beginning of each relevant goal. A normal chat will not automatically load this folder; explicitly reference it or add the bootstrap instruction to project instructions if desired.

- [ROADMAP.md](ROADMAP.md): version roadmap, proposed acceptance gates and architecture constraints
- [PROTOCOL.md](PROTOCOL.md): execution and safety contract
- [controller.mjs](controller.mjs): deterministic state, dependency selection, QA retries, budget, recovery and termination
- [self-test.mjs](self-test.mjs): run with Node (no dependencies)
- [goal-template.json](goal-template.json): approved objective, scope, budgets, criteria and seed tasks
- [Acceptance evidence](acceptance-v0.7.0.json), [audit report](poc/acc-audit-001/audit-report.md), [terminal checkpoint](poc/acc-audit-001/checkpoint.json), [compact context](poc/acc-audit-001/context.json).

No Work, Codex, AI API, Scheduled Tasks, external server, or automatic chat restart. Within a user-authorized turn, continue through ready tasks while tools and context permit. If waiting externally, stop rather than spin. Persistent checkpoints enable an explicitly initiated later turn to resume; they do not wake the model. Human approval is mandatory for new permissions, material costs, sensitive/destructive actions, or scope expansion. No claim that semantic QA is independent unless an independent check is actually performed.

## Quick start for Chat

> Áp dụng Agent Harness v0.7 trong Fundamentals/agent-harness. Đọc PROTOCOL.md, xác lập mục tiêu và tiêu chí nghiệm thu, tự chọn và thực thi liên tiếp các tác vụ trong một lượt, lưu checkpoint ở các điểm kiểm soát, tự QA và sửa lỗi trong phạm vi được phép. Chỉ dừng khi đạt tiêu chí hoàn thành hoặc gặp trở ngại thực sự; nếu dừng, báo rõ trạng thái và bước tiếp theo.

The POC completed 8 tasks (6 initial + 2 added dynamically), 9 task attempts, 1 deliberate QA failure repaired, 3 verified checkpoint restores, 6/6 final gates, with one user goal turn and zero additional continuation turns. An actual per-batch tool-call limit was encountered and recovered in the same chat turn. The compact serialized state was 4033 characters vs 8008 for full state (49.64% fewer characters; not a measured token saving). No measured matched manual baseline. See acceptance for exact limitations. This prompt invokes a protocol; it does not install a native runtime, create a scheduler or guarantee platform availability.

## v0.8 — Persistent Goal Engine (accepted, limited scope)

[Architecture and bootstrap](persistent-goals/README.md) · [SOP](persistent-goals/SOP.md) · [Live registry](persistent-goals/registry.json). v0.7 remains intact; the new wrapper is a Chat-first durable registry, not a native background agent. Fresh-chat POC verified with explicit user attestation; see [acceptance](persistent-goals/acceptance-v0.8.0.json). Resume with `PGE resume khoa412729/Fundamentals`.

## v0.9 — Multi-Workflow Orchestration

[Operating protocol](orchestration/README.md) · [Live POC](orchestration/poc/receipt.json) · [Acceptance](orchestration/acceptance-v0.9.0.json). Multi-goal priority/dependency scheduling and cooperative serial resource arbitration; no parallel agents or automatic activation.

## v1.0 — Unified Personal Agent Harness

[Operating guide](unified/README.md) · [Two-domain POC](unified/poc-receipt.json) · [Acceptance](unified/acceptance-v1.0.0.json). Unified task bindings and governance over v0.7–v0.9; optional read-only ACC v0.6 observer. Use UPAH for the operational registry; do not bypass its binding checks through direct MWO mutations.

## v1.1 — Workflow Self-evaluation & Improvement

[Operating guide](improvement/README.md) · [Evaluation](improvement/evaluation.json) · [Live bounded replay](improvement/live-replay-receipt.json) · [Acceptance](improvement/acceptance-v1.1.0.json). On-demand evaluator; candidate remains staged pending explicit adoption approval.

## v1.2 — Resource & Token Optimization

[Operating guide](resource/README.md) · [Live matched benchmark](resource/benchmark.json) · [Regression evidence](resource/regression-evidence.json) · [Acceptance](resource/acceptance-v1.2.0.json). Additive opt-in optimizer; no provider token telemetry or automatic policy adoption.


v1.3 Experience Reuse: [acceptance](experience/acceptance-v1.3.0.json). Opt-in, three pinned patterns; trusted adapter required.

## v2.0 — Adaptive Personal AI System

[Operating guide](adaptive/README.md) · [Capability registry](adaptive/capabilities.json) · [Acceptance](adaptive/acceptance-v2.0.0.json). Opt-in bounded read-only POC, three completed goals, no automatic policy adoption. Legacy modules retained.

## v2.1 — Operational Integration

[Bootstrap and operating guide](operational/README.md) · [Operational registry](operational/registry.json) · [Acceptance](operational/acceptance-v2.1.0.json). New supported v2.1 work uses this single ledger. Prior PGE/MWO/UPAH/adaptive histories are preserved; no active-goal migration or automatic policy change.

## v2.2 — Continuous Learning

[Learning guide](learning/README.md) · [Advisory registry](learning/registry.json) · [Acceptance](learning/acceptance-v2.2.0.json). Exact pinned evidence, controlled runtime experiment and review gate; no autonomous learning or policy adoption.

## v2.3 — Autonomous Operations

[Recovery guide](autonomous/README.md) · [Acceptance](autonomous/acceptance-v2.3.0.json). Operational registry revision 22; recover-read extension. No automatic activation.


## v3.0 — Personal AI Operating System

[Unified bootstrap and guide](personal-os/README.md) · [Acceptance](personal-os/acceptance-v3.0.0.json). PASS_LIMITED_SCOPE: 354 inherited checks (four reconstructed), 46 new checks; two actual governed jobs, five source-review domains, two connectors. Registry revision 30. User activation and fresh authority remain required.
