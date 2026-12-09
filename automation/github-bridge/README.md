# ACC GitHub bridge v0.7 — monitoring accepted

Historical candidate baseline a4ba4ab4d3b32758562ff751838a49f132e0be32; current ACC v0.7.0 monitoring is accepted; older sections below describe development history. Extend existing worker, queue, lock, persistent jobs, retry and checkpoint; no new scheduler or repository. Allowlist: Fundamentals `apps-script-ci.yml` (445008838) and Rift-suite `suite-yi-lab.yml` (444998482), main only. Both existing workflows accept workflow_dispatch and use contents read; do not trigger CD, release, modify code, or change Rift gates. Existing runner quota may be consumed.

## Candidate commands

- GH_READ_FUND / GH_READ_RIFT: latest main workflow observation, SHA and conclusion, not proof of current head.
- JOB_GH_CI_REVIEW: two read-only steps across existing trigger cycles.
- JOB_GH_CROSS_CI: dispatch Fundamentals CI → poll exact run → on success dispatch Yi Lab CI → poll exact run. Four steps, existing retry budget for GET only. A non-success, missing receipt, expired arm, mismatch, or exhausted polling blocks downstream work. POST is never automatically retried, including crash after intent; a durable one-use arm reservation is written before POST. No arbitrary URLs or workflow names. Poll checks workflow ID, repository, head, event and run attempt. API version 2026-03-10 expects HTTP 200 with workflow_run_id; 204 or missing response is ambiguous, stop and inspect actual runs. No inference of exact-once guarantees. Branch can move between precheck and dispatch; returned SHA mismatch blocks further work but cannot undo a run already started. One exclusive owner/submitter assumed. Do not edit active rows or arms. No automatic recurring submissions; no AI wake-up.

## Owner authorization prerequisites (NOT performed)

1. First review CI and candidate. For monitoring, create a short-lived fine-grained PAT restricted to the two selected repositories, Actions: Read only (Metadata automatically read). Do not use classic all-repo token. For dispatch only, separately authorize a second fine-grained PAT restricted to the same two repos, Actions: Read/write and Contents: Read (verify main SHA). This token has broader Actions capabilities than the code uses. If that risk is unacceptable, stay read-only. Never paste either token into chat, Sheets, GitHub repo, or logs. Use Apps Script Project Settings > Script properties directly: ACC_GITHUB_READ_TOKEN, optionally ACC_GITHUB_WRITE_TOKEN. Project editors can access script properties: keep bound project owner-only. Revoke expired/unneeded tokens.
2. UrlFetchApp needs Google scope script.external_request. Existing clasp Google OAuth is not a GitHub token. Current CD intentionally preserves remote manifest. Inspect actual manifest before change and explicitly authorize the required scope in the existing project; if auto-detected, owner still must authorize when prompted. Do not replace manifest blindly.
3. **Do not promote this candidate yet.** v3.1/v3.2 adapter pins ACC 0.6.0; migrate and rerun compatibility first. Review v0.6 release protocol, drain queue, PAUSE and confirm, create fresh attestation, then use existing guarded CD with separately approved release pointer and exact candidate source hash. Reauthorize existing trigger by owner running authorized function as necessary. Check live version, legacy PING and read-only commands before enabling dispatch. No new trigger required. Do not clear terminal rows.
4. Dispatch POC only: owner sets ACC_GITHUB_DISPATCH_ARM to JSON {jobId:"GH-001",heads:{fund:"<approved main SHA>",rift:"<approved main SHA>"},expiresUtc:"<UTC ISO within 60 min>",used:[]} directly in Script Properties. Fresh exact queue ID and review of both workflow contents before arm. Use existing scheduler, bounded polling. After completion or ambiguity remove arm, reconcile run IDs, revoke write token if not needed. Never blindly retry. A new approval is necessary for another dispatch.
5. Rollback: disable submissions, drain/reconcile and use existing guarded CD rollback to v0.6; remove GitHub credentials and arm. Verify PING and old adapter. Do not attempt to restore v0.7 active job checkpoints in v0.6.

References: https://developers.google.com/apps-script/reference/url-fetch/url-fetch-app ; https://docs.github.com/en/rest/actions/workflows?apiVersion=2026-03-10 ; https://docs.github.com/en/rest/actions/workflow-runs . No paid AI API. No deployment, credential access, new grant, or remote GitHub dispatch performed in this candidate development.

## Candidate acceptance

24/24 bridge cases passed, including retained legacy selfTest, and six deployment guard checks passed. [CI](https://github.com/khoa412729/Fundamentals/actions/runs/48146479099) · [Acceptance](acceptance.json). HTTP and Script Properties were mocked; two historical real connector observations were projected. The active deployment and main remain v0.6.0. Activation is blocked on compatibility and owner authorization; do not promote from this record alone.

## Compatibility integration

Use [ACTIVATION.md](ACTIVATION.md) as the current runbook; it supersedes older arm schema and activation instructions above. Initial read-only phase requires no write token. The candidate source now independently verifies the upstream run and requires a protected receipt; arm adds fundReceipt:null. Version-aware host facade and compatibility tests preserve the original v0.6 adapter and historical receipts.

Compatibility candidate accepted: [compatibility-acceptance.json](compatibility-acceptance.json). Native CI: 174/174 Personal OS checks (142 inherited + 32 compatibility), 27/27 bridge cases including legacy selfTest, six deployment guard checks. Owner authentication remains required. Active runtime remains v0.6.0. Follow ACTIVATION.md; historical acceptance.json describes the earlier candidate, not the current source pin.

## Current state — 2026-12-09

[Live monitoring acceptance](monitoring-acceptance.json): 6/6 commands, 4/4 independently matched GitHub observations, persistent checkpoint verified; revision 9 RUN. Use GH_READ_FUND, GH_READ_RIFT or JOB_GH_CI_REVIEW only with fresh scope. JOB_GH_CROSS_CI is not authorized or live tested. Historical activation prerequisites above are not current instructions. A PASS observation is tied to a specific workflow run and SHA, not necessarily current main. No recurring job submission or AI wake-up.
