# Persistent Project Governance — canonical handover

**Coding peers** — [shared instructions](../../AGENTS.md) · [handover and interruption recovery](#5-handover--resume-protocol) · [environment setup](PEER-CODING.md).

## Current progress

1 January 2027 ICT (UTC+7). Replace rows in place. This index links to each source of truth. Check the actual device, branch and receipts before acting. A roadmap or past acceptance grants no permission.

| Project | State | Verified evidence | Next |
| --- | --- | --- | --- |
| [Personal AI OS](../production/README.md) | OPERATIONAL · v3.2 limited scope | Three production paths. [P0 architecture and continuity](../resource/USAGE-ECONOMY.md#startup-and-continuity) records the routing repair, device checks and measurements. | Use [§5](#5-handover--resume-protocol) for transitions. Monitor ordinary interruptions. |
| [POCO](POCO-PRE-UXUI.md#current-state) | OPERATIONAL / MAINTENANCE | Android reported [POCO Harness 6.0.3-poco/146](https://github.com/khoa412729/POCO/pull/118) and seven ready components. Mobile Claude acceptance remains on 145. | Maintain on demand. Phases 1–4 complete, offline phase 5 closed. |
| [Zenny](../personal-os/devices/ZENNY.md#operational-baseline) | OPERATIONAL / MAINTENANCE | Both shortcuts and the CLI reported Zenny Harness 1.3.0 at 17:35 ICT during [release work](../personal-os/devices/zenny/ART-STUDIO.md). Child readiness was BLOCKED. | Check the deployment session’s latest receipt and current child status. Leave installation with that session. |
| [Rift Suite](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md) | ACTIVE | One offline champion-select app, [Rift Strat Ω](https://github.com/khoa412729/Rift-suite#readme). | Continue in its product repository. |
| [Sandbox](https://github.com/khoa412729/Sandbox) | ACTIVE | Private experiments and their roadmaps stay there. | Use the applicable project record there. |

## Cross-track direction — 28 December 2026

On 28 December the owner directed integration of these directions into the roadmap. Usage Economy started with the first audit on 29 December. On 30 December the owner moved it to operational monitoring and started Security & Sovereignty. The [1 January follow-up](SECURITY-SOVEREIGNTY.md#runtime-follow-up) verifies the signed POCO release, a read-only peer handoff and an encrypted source restore.

| Direction | State | Next |
| --- | --- | --- |
| [Usage Economy](../resource/USAGE-ECONOMY.md) | MONITORING — [UE-00–UE-05](../resource/USAGE-ECONOMY.md#master-roadmap--ue-00-to-ue-05) | Use [resource recipes](../resource/README.md) and [Claude Code defaults](../resource/USAGE-ECONOMY.md#claude-code-startup). Keep [UE-06 attribution](../resource/README.md#ue-06-attribution) on demand. [Quota continuation](../resource/USAGE-ECONOMY.md#natural-usage-limits-and-continuation) verified for a manual restart. Follow the [handoff](../resource/USAGE-ECONOMY.md#handoff) for default compaction and attribution. [Claude measurements](../resource/USAGE-ECONOMY.md#claude-code-measurements-31-december-2026-ict) recorded on 31 December. |
| [Security & Sovereignty](SECURITY-SOVEREIGNTY.md) | **MAINTENANCE** · active implementation closed 1 January 2027 | [Decision and scope](SECURITY-SOVEREIGNTY.md#maintenance-decision) · [SS-00–06 retained and SS-07–27 scoped delivery](SECURITY-SOVEREIGNTY.md#delivery-roadmap) · [SS-28–60 partial coverage](SECURITY-SOVEREIGNTY.md#ecosystem-evidence). |
| Public Internet Agent | DEFERRED · concept | No deployment or public posting authorized. |

Use [device references](../personal-os/devices/INTEGRATION.md) for interactions. [Transport research](RDC-INDEPENDENCE-RESEARCH.md) and [architecture survey](ARCHITECTURE-REASSESSMENT.md) are dated evidence, available on demand.

## Owner-directed constraint ownership — 2026-12-13

**Prior owner agreement:** Do not deploy any new discretionary refusal, block, pause, quota, narrowing of supported functionality or extra confirmation rule without the owner's prior explicit agreement. Report proposals rather than enforce them by default. This is development governance, not an additional runtime admission gate. Preserve mandatory platform/account/OS permissions, target identity, privacy, durable receipts, no uncertain replay, explicit freezes and finite grants.

The owner determines discretionary operating limits, resource budgets, task scope and whether a capability is needed. Assistants must not invent permanent restrictions, prohibitions, quotas, extra approval layers, or new engines merely to complete a test or a task. Existing user-authorized scope is sufficient for its ordinary constituent actions; do not repeatedly request the same authorization. Distinguish a technical inability, an actual security boundary, a verified execution risk, and an owner-selected limit in every blocker report. Prefer configurable budgets and supported recovery over fixture-specific hard ceilings. Report any new material limitation and its evidence to the owner instead of silently making it a standing policy.

This direction does not grant access beyond actual OS, account, connector or service permissions; does not authorize bypassing security, uncertain replay, unverified external effects, or automatic reactivation of an explicitly frozen or expired commitment. Preserve original evidence and actual release admission requirements; a proposal is not a deployed capability. Do not introduce a second scheduler, runtime, registry or speculative project to implement this direction.

## 1. Unified operating model — practical adoption

**Mission:** turn natural-language goals into verified, useful completed work with minimal owner intervention, minimal incremental cost, and durable handover. Technical development is a means, not the outcome. ChatGPT is the primary interaction surface; Fundamentals is the governance/source-of-truth hub and Personal AI OS is the cognitive/planning layer. No claim of arbitrary unattended model execution.

| Role | Existing component | Responsibility / boundary |
| --- | --- | --- |
| Interface | ChatGPT | Goal intake, clarification only when essential, planning and result delivery |
| Coordination | Fundamentals / Personal AI OS | One portfolio, contextual planning, reusable workflows and evidence; no new engine |
| Execution | Zenny / POCO | Authorized local execution on the owner's devices; no independent cloud capacity |
| Services | GitHub Actions / connected plugins | Existing schedules, CI and domain-specific tool operations, subject to their own capabilities |
| Specialized application | Rift Suite | Separate product and domain engine; one offline app |

### Planning priorities

| Priority | Planning share | Definition |
| --- | --- | --- |
| Practical adoption | 70% | Useful deliverables, real workflow use, and verified owner value |
| Reliability and completion | 20% | Finish every already-approved active commitment, remove actual blockers, maintain runtime and evidence |
| New development | 10% | Only demonstrated needs with separate appropriate authorization |

These are directional planning shares, not measured allocation, new quotas, budget, scheduling instructions or permission changes. Existing in-flight work, finite schedules, dependencies, scope and acceptance criteria are grandfathered: no cancellation, suspension, reprioritization that strands active work, forced migration, reset, automatic rearm or reduced runtime resources. Use the former Core/Infrastructure/Integration 50/30/20 division only as historical planning context; retain track names and IDs for continuity. The owner determines the number of concurrent development tracks and implementation focuses; the former three-track and one-focus limits are historical planning suggestions, not mandatory caps. No new technical version solely for governance.

### One intake and delivery loop

Goal -> identify the useful deliverable and success criteria -> check current scope and dependencies -> reuse the least-complex authorized execution path -> verify real evidence and reconcile effects -> deliver the result and record only necessary handover information. Use existing registry protocol for actual supported operational jobs; this portfolio is the sole cross-project planning index, not a second operational queue. New chat and status-only requests do not trigger execution. Never convert a technical prerequisite into an independent expansion project without a demonstrated need.

### Adoption scorecard (definitions, not measured results)

| Metric | Measurement |
| --- | --- |
| Completed useful work | Count accepted, usable deliverables against real requested outcomes; exclude fixtures and technical tests alone |
| Net owner time saved | Comparable manual baseline minus actual owner interaction/review time; report unknown until measured |
| Owner interventions | Count required approvals, corrections and manual continuation prompts per outcome; distinguish necessary approvals from avoidable friction |
| Incremental operating cost | Actual additional charges when verified; unknown is not zero; no new paid service authorization |
| Unattended completion | Count eligible scheduled jobs with matching terminal receipts without owner intervention; do not extrapolate pilots to continuous autonomy |

No synthetic baseline, invented metrics or extra scheduler. Record measurements only when actual work provides evidence; use current tools, receipts and routine reviews rather than a new dashboard project.

### Non-disruptive work routing

- Product repositories own their implementation and release decisions.
- Introduce practical work via existing authorized capabilities; prioritize a genuinely requested deliverable rather than a speculative infrastructure milestone. No new job or active work cancellation is authorized by this governance edit.
- Preserve historical evidence and reconcile newer receipts before acting. Do not duplicate jobs.

## 2. Unified backlog and latest evidence

### Technical milestone ledger (not a project count)


| ID | Track | State | Next gate / disposition |
| --- | --- | --- | --- |
| G01 | Core | PASS_FRESH_CHAT_READBACK | Independent fresh-chat read of README, ROADMAP and PORTFOLIO on [prior HEAD](https://github.com/khoa412729/Fundamentals/commit/b4f3df57294801be05cf6dd2f8c379fe38e2e3e1) succeeded and live sources reconciled. No claim of automatic memory or background model. |
| B01 | Product | ACTIVE since 2026-12-24 (owner), one app | [Rift Suite](https://github.com/khoa412729/Rift-suite) separate product: one offline champion-select app since 2026-12-25. It is not hosted online, by the owner's decision. |
| B02 | Backlog | DEFERRED | Plugin audit; do not remove or add plugins without specific owner approval. |

## 3. Existing sources of truth (link, do not copy)

- [Integrated roadmap](../../ROADMAP.md), [Personal AI OS roadmap](../ROADMAP.md): historical milestone detail. This index supersedes their old next-step ordering, not their historical acceptance.
- [Operational ledger](registry.json) and [protocol](README.md): revision 34 at checkpoint; preserve snapshot chain; never reset, insert fake jobs or mutate to record portfolio planning.
- [Personal AI OS v3.2 acceptance](../production/acceptance-v3.2.0.json): bounded host acceptance, not ongoing autonomous development.
- Live ChatGPT task status must be read from the existing task service. No private task IDs or prompt contents published here.

## 4. Decision log and authorization boundaries

2026-12-11: owner agreed to a 50/30/20 organization, shared backlog/acceptance and maintenance/backlog separation; authorized persistence of project governance independent of chat. Preserve all historical acceptance records. Start with completion of existing work, no speculative new engine. Owner consent to organize or resume is not blanket approval to write code, extend schedules, issue new credentials, change IAM/OAuth, access private data, spend money or provision resources. Since 27 December 2026 agents merge, install and release their own finished work without asking ([Execution](../../AGENTS.md#execution)). Read current explicit scope and existing restrictions before any effect. Stop on uncertainty, reconcile actual effects and respect explicit scope limits. No background execution claim without a real supported scheduler and observed receipt.

## 5. Handover / resume protocol

Codex and Claude Code take turns at the owner's direction. Start at current [AGENTS.md](../../AGENTS.md). See [client and workspace procedures](PEER-CODING.md). Resume the assigned outcome without relying on a final message from the previous peer.

1. **Recover intent.** Use the latest owner direction and current project record. Exclude superseded work from default handoffs. Use the POCO plan for Android and the product repository for Rift.
2. **Reconstruct state.** Check actual checkout, branch, HEAD, upstream, worktrees, staged, unstaged and untracked files, unfinished Git operations and processes. Compare remote refs, open PRs and exact workflow runs with runtime, artifact and receipt evidence. A new checkout cannot recover unpublished files. Identify what is missing and proceed on independent evidence.
3. **Continue safely.** Reuse completed work. Follow queued/running jobs by ID and attempt. After a lost response, first check whether the intended effect happened, including after failed CI. Resume only remaining work. Preserve uncertain effects for reconciliation while progressing unrelated items. A missing connector limits that route only. Use an existing authorized alternative when available.
4. **Checkpoint continuously.** At meaningful changes, before a long or externally visible operation when practical, on new evidence or blockers and before switching, update the existing task document, PR or checkpoint in scope. Record goal and decisions, repo/ref and last verified SHA, pending local changes by state, test outcomes and limits, run/receipt links, installed or deployed identity, uncertain effects, next concrete action and what to avoid repeating. Link from here for portfolio-level changes. Keep sensitive detail private. Record intent separately from observed success. Write times in Vietnam time (ICT, UTC+7) and name the zone once per record; a quoted log or API stamp may keep its own zone if labelled. If interrupted mid-write, compare the destination and history before retrying. For POCO, record each checkpoint by replacing the Master Plan's [Current state](POCO-PRE-UXUI.md#current-state), about 250 words with one sentence per bullet, or in [handover issue #3](https://github.com/khoa412729/POCO/issues/3). Do not append entries to the plan's Peer resume. Put longer detail in #3, a POCO [audit](https://github.com/khoa412729/POCO/tree/main/docs/audits) or the [history archive](archive/POCO-PRE-UXUI-history.md), and link it from Current state.
5. **Publish and verify.** Where authorized, review scoped diffs, use normal fast-forward pushes from the checked base and confirm remote SHA/content. If the remote advanced, inspect and integrate concurrent work without force or reset. Keep this index documentation-only. The runtime registry and job receipts are for real supported execution. Neither switching clients nor documenting progress dispatches work or grants permission.

## Operational decisions

[Archived decisions and earlier handovers](https://github.com/khoa412729/Fundamentals/blob/a8e930851773ac0743490fd3d6104a7c100e29de/agent-harness/operational/PORTFOLIO.md) · read on demand only.
Use existing event-driven CI and device interfaces. Keep completed pilots and expired grants closed. Preserve the exact-head development gate. No new scheduler, worker, registry or paid model API.
