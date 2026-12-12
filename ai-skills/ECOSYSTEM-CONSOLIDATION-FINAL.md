# External fork consolidation — source preservation

Scope: repository maintenance only. Existing device runtime code, release, schedules and permissions unchanged.

Ten redundant owner forks were removed after audit and, where relevant, local clone origin migration. The remaining two external forks have no owner-only commits in the previously verified default branches. Their local customizations are not upstream releases.

| External upstream | Baseline HEAD | Local changed files | Recovery verification |
|---|---|---:|---|
| [LocalRDP](https://github.com/charles-cty/LocalRDP) | eb555fc9a8a2c2b0afe44f7380470d26c66443c0 | 4 | PASS |
| [DroidPilot](https://github.com/youichi-uda/droidpilot) | 73e5b3f69bd4ed2077b358c5121941430c199925 | 10 | PASS |

Both baseline commits were independently retrieved from the public upstream. Local source preservation includes a changed-file ZIP with SHA-256 manifest and a binary-capable tracked diff; the ZIP also covers untracked source. The repositories are shallow. Initial standalone bundle clone failed because parent history was missing, so the bundle alone is NOT an accepted restore artifact. Recovery clones were created from the local shallow repositories, checked out at the exact baseline, checked with git fsck, and all changed files overlaid from the ZIP. Each restored file matched the original byte-for-byte; git status and HEAD matched. Both live and recovery clone origin URLs were then changed to their upstreams; original HEAD and dirty status retained.

Private checkpoint contents remain on the owning devices. No local source, host paths, authentication material, configuration, or receipts are published. This is a source preservation receipt, not a functional test, build, release, or off-device disaster-recovery claim. Do not pull/reset/clean dirty source trees as part of consolidation. Preserve local recovery copies; a second-device/private backup is recommended before destructive device maintenance. No repository deletion is performed by this change.

Canonical owner projects: Fundamentals, Rift-suite, Sandbox, OCI-Provisioning (retain existing freeze unless separately authorized). External tools remain separate upstream dependencies; no repository merging or automatic runtime adoption. Further changes should use a private reviewed source storage location if needed, not publish device-specific modifications by default.
