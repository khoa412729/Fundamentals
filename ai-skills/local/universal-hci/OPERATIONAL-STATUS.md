# Zenny and POCO — operational adoption checkpoint

**2026-12-19 peer handoff.** The [current POCO checkpoint](../../../agent-harness/operational/POCO-PRE-UXUI.md#current-state) records installed 5.2.11-poco/130, native and Debian ADB verification and companion readback. See [peer access](../../../agent-harness/operational/PEER-CODING.md#actual-peer-handoff-on-19-december-2026) for Claude Code on Windows and Debian. Check each route independently. Earlier DroidPilot results below are historical.

**2026-12-17 POCO direction update:** [Pre-UX/UI — Clean Foundation](../../../agent-harness/operational/POCO-PRE-UXUI.md) now governs POCO development. The 2026-12-15 acceptance below remains historical evidence; its POCO maintenance-only disposition is superseded. Zenny's disposition is unchanged.

Date: 2026-12-15 ICT. Owner accepted provisional closure of foundational capability development for both devices and transition to operational use and demand-driven maintenance. Status: OPERATIONAL_LIMITED_SCOPE (both devices). This is historical acceptance evidence, not a live connectivity signal, a new runtime release or an authorization grant.

## Zenny (Windows)

Existing Remote Desktop Commander and Zenny Universal Agent child-session route retained. The prior stopped child session was replaced using the existing lifecycle and Windows login mechanism; 141/141 manifest pins matched. The restored Zalo composer successfully opened My Documents, entered exact text and verified one delivered message, one send call and empty composer. Parent input and foreground remained unchanged during the observed execution; worker returned READY with zero pending/unresolved jobs. Measured composer 4.57 s, child worker 5.98 s, dispatch 6.66 s; complete ChatGPT-to-device wall time for that run unavailable.

Two additional self-chat sends while the owner reported another ChatGPT chat using the main desktop both passed, with exact-message verification, child input witness and zero observed parent cursor, last-input-tick and foreground changes. Dispatch 6.57 s and 7.94 s. Practical background coexistence accepted within tested scope; simultaneous native input overlap was not directly captured. Do not treat main desktop occupancy alone as a reason to stop an authorized independent child task. Do not infer guaranteed isolation for every workload, continuous uptime or permission to operate the main desktop. Existing containment and reconciliation remain applicable.

## POCO (Android)

Existing DroidPilot 2.3.13 and POCO Universal Agent retained. Generic drag/pinch fixture 4/4 PASS; actual Chrome isolated local test: exact address entry, opening the intended page, scrolling down/up (429/399 ms to verified effect), pinch out/in (1.00x -> 2.51x -> 0.97x, 1924/1859 ms to stable verified effect). Six capabilities verified across two successful test runs, not a single uninterrupted 6-step pass. Renderer settling and fresh observation resolved pre-dispatch screen-change rejection; no APK replacement needed. Previous native keyboard and batch capture workflows remain historical accepted scoped capabilities. Shizuku shell connection remains unverified; do not make it a prerequisite for independent DroidPilot routes.

## Operating disposition

- Prefer actual useful tasks over speculative capability development. Reuse accepted routes and existing UHCI advisory skill. Recheck live connection, actual capability and relevant target as required by the task; do not repeat acceptance suites routinely or add a new gate.
- Maintain the current runtime and version tracks. Improve only when actual user needs, regressions or concrete failures justify it. No new engine, registry, scheduler, release bump, permissions or production deployment follows from this checkpoint.
- Zenny residuals: five-second end-to-end target not met, advanced touchpad/gesture coverage, directly observed simultaneous native input and long-duration reliability not fully accepted.
- POCO residuals: Shizuku shell, advanced visual understanding, general IME and gesture coverage, lock-screen/background execution across arbitrary tasks, long-duration reliability not fully accepted.
- Existing authorized work continues; no automatic rearm of closed pilots, no claims about ACC scheduled device routing or current availability. The direct device adapters and ACC integration have distinct evidence.
- Evidence basis: live tool responses and device-local receipts in the 2026-12-15 UHCI acceptance conversations. Only sanitized technical measurements are published here; no message payloads, device identifiers, private paths or raw receipts. This documentation update does not itself rerun tests.

## Discovery

This is the canonical current device adoption checkpoint linked from the portfolio and repository agent context. Read it when resuming relevant device tasks; actual live device state takes precedence. Repository discoverability does not imply every running ChatGPT session has automatically loaded the update.
