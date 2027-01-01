# Persistent Project Governance — canonical handover

**Coding peers** — [shared instructions](../../AGENTS.md) · [handover and interruption recovery](#5-handover--resume-protocol) · [environment setup](PEER-CODING.md).

**RDC Independence research (updated 27 December 2026):** [Consolidated A–D research and Codex/Claude handoff](RDC-INDEPENDENCE-RESEARCH.md) — existing RDC-compatible backend, self-host transport, Personal MCP and Embedded AI Agent; historical seven-round evidence preserved. POCO Phase 3 accepted on 24 December through Claude Remote Control and GitHub rescue; Codex in Debian completed an Android task with RDC off and resumed the same thread after a later guest boot. Completion of an interrupted model turn remains unverified. [POCO test and recovery record](RDC-INDEPENDENCE-RESEARCH.md#rdc-off-task-and-remote-control-recovery-on-poco) Build 145 verified both local MCP clients, native Claude Bash and a mobile Claude Remote Control round trip through Debian. Offline phase 5 closed. See [current plan](POCO-PRE-UXUI.md#current-state) for owner decisions and [phase 3 result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result) for actual device evidence.

**Latest POCO owner direction (2026-12-28):** [POCO operational checkpoint](POCO-PRE-UXUI.md#current-state) — active development CLOSED, OPERATIONAL / MAINTENANCE. POCO Harness 6.0.3-poco/146 is signed and installed with a matching digest. The prior mobile Claude check belongs to 145. Phases 1–4 are done and phase 5 (offline AI) closed without reaching its goal. Practical use and demand-driven fixes replace the development queue; evidence gaps remain documented, not accepted by implication. The Zenny direction remains unchanged.


**Status:** owner-approved non-disruptive unified organization and practical-adoption direction, 2026-12-11. This document is the single portfolio-level work index, not a runtime registry, live telemetry, new engine, execution grant or release approval. Chat is a replaceable interface. Independent host, worker, bridge and product version tracks remain separate. Repository visibility was public at the review; publish technical metadata only, never private data, credentials, account identifiers, local paths, live ticket contents or raw receipts containing sensitive data.

## Current progress — 25 December 2026, 15:25 ICT

The POCO and Rift Suite rows were read again between 15:10 and 15:25. The Zenny row is from 12:25, and Sandbox was not opened this time. The POCO row retains the 28 December development closure and records the 1 January 2027 maintenance release. Other rows keep their own checkpoint dates.

Replace this table at each portfolio checkpoint instead of adding another; each project's own record holds the detail. Times are Vietnam time (ICT, UTC+7).

| Project | State | Latest verified progress | Next |
| --- | --- | --- | --- |
| [POCO](POCO-PRE-UXUI.md#current-state) | **OPERATIONAL / MAINTENANCE — development CLOSED 28 Dec** | POCO Harness [6.0.3-poco/146](https://github.com/khoa412729/POCO/actions/runs/53099541769) installed, matching signed digest, 228 JVM tests passed, seven readiness checks passed, mobile Claude Remote Control last verified on 145, phases 1–4 DONE, offline phase 5 CLOSED ([handoff](https://github.com/khoa412729/POCO/blob/main/docs/rebirth.md#current-handoff)) | Use for real work; repair actual defects on demand; monitor maintenance evidence in the current plan; no active development phase |
| [Rift Suite](https://github.com/khoa412729/Rift-suite) | ACTIVE since 24 December, one app (B01) | The owner kept only Strategist, which is now the whole product. The new app is one HTML file that works offline, with pages for the draft, the pre-match summary, the build, the plan and updates from patch notes. Main is `48bfbd0` ([PR #12](https://github.com/khoa412729/Rift-suite/pull/12), 15:00 on 25 December), which fits the advice to each match by letting champion abilities interact ([decisions](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md)) | The owner's use of the app and fixes to it, in Rift's own sessions |
| Sandbox | ACTIVE | Private repository; its README and roadmaps hold the status | See that repository |
| Zenny | OPERATIONAL_LIMITED_SCOPE | [Session migration](../personal-os/devices/ZENNY.md#session-startup-and-measurements) on 1 January 2027. Verified 25 parent and 142 child pins. Recheck the child lease before use. | Use native or headless paths where suitable. |

## Cross-track direction — 28 December 2026

On 28 December the owner directed integration of these directions into the roadmap. Usage Economy started with the first audit on 29 December. On 30 December the owner moved it to operational monitoring and started Security & Sovereignty. The [1 January follow-up](SECURITY-SOVEREIGNTY.md#runtime-follow-up) verifies the signed POCO release, a read-only peer handoff and an encrypted source restore.

| Direction | State | Next |
| --- | --- | --- |
| [Usage Economy](../resource/USAGE-ECONOMY.md) | MONITORING — [UE-00–UE-05](../resource/USAGE-ECONOMY.md#master-roadmap--ue-00-to-ue-05) | Use [resource recipes](../resource/README.md) and [Claude Code defaults](../resource/USAGE-ECONOMY.md#claude-code-startup). Keep [UE-06 attribution](../resource/README.md#ue-06-attribution) on demand. [Quota continuation](../resource/USAGE-ECONOMY.md#natural-usage-limits-and-continuation) verified for a manual restart. Follow the [handoff](../resource/USAGE-ECONOMY.md#handoff) for default compaction and attribution. [Claude measurements](../resource/USAGE-ECONOMY.md#claude-code-measurements-31-december-2026-ict) recorded on 31 December. |
| [Security & Sovereignty](SECURITY-SOVEREIGNTY.md) | SS-00–06 retained · SS-07–27 scoped delivery · SS-28–60 PARTIAL | [Runtime checks and recovery](SECURITY-SOVEREIGNTY.md#runtime-follow-up) · [Scope and gaps](SECURITY-SOVEREIGNTY.md#ecosystem-evidence) · [Earlier evidence](SECURITY-SOVEREIGNTY.md#delivery-evidence). SS-20 remains a draft. |
| [Zenny Harness](../personal-os/devices/ZENNY.md) | ACTIVE | [0.27.0 installed, scoped clients and archived history](../personal-os/devices/ZENNY.md#installed-0270). [Art Studio](../personal-os/devices/zenny/ART-STUDIO.md). [Acceptance scope](../personal-os/devices/ZENNY.md#current-acceptance-scope) and [local test results](../personal-os/devices/ZENNY.md#local-test-results). [0.25.1 session checks](../personal-os/devices/ZENNY.md#session-startup-and-measurements), [0.24.1 report and worker checks](../personal-os/devices/ZENNY.md#worker-and-report-reliability), [child display and input](../personal-os/devices/ZENNY.md#child-session-display-and-input) and [0.23.0 recovery](../personal-os/devices/ZENNY.md#0230-continuity-checks). [Scoped copy verified with Codex and Claude Code](../personal-os/devices/ZENNY.md#verified-client-handoff-on-0251). [Build and run](../personal-os/devices/zenny/README.md). Verified worker status, two-way report transfer and report recovery after a Windows restart. Production acceptance remains partial. [Pinned review](../personal-os/devices/zenny/RESEARCH.md). |
| Public Internet Agent | LONG-TERM — concept | Examine a deliberately scoped public-facing execution context, separated from private data and device authority; no deployment in this work. |

Usage Economy builds on the [v1.2 acceptance](../resource/acceptance-v1.2.0.json) and the 27 December context-re-read observation; provider subscription savings are not yet measured. Cloud inference remains the practical baseline, with execution on the owner's devices. Preserve POCO 6.0 active-development closure, offline phase 5 closure, existing Zenny acceptance evidence. The roadmap directions do not introduce new runtime constraints, permission grants or version releases.

## Device execution — operational adoption checkpoint (2026-12-15)

**Zenny only since 17 December 2026:** POCO follows its [plan](POCO-PRE-UXUI.md#current-state), and the DroidPilot app named here has been replaced by POCO (renamed POCO Harness in 6.0).

Zenny and POCO: **OPERATIONAL_LIMITED_SCOPE**. Routing lives in AGENTS.md and [device references](../personal-os/devices/INTEGRATION.md). Owner provisionally closed foundational capability development and moved both devices to practical use and demand-driven maintenance. See [canonical device checkpoint](../../agent-harness/personal-os/devices/OPERATIONAL-STATUS.md) for actual live acceptance, evidence boundaries and residuals. Zenny background coexistence and verified Zalo delivery; POCO verified Chrome address/navigation/scroll/pinch plus historical scoped batch workflows. Simultaneous native input overlap and long-duration reliability remain unverified. Preserve existing runtimes and active commitments. No new scheduler, runtime, permissions or release. This is not live telemetry.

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
| Specialized application | Rift Suite | Separate product and domain engine; Core work resumed on 24 December 2026 (owner) |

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

- B02 stays paused; B01 (Rift) resumed on 24 December 2026 at the owner's word and is one offline app since 25 December.
- Introduce practical work via existing authorized capabilities; prioritize a genuinely requested deliverable rather than a speculative infrastructure milestone. No new job or active work cancellation is authorized by this governance edit.
- Preserve historical evidence and reconcile newer receipts before acting. Do not duplicate jobs.

## 2. Unified backlog and latest evidence

### Technical milestone ledger (not a project count)


| ID | Track | State | Next gate / disposition |
| --- | --- | --- | --- |
| G01 | Core | PASS_FRESH_CHAT_READBACK | Independent fresh-chat read of README, ROADMAP and PORTFOLIO on [prior HEAD](https://github.com/khoa412729/Fundamentals/commit/b4f3df57294801be05cf6dd2f8c379fe38e2e3e1) succeeded and live sources reconciled. No claim of automatic memory or background model. |
| B01 | Product | ACTIVE since 2026-12-24 (owner), one app | [Rift Suite](https://github.com/khoa412729/Rift-suite) separate product: one offline champion-select app since 2026-12-25. It is not hosted online, by the owner's decision. |
| B02 | Backlog | PAUSED | Plugin audit; do not remove or add plugins without specific owner approval. |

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
Stop speculative Autonomous CI development; retain merged PRs #3–5, exact-head development gate and verified existing event-driven CI (run 48995981073). Prioritize real bounded execution, fewer additional user turns, actual receipts and continuation through existing Zenny and POCO interfaces. Do not reopen the finite CI pilot or create another scheduler, worker, registry, or paid model API. Existing Android and Zalo finite grants remain closed; no implicit rearm.
