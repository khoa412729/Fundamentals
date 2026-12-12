# Zenny CI v1.3 — ACC host integration

Status: HOST_READ_ONLY_PASS_LIMITED_SCOPE (2026-12-10 UTC).
Independent version track; does not change the deployed ACC worker.

- Router: route.mjs; owner-authenticated host only, explicit dispatch. The default GitHub workflow target is cloud.
- Observer: acc-observe.mjs; consumes a fresh, trusted host projection of the existing completed ACC daily review and health readback, then reads the fixed Fundamentals workflow and runner via gh. No dispatch, cancel, Sheets write, or additional ACC worker GET.
- The input snapshot is private and supplied by the authorized host; the digest identifies the captured receipt, not an independent cryptographic proof of its origin. Never commit snapshots, tokens or personal records.
- Run node route.mjs --self-test (14 fixtures) and node acc-observe.mjs --self-test (17 fixtures). Live host review: node acc-observe.mjs --acc-snapshot <private-host-file>.
- Verified actual Windows host execution of both self-tests and one live review using existing ACC readback and GitHub metadata at source commit b9ba84c0a2059374101d96e601febc1e059b9a14. Local receipt retained under the owner staging directory. Existing hybrid CI runs 48613070970 and 48613048478 both completed successfully at 1ffeafbf28a36132c742b1f77eba8d25ca25d5fb; neither proves CI success of the new adapter commit.
- Production worker, release pointer, tokens, task admission and triggers unchanged. No autonomous ACC dispatch, no recurring host observer verified, no physical-offline fallback test. Existing bridge automation lookup was unavailable; do not claim its update or activation.
- Public repository self-hosted runner remains a limited pilot, not an isolated security boundary. Prefer cloud by default; do not run untrusted contributions on the host.

Next: integrate into the existing authorized host bridge after its configuration can be inspected; verify bounded recurring observations, offline fallback, stale-data handling and isolation before broader production adoption.


## Embedded ACC CI candidate — Release 18

Owner-directed integration candidate, not a standing activation. Reuse the existing workflow, router, GitHub run history, ACC observer and host. No new queue, trigger, OAuth, token, or worker release. Existing push/PR Apps Script CI stays active on Cloud. The historical one-dispatch reservation remains untouched.

For an approved development outcome, the existing authorized host calls `node automation/zenny-ci/route.mjs --acc-head <exact-reviewed-main-sha> <existing-private-host-state-directory> --dry-run`. For a real authorized invocation, omit --dry-run only after reviewing current release/health, scope, exact main SHA, expected workflow source, runner isolation and the canonical private host directory. Run exclusively on the same designated owner host; no shared cross-host lock or new scheduler is claimed. The new workflow input expected_head prevents execution if main moves before dispatch. An existing matching run is observed instead of redispatched; multiple matching runs or an unresolved local reservation hold. A successful dispatch request is not a successful CI; verify exact run, attempt and named checks using the observer and independent GitHub readback. Do not remove a reservation to retry. Cloud is selected before dispatch if the runner probe is not eligible; after any possible dispatch effect, hold rather than cancel/reroute automatically. Never rerun failed code blindly. New code fixes require a new reviewed SHA; merge, deployment and source changes are separate effects.

Release 18 observer compatibility is included in acc-observe-v114.mjs, tested alongside the immutable historical acc-observe.mjs. The old bundle pin is preserved. Use the versioned adapter for Release 18 readback. The 33-check comparison workflow is a bounded historic suite and does not replace the broader Apps Script push/PR CI. No production host wiring, automated fix loop, recurring scheduler, or live fallback is established by this candidate. Retain current public-repo runner restrictions; never run untrusted PR code on Zenny. Before activation, verify the canonical prior pilot state directory and controller on the designated host, native tests, current exact CI workflow and a real scoped invocation. No automatic rearm of the historical pilot.
