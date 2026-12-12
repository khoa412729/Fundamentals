# Zenny storage review (read-only)
Use the existing authorized host review / demand-driven maintenance path, not a new ACC job or scheduler. On Zenny, execute the native read-only command:
```powershell
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Used,Free | ConvertTo-Json -Compress
```
For local fixed system/data drives only, calculate free percentage = Free/(Used+Free)*100. Invalid, missing or zero total => UNKNOWN. Suggested thresholds (policy defaults, not observed failure): below 10% or 10 GiB => critical review; below 20% or 20 GiB => review; otherwise routine observation. A low value is a recommendation, never cleanup permission. Exclude network/removable drives from automatic classification unless separately verified. Review existing runtime and in-flight work before any cleanup proposal. Protect ACC, Zenny, Poco, Rift, repository worktrees, environments, app data, credentials, logs/receipts and active caches. No deletion, install, update, elevated scan, Docker prune, cache clear, service restart or automatic cleanup. User approval is required for each future deletion scope, with backup/recovery and current usage verified.

Optional external utility: https://github.com/sonbeat/kleaner/releases ; use official unmodified release only, with version/provenance verification and normal OS protections. Review suggestions in its UI without selecting or executing deletion; no integration with internal scan/delete methods, no redistribution, no dependency on owner fork. Kleaner license from 2.1.2 restricts redistribution and embedding. Native disk query is independent of Kleaner and requires no new package. GUI scanner and cleanup functions have not been accepted for automation. Existing host maintenance runtime wiring is unchanged; this is an additive manual/read-only review step, not a deployed scheduled check.

## Optional native helper
`storage-review.ps1` uses Windows CIM fixed local drives only, reports numeric free space and review level to stdout, and supports `-SelfTest` without reading live disks. It does not delete or write data. Run on demand with the normal host execution policy. No scheduled registration.

## Acceptance status — 2026-12-12
Native Get-PSDrive command completed on the authorized Windows host and returned two filesystem drives; raw private measurements are not stored in this public repository. The optional helper was written to the local Workflows directory. Both its direct invocation and -SelfTest were blocked by the existing PowerShell execution policy (PSSecurityException). No policy change or bypass attempted. Helper execution and its eight fixture checks are UNVERIFIED; use only the already verified native read-only command in the existing review path. No automatic invocation or production promotion.
