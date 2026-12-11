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
