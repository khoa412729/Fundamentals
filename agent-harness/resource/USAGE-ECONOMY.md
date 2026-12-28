# Usage Economy — operational preparation

**Owner direction:** 28 December 2026 ICT. **State: PREPARED for baseline survey and matched trials; no production changes or new release.** This is the next cross-track focus in the [integrated roadmap](../../ROADMAP.md#cross-track-direction--28-december-2026) and [portfolio](../operational/PORTFOLIO.md#cross-track-direction--28-december-2026). Continue the accepted v1.2 resource optimization work instead of restarting it or creating a new engine.

## Objective

Increase useful, verified completed work per existing AI subscription allowance, with comparable quality and actual outcomes. Reduce model/context waste, unnecessary calls, long-session rereads, redundant work and repeated handovers. Preserve completion-driven execution, required security, real task verification, the owner's choice of model/effort and manual peer switching. Efficiency is not a reason to truncate work, refuse tasks or add fixed limits.

Current baseline: Personal AI OS v3.2; POCO Harness 6.0 build 143, hosted inference with native/device execution and existing Debian fallback; Zenny Universal Agent. POCO development and its offline phase 5 are closed, ACC/OCI retired. No dependency on local inference, additional paid APIs, new infrastructure or new product versions.

## Existing evidence

| Source | Observed | Interpretation |
|---|---|---|
| [v1.2 matched benchmark](benchmark.json), 8 Dec | 3 to 2 scoped adapter read calls (33.3% fewer); 9,698 to 6,131 returned UTF-8 content bytes (36.8% fewer); 2,967 to 878 exact-field context-envelope bytes (70.4% fewer); same three logical outputs | One intentionally duplicated immutable read; support/setup excluded from the compared read counts (three shared setup reads, eight actual batch calls). No provider token, latency, cost or subscription-usage saving established. |
| [v1.2 acceptance](acceptance-v1.2.0.json) | 224 passing checks, including 29 new checks; exact source matching and field retention in the POC | Accepted limited scope, opt-in, not production middleware or broad quality benchmark. |
| [Usage economy, AGENTS.md](../../AGENTS.md#usage-economy-owner-27-december-2026), 27 Dec | Reported about 97% of Claude Code usage in POCO Debian was context rereads; one three-day cloud session about 340k tokens per call | Historical reported observation; raw figures not independently rechecked for this preparation. Do not infer percentage of subscription quota saved, or generalize to every provider/client. |

Reuse [engine.mjs](engine.mjs): metric provenance/comparison, exact immutable read identity and coalescing, matched outputs, and exact-field projection. Its eight-call cap and the 4,096-byte benchmark envelope are historical local POC values, not global provider limits or new operational policies. If an expanded implementation needs this utility, adapt the relevant code to the real task rather than inheriting arbitrary fixture constraints. Do not coalesce mutable state reads or repeat uncertain side effects. Retain source identity, required context and real verification.

## Baseline survey (next work)

Use existing legitimate telemetry and receipts, preferably from already completed work. Read only usage metadata needed for the measurement; do not publish prompts, private task payloads, raw session files, local paths, account identifiers, credentials or authentication tokens.

| Surface | Look for |
|---|---|
| ChatGPT and Codex | Existing account allowance/reset information exposed to the user; Codex session/CLI/App Server usage metadata when available, model/effort and actual execution receipts. Distinguish shared allowance from provider-reported input/output/cached token counters. |
| Claude Code (cloud/remote, POCO Debian and native where available) | Existing local session usage metadata or supported account usage readout; input, cache-read/create, output, repeated context and session length as exposed. Record whether metrics cover the same subscription window and distinguish tool calls from model requests. Do not consume inference quota merely to retrieve telemetry. |
| POCO / Zenny / GitHub / connectors | Existing command/job/test/CI and handover receipts; tool calls, output size, waits/polling, retries and task completion. Device commands and CI are not equivalent to a model request. |

Where an account meter or provider token field is unavailable, report unknown rather than infer it from bytes, requests, or another provider. Record the meter's units and observation window; total token counters, cache activity, subscription allowance and money are separate measures. Avoid comparing allowance deltas across overlapping unrelated sessions unless attribution is known.

## Work packages

1. **Baseline and attribution.** Select representative recent real tasks (e.g. repository update, device task, document/workflow delivery), inventory available metrics and quantify where context, calls, waits, rework and handover overhead occur. Reuse existing records; document access/measurement gaps. No new monitoring service.
2. **Apply already approved working habits.** Batch related operations, return targeted outputs instead of whole repeated files, reuse exact-source results and durable handoffs, run long device jobs/tests/builds in existing background jobs and read final results, stop PR subscriptions after their purpose and use appropriate existing CI. Finish the current work before handing off; when a new piece starts, begin with the concise canonical handoff instead of replaying an entire long transcript. Retain user-chosen model, effort and authorized functionality.
3. **Matched comparisons.** Select comparable goals, inputs, model/effort and relevant scopes; compare existing/default route with a focused/batched route, using actual tasks or safe deterministic read-only repetitions. Do not duplicate real writes or external side effects to create a control. Include setup, support calls, retries, verification, and all observable overhead. Assess completed output equivalence and any user correction or degradation, not merely smaller context.
4. **Consolidate evidence and adopt useful changes.** Keep the smallest reusable changes in existing skills, handover, resource utilities or client workflows as appropriate. Update the existing project record and instructions only where the evidence supports a beneficial change. No new independent runtime, scheduler, quota manager, policy engine, blanket prompt truncation, automatic model/account switching or automatic enforcement of POC budgets. Do not claim overall quota savings unless measured.

These packages are a practical investigation sequence, not admission gates, compulsory per-task audits, or new limits. Use existing capability and data sources and continue independent feasible work when a metric is unavailable.

## Measurement for the comparison

| Metric | Evidence / interpretation |
|---|---|
| Useful outcomes | Same requested result and relevant correctness/effect verification; count completed results, failures and rework. |
| Provider model usage | Model/effort, actual input/output/cached tokens and model requests where exposed. Label scope, session and source; avoid double-counting cache and total fields. |
| Subscription allowance | Meter before/after and measurement window if available, attributed only when defensible. Distinguish actual usage from remaining allowance and time-window resets. |
| Execution overhead | Actual tool calls including support/failed calls, returned UTF-8 bytes, waits/polls, wall time and retries where recorded; not equivalent to provider tokens. |
| Quality and friction | Verified correctness, user corrections/intervention and actual completion. Do not treat reduced effort alone as success. |

Record comparable baseline/candidate values, change and evidence provenance; unavailable stays unknown, estimates stay labeled. Compare absolute and relative results only within the same units and context. The target is improvement in completed work and resource efficiency, not an invented percentage or fixed threshold.

## Handoff

Preparation complete when this document and roadmap links are recorded on main. Next execution: survey actual accessible usage/receipt metadata and establish a starting baseline, then perform the matched comparisons as warranted. No new live workload experiment, device change, release, quota change or measured savings is claimed in this preparation.
