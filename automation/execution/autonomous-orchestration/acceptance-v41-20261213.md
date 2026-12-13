# V4.1 live acceptance — 2026-12-13

Verdict: PASS_LIMITED_SCOPE — event-triggered multi-system read-only review, one callback. Not multi-event durable orchestration or general-purpose execution.
Workflow ACC-V4-20261213-02, event E1. Source baseline bb48fc3416c3be1cdaefe9d6ab808c873331741a. Automation 006fc3cc-e8e0-8323-a47b-e9367c3d6aac started 08:24:36.286772Z and completed 08:26:50.870488Z (134.583716 seconds). Automation history reports six of six observations successful and verified actual closed event identity. Interactive readback confirms PR #10 open, draft, unmerged, correct head and base, exact V4 marker. ACK inbox row 10 independently read back exactly once: ACC-V4-20261213-02 | ACC-V4-20261213-02-E1 | 1 | ACC-V4-20261213-02-REVIEW | ACCEPT | FINISH | empty | ORCH-V4-REVIEW. V4.1 automation paused and independently read back paused after completion. No further event triggered.

## Callback-reported observations
- ACC_HEALTH: v1.1.6, exception NONE, heartbeat 08:23:19.328Z; also confirmed by interactive Health read.
- GITHUB_RELEASE: version 1.1.6, revision 20, source blob 935105b2281f70a78f95c92e52a5a77f54e4fac8 matches actual main source per callback and prior V4 readback.
- ACC_MONITOR: VERIFIED fund run 49074859566 at 08:03:14.765Z and Rift run 47981330534 at 08:03:16.446Z; completed/success/main per ledger, not direct Actions verification.
- Zenny: exact authorized online device, read-only marker ACC-V41-ZENNY-READONLY, Win32NT, process completed per callback.
- POCO: exact authorized online device, read-only marker ACC-V41-POCO-READONLY, Linux, process completed per callback.
- PERSONAL_OS_SOURCE: compat.mjs blob b3a47d1b2f731fa02730c12d84e3a31288f03dfb and 1.1.6 mapping matched, source compatibility only.

## Boundaries
No owner manual operation reported during this one-event review; interactive ChatGPT initiated event; no Publisher or ACC worker changes made in this acceptance. Callback report and ACK are not independent host attestations; raw scheduled RDC tool results not independently accessible here. Prior interactive V4 observations are separate. No proof of native app control, Android admission, OS runtime execution, unattended multi-event handoffs, concurrent orchestration, generalized planning or permanent service. V3 credential cleanup not independently checked in V4.1; no token created for this review. Preserve PR marker and existing ACKs. Next gate: finite durable cross-event handoff with separately verified action receipts and recovery, without reopening device privileges or creating new services.
