# Chat-first Agent Harness v0.7.0

Candidate. Independent from ACC Apps Script v0.6.0; no release.json, worker, trigger, scope or deployment change. This is a reusable Chat execution protocol and pure JavaScript decision controller, not a persistent model runtime. Chat supplies cognitive planning, authorized tool adapters, semantic QA and commits. The controller can run in a compatible JavaScript tool environment or Node for pure tests; Chat cannot import arbitrary remote code directly. Read the protocol at the beginning of each relevant goal. A normal chat will not automatically load this folder; explicitly reference it or add the bootstrap instruction to project instructions if desired.

- [PROTOCOL.md](PROTOCOL.md): execution and safety contract
- [controller.mjs](controller.mjs): deterministic state, dependency selection, QA retries, budget, recovery and termination
- [self-test.mjs](self-test.mjs): run with Node (no dependencies)
- [goal-template.json](goal-template.json): approved objective, scope, budgets, criteria and seed tasks
- POC evidence will be stored under poc/ after verified execution.

No Work, Codex, AI API, Scheduled Tasks, external server, or automatic chat restart. Within a user-authorized turn, continue through ready tasks while tools and context permit. If waiting externally, stop rather than spin. Persistent checkpoints enable an explicitly initiated later turn to resume; they do not wake the model. Human approval is mandatory for new permissions, material costs, sensitive/destructive actions, or scope expansion. No claim that semantic QA is independent unless an independent check is actually performed.
