# Live acceptance — ACC Orchestration V2
Date: 2026-12-13; workflow ACC-ORCH-20261213-02; source baseline 65d08cfc81c9b92c3f819b69648f140ca1065aae. Verdict: bounded zero-intervention execution E2E PASS; credential cleanup independently unverified.

Owner Apps Script log: ARMED at 13:00:34 ICT. Read-only status at 13:43:51 ICT: {"phase":"DONE","reason":"","revision":16,"triggerCount":0,"invalidAckCount":0,"accepted":4,"enabled":false}. Elapsed arm to observed DONE 43m17s (not exact completion time). Owner made read-only status observations during run, no manual dispatch/replay or mid-run repair reported. Actual Commands rows 137–140 and ACK rows 3–6 independently read from ACC workbook; each task and ACK appears once, all ACK column G empty, protocol ORCH-V2.

| Node | Command | Processed UTC | Result | Automation run | Callback completed UTC |
|---|---|---|---|---|---|
| A | SYSTEM_HEALTH | 06:03:09.430Z | runtime 1.1.6, workerTriggers 1, maxBatch 20 | ed84af8c-5e08-8327-907a-fb879c49d18f | 06:08:32.114929Z |
| C | PING | 06:13:11.097Z | PONG | 30871118-cb84-832a-bc2a-a4419f0ed59e | 06:18:47.489038Z |
| B | PING | 06:23:08.970Z | PONG | d6e07d23-3aa0-8323-975e-a48413e12207 | 06:28:31.769000Z |
| D | SYSTEM_HEALTH | 06:33:07.159Z | runtime 1.1.6, workerTriggers 1, maxBatch 20 | 0ca80ec5-d328-8323-8ca9-03b48cc55278 | 06:38:38.609579Z |

GitHub PR #10 observed open, draft, unmerged, exact V2 E4 marker. Production heartbeat 06:43:11.684Z, runtime 1.1.6, exception inbox NONE. Existing callback Automation paused and read back paused after completion; no schedule extension. V1 failed ACK evidence retained. Publisher source deletes AO_TOKEN from both properties and deadline before trigger removal; owner status confirms trigger removal and enabled false, but token key absence not independently probed, and GitHub PAT revocation not verified. Owner-approved spreadsheets OAuth is account-wide, not per-file. No production deploy/merge or new service. This live pass demonstrates fixed bounded DAG, deterministic tie-break C then B, durable continuation, not open-ended dynamic planning, live fault injection/recovery, general concurrency, arbitrary commands, or always-on orchestration. 20 core + 28 adapter tests separate from live proof.
