# Zenny storage review — read-only
Use the existing authorized demand-driven host review path, not a new ACC job or scheduler.

## Canonical helper
`storage_review.py` uses standard-library shutil.disk_usage and Windows GetDriveTypeW to report fixed local drive capacity. Network, removable and optical drives are excluded. Run using ordinary Python permission:
```powershell
python -B storage_review.py --self-test
python -B storage_review.py
```
Use the verified local copy in the existing host Workflows directory. Self-test is synthetic, does not query live disks, and checks threshold boundaries, invalid readings and OSError handling. Live reports are read-only and emit JSON to stdout with source SHA-256. Invalid readings => UNKNOWN. No new package.

Thresholds: below 10% or 10 GiB => CRITICAL_REVIEW; below 20% or 20 GiB => REVIEW; otherwise ROUTINE. These are review recommendations, not deletion permission. Review active runtime and in-flight work before any cleanup proposal. Protect ACC, Zenny, Poco, Rift, repository worktrees, environments, app data, credentials, logs/receipts and active caches. No deletion, install, update, elevated scan, Docker prune, cache clear, service restart or automatic cleanup. User approval is required for each future deletion scope, with backup/recovery and current usage verified.

Optional external utility: https://github.com/sonbeat/kleaner/releases ; official unmodified release only with provenance/version verification and normal OS protections. UI suggestions only; no automatic deletion, no integration with internal scan/delete methods, redistribution or owner-fork dependency. Kleaner license from 2.1.2 restricts redistribution and embedding.

## Acceptance
Native Windows host Python 3.15.2: self-test 12/12 PASS, two fixed drives reported ROUTINE; source digest and limited evidence in [storage-review-acceptance.json](storage-review-acceptance.json). No raw private capacities committed. The previous PowerShell candidate was blocked by the existing execution policy and is retained as inactive history; no policy change or bypass attempted. Python helper is accepted for on-demand read-only capacity checks only. Scheduled invocation, broader cleanup recommendations and ACC production wiring are not established.
