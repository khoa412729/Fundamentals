# ACC v0.6 operational audit — Agent Harness v0.7 POC

Evidence-based, read-only audit. No change to the Apps Script worker or release pointer is authorized.

## Observations
- Accepted release: 0.6.0, revision 8, source blob fb97878fe4f2b636df6ac7d908ef2bbd128d36ca.
- v0.6 runtime acceptance: 30/30 PASS.
- Queue: 76 total, 63 DONE, 13 ERROR, 0 PENDING. 82.89% is raw DONE share, not acceptance rate.
- All 13 ERROR rows match accepted expected-error evidence by ID/command/result/timestamp (duplicate test ID counted twice); the historical VERSION result had a formatting defect and passed after remediation.
- Registry: 22 commands. Worker: RUN, status OK, last telemetry 2026-12-08T11:03:06.653Z, 0 deferred errors.
- All 6/6 valid v0.6 terminal SHA-256 digests recomputed from live checkpoint state and matched acceptance evidence.

## Limitations
- No runtime probe during rollback; interruption and load not live-qualified.
- SHA-256 is unkeyed integrity detection, not authentication.
- Snapshot reflects observed reads, not a transactional or continuous monitoring guarantee.

## Evidence
- [Workbook](https://docs.google.com/spreadsheets/d/1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ/edit) — Commands, Registry, Ops; observed values captured in evidence.json.
- [Release](https://github.com/khoa412729/Fundamentals/blob/b0173b90d492358bf71c61a90fbf4fb04bf411bb/automation/release.json); [acceptance](https://github.com/khoa412729/Fundamentals/blob/b0173b90d492358bf71c61a90fbf4fb04bf411bb/automation/acceptance-v0.6.0.json); [historical remediation](https://github.com/khoa412729/Fundamentals/blob/b0173b90d492358bf71c61a90fbf4fb04bf411bb/automation/acceptance-v0.2.1.json).
- [Goal](goal.json), [observed evidence](evidence.json), [QA history](qa-history.json), [checkpoint](checkpoint.json).

The POC includes a deliberately seeded metric-label error to exercise the QA-repair loop. It is not an observed production defect. The published report uses the corrected label.
