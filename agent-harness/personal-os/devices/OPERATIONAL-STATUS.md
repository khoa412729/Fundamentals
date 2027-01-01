# Zenny and POCO — operational adoption checkpoint

**POCO is no longer tracked here.** Its [plan](../../../agent-harness/operational/POCO-PRE-UXUI.md#current-state) has the installed version and what comes next. The POCO results below are from DroidPilot, the app that AI Connector replaced, and are kept as history. For ways into both devices see [peer access](../../../agent-harness/operational/PEER-CODING.md#actual-peer-handoff-on-19-december-2026).

**[Zenny Harness 1.5.0](ZENNY.md#operational-baseline) · OPERATIONAL / MAINTENANCE** · 2 January 2027 ICT. The owner closed foundational development. Retain 1.4.1 and 1.4.0 and its matching Krita plugin for rollback, preserve 1.2.0 and 1.1.2 and keep 1.0.0 and 0.27.0 for rollback. See the [workspace checks](zenny/WORKSPACE.md). Preserve the dedicated worker queue and archived history. [Art Studio](zenny/ART-STUDIO.md) supports verified local exports. MS Paint input and current child graphics remain unverified. See the [production checkpoint](ZENNY.md#art-studio-150--release-work).

**Zenny:** [Current acceptance scope](ZENNY.md#current-acceptance-scope) and [local test results](ZENNY.md#local-test-results). [Session migration](ZENNY.md#session-startup-and-measurements) verified 25 parent and 142 child files and a fresh child sign-in. Retain older packages for jobs bound to them. Paired report transfer recovered a lost acknowledgement. The child viewer was verified at 2304 × 1440. Native input, visual checks and all 13 Notepad and Explorer steps passed. Recheck the time-limited session before reuse. Report recovery and the deployment audit passed after a Windows restart. All 21 staging batches passed, six with concurrent input activity. Earlier acceptance below is historical.

Date: 2026-12-15 ICT. Owner accepted provisional closure of foundational capability development for both devices and transition to operational use and demand-driven maintenance. Status: OPERATIONAL_LIMITED_SCOPE (both devices). This is historical acceptance evidence, not a live connectivity signal, a new runtime release or an authorization grant.

## Zenny (Windows)

Existing Remote Desktop Commander and Zenny Universal Agent child-session route retained. The prior stopped child session was replaced using the existing lifecycle and Windows login mechanism; 141/141 manifest pins matched. The restored Zalo composer successfully opened My Documents, entered exact text and verified one delivered message, one send call and empty composer. Parent input and foreground remained unchanged during the observed execution; worker returned READY with zero pending/unresolved jobs. Measured composer 4.57 s, child worker 5.98 s, dispatch 6.66 s; complete ChatGPT-to-device wall time for that run unavailable.

Two additional self-chat sends while the owner reported another ChatGPT chat using the main desktop both passed, with exact-message verification, child input witness and zero observed parent cursor, last-input-tick and foreground changes. Dispatch 6.57 s and 7.94 s. Practical background coexistence accepted within tested scope; simultaneous native input overlap was not directly captured. Do not treat main desktop occupancy alone as a reason to stop an authorized independent child task. Do not infer guaranteed isolation for every workload, continuous uptime or permission to operate the main desktop. Existing containment and reconciliation remain applicable.

## POCO (Android)

Existing DroidPilot 2.3.13 and POCO Universal Agent retained. Generic drag/pinch fixture 4/4 PASS; actual Chrome isolated local test: exact address entry, opening the intended page, scrolling down/up (429/399 ms to verified effect), pinch out/in (1.00x -> 2.51x -> 0.97x, 1924/1859 ms to stable verified effect). Six capabilities verified across two successful test runs, not a single uninterrupted 6-step pass. Renderer settling and fresh observation resolved pre-dispatch screen-change rejection; no APK replacement needed. Previous native keyboard and batch capture workflows remain historical accepted scoped capabilities. Shizuku shell connection remains unverified; do not make it a prerequisite for independent DroidPilot routes.

## Operating disposition

- Prefer actual useful tasks over speculative capability development. Reuse accepted routes and existing UHCI advisory skill. Recheck live connection, actual capability and relevant target as required by the task; do not repeat acceptance suites routinely or add a new gate.
- Maintain the current runtime and version tracks. Improve only when actual user needs, regressions or concrete failures justify it. No new engine, registry, scheduler, release bump, permissions or production deployment follows from this checkpoint.
- Zenny still needs evidence for advanced gestures, simultaneous native input and sustained reliability. Use the [current acceptance scope](ZENNY.md#current-acceptance-scope) when reviewing older measurements.
- POCO residuals: Shizuku shell, advanced visual understanding, general IME and gesture coverage, lock-screen/background execution across arbitrary tasks, long-duration reliability not fully accepted.
- Existing authorized work continues; no automatic rearm of closed pilots, no claims about current availability.
- Evidence basis: live tool responses and device-local receipts in the 2026-12-15 UHCI acceptance conversations. Only sanitized technical measurements are published here; no message payloads, device identifiers, private paths or raw receipts. This documentation update does not itself rerun tests.

## Discovery

This is the canonical current device adoption checkpoint linked from the portfolio and repository agent context. Read it when resuming relevant device tasks; actual live device state takes precedence. Repository discoverability does not imply every running ChatGPT session has automatically loaded the update.
