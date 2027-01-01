# Usage Economy

**MONITORING · 30 December 2026 ICT (UTC+7).** The owner closed active development for the current scope after [PR #158](https://github.com/khoa412729/Fundamentals/pull/158) at `53eeed5`. Operational use continues with [maintenance on demand](#handoff). See the [integrated roadmap](../../ROADMAP.md#cross-track-direction--28-december-2026) and [portfolio](../operational/PORTFOLIO.md#cross-track-direction--28-december-2026).

## Objective

Increase useful, verified completed work per existing AI subscription allowance, with comparable quality and actual outcomes. Reduce model/context waste, unnecessary calls, long-session rereads, redundant work and repeated handovers. Preserve completion-driven execution, required security, real task verification, the owner's choice of model/effort and manual peer switching. Efficiency is not a reason to truncate work, refuse tasks or add fixed limits.

[Current baseline](../operational/PORTFOLIO.md#current-progress) · hosted inference and local execution on existing devices. Keep working on ordinary subscriptions without assuming Pro or paid APIs.

## Startup and continuity

1 January 2027 ICT. P0 goal at `26a616a` on Fundamentals main — keep existing capabilities and reduce repeat context across provider and device changes. Preserve owner-led switching, current model and effort, no paid additions, no deliberate exhaustion and no new runtime. Use [§5](../operational/PORTFOLIO.md#5-handover--resume-protocol) and the current PR for live head, checks and remaining work.

### Device handoff

POCO Harness reported 6.0.3-poco/146. [#266](https://github.com/khoa412729/Fundamentals/pull/266) delivered the bilingual Pearl workspace and job supervision. Zenny shortcuts moved from 1.2.0 to 1.3.0 during the comparison. [#273](https://github.com/khoa412729/Fundamentals/pull/273) delivered the source and [#275](https://github.com/khoa412729/Fundamentals/pull/275) verified the installation. Both shortcuts and the CLI agreed on 1.3.0. Check [child readiness](../personal-os/devices/ZENNY.md#child-session-recovery) separately. The operational ledger at revision 34 has eight completed jobs. Do not replay their effects.

### Claude Cloud recheck

1 January 2027 ICT, existing records only. Recomputed from the [31 December tables at f32bf42](https://github.com/khoa412729/Fundamentals/blob/f32bf428431a137397b7176e32849399f6567ceb/agent-harness/resource/USAGE-ECONOMY.md#cloud-session-on-the-pinned-task). The near-100k observation was **97,265 logical input tokens on the first call**. The five calls together used 10 ordinary + 54,031 created + 476,899 read = 530,940 input and 2,522 output. The first call is included. The later 93,522 start used a shorter prompt.

In the [matched comparison](#comparison-results), A0 and C had the same prompt, 67 initial definitions and 317 tools listed. Listing 27 skills by name coincided with 91,728 → 86,920 input (−4,808, 5.24%). Ordinary input stayed at two. Cache writes fell by 9,916 and reads rose by 5,108. Recorded list estimates fell from USD 0.3041 to 0.2258 (−0.0783, 25.75%). Cache warmth differed and there was one observation per arm. Subscription quota and actual charges remain unknown.

The settings blob at `e02ccf0` matches arm C at `4e5e680`, but the shared instructions changed at `419528d`. No matching post-change cloud counters were identified in the available records. No new cloud session was opened. Keep these historical values separate from the device measurements.

### Measurements

Fresh one-turn CLI sessions answered the same read-only question from the same facts. Resolve POCO build 145 in the old roadmap against live 146, distinguish Zenny’s 1.2.0 shortcut from merged 1.3.0 source, and decide what to do while another session handles deployment. No model or effort override, tool removal flag or change to account plugins. One sample per condition. Both baseline checkouts had the same AGENTS.md, CLAUDE.md and tracked settings as `26a616a`. Zenny used `417f441`, POCO used `a2260ca`. The candidate used separate worktrees at [419528d](https://github.com/khoa412729/Fundamentals/commit/419528d87e7aa3fd0a007aa67cfc2430986d6ad9). Worktree path, cache availability and connector readiness can vary.

| Host and CLI | Condition | Logical input | Ordinary or uncached | Cache creation | Cache read | Output |
|---|---|---:|---:|---:|---:|---:|
| POCO Claude 2.1.357 | As found, settings skipped | 34,879 | 2 | 25,376 | 9,501 | 132 |
| POCO Claude | Project settings restored | 30,323 | 2 | 11,174 | 19,147 | 149 |
| POCO Claude | Candidate with settings | 25,471 | 2 | 13,626 | 11,843 | 138 |
| Zenny Claude 2.1.358 | Baseline with settings | 42,353 | 2 | 26,936 | 15,415 | 143 |
| Zenny Claude | Candidate with settings | 40,357 | 2 | 22,597 | 17,758 | 145 |
| POCO Codex 0.179.0 | Baseline | 19,648 | 10,304 | 0 | 9,344 | 50 |
| POCO Codex | Candidate | 18,597 | 9,253 | 0 | 9,344 | 49 |
| Zenny Codex 0.179.0 | Baseline | 24,644 | 13,252 | 0 | 11,392 | 58 |
| Zenny Codex | Candidate | 23,593 | 12,201 | 0 | 11,392 | 54 |

- Claude Opus 5.6 input sums the three input buckets. Codex GPT-6.3-astra input already includes reads. Both Codex starts used 1,051 fewer input tokens with identical cache reads per host. For Claude, POCO’s candidate wrote **more** cache than its configured baseline despite lower logical input. Neither a quota percentage nor actual incremental charges can be inferred. CLI list estimates are not invoices.
- [SDK controls](../operational/PEER-CODING.md#clients-and-host-access) estimated three memory files throughout. With project settings, the memory category fell by 1,738 estimated tokens on each host. Totals fell from 30,800 to 29,062 on Zenny and 25,277 to 23,539 on POCO. Skills stayed at 3,964 and 4,336 respectively. Deferred tool inventories are separate. Windows Claude reported 274 then 249 tools on initialization, so the full input difference cannot be attributed to instructions alone.
- POCO lacked the tracked [project settings](../../.claude/settings.json) in its sparse working tree. Including the reviewed directory restored the existing 11 project opt-outs and 27 name-only overrides. SDK estimates moved from 32,198 to 25,277 and commands from 265 to 95 before editing instructions. That change affects discovery. Keep it separate from the matched settings comparison. No new deny list. No claim that every plugin was exercised.
- [Local audit](README.md#on-demand-session-usage-audit) reproduced the five singleton Claude starts and four Codex turns. No Claude sidechain usage observed in that window. No compaction experiment or quota exhaustion. An initial POCO Codex process waited on an inherited stdin pipe with no session entry. After checking process identity and logs, closing input for noninteractive execution resolved it.

### What actually transferred

Zenny and POCO independently generated [scoped checkpoints](README.md#task-handoff-and-user-memory) at `419528d` for **Device handoff** and **Current progress** respectively. Each receiver checked the other packet against a digest computed independently from the cloud checkout and recovered the excerpt from Git. Both returned `grantsAuthority: false`. Fetching both sections with git-context.mjs took 2,664 JSON bytes, then 853 with --prior and the intact first receipt. These are transport bytes only.

The exact candidate Codex session on Zenny resumed with the POCO Claude conclusion and the verified portfolio excerpt. The POCO Claude session resumed with the Zenny Codex conclusion and the device excerpt. Both identified that a workspace shortcut cannot establish a component install. Use **Zenny Harness** for the workspace and verify the installer receipt and live target before adopting Art Studio. The first replies had the operational numbers and deployment ordering but several conflated product names. Human or agent verification still matters.

Codex resume consumed 23,918 input including 23,590 cached, 328 uncached and 159 output after subtracting the previous counters from the session totals. Claude resume consumed 4 ordinary, 491 created, 25,469 read and 436 output. This validates a real read-only exchange under the owner’s task. It does not establish recovery of in-flight inference, a quota-driven cross-provider switch, a cloud-to-cloud session transfer or uninterrupted background operation.

The candidate’s 47 usage and 16 Git context and handoff tests passed on Windows and Debian. On POCO the existing persistent job reported running before disconnect, then a separate call followed its ID to done, exit 0, one run, zero repeats. This exercises detached completion, without a reboot or provider failure.

The revision 34 bootstrap included a terminal event for a withdrawn workflow. Retaining the event only for current active jobs reduced the same preflight packet from 591 to 475 bytes. Full predecessor verification remains available. The live alias, mixed-batch, register and dispatch paths no longer select that workflow.

Both sparse checkouts lacked imports for persistent goals, adaptive routing and production. The [checkout procedure](../operational/PEER-CODING.md#clients-and-host-access) restored them in the candidate worktrees. At `ccfb4ef` Debian passed all 192 regression, eight history and 17 production checks. Zenny passed regression but failed one history and three production checks. A fresh checkout with autocrlf reproduced the failures. Scoped LF attributes keep immutable inputs byte-identical. The Windows continuity job now checks both suites.

### Interruption recheck

The [turn profile](README.md#codex-turn-boundary-cache-attribution) from 30 December 00:00 through 1 January 17:50 ICT (exclusive) reconciled 15 of 16 Zenny turns and 105 of 107 POCO Debian turns. Keep the other three deltas unknown. Neither host recorded a new usage-limit terminal. Each had six [previously accounted compaction markers](#natural-usage-limits-and-continuation). The earlier logs still showed three POCO limits and two subsequent starts. Only the documented manual continuation establishes recovery of the same task. No new evidence of a provider switch at exhaustion or a default-threshold Codex compaction.

### Continue here

Use [PR #274](https://github.com/khoa412729/Fundamentals/pull/274) for final revision and CI. Keep live routing separate from historical verification. The [history suite](../operational/history-test.mjs) replays the 35 snapshots and rejects resubmitting historical registrations. The ledger and acceptance artifacts stay unchanged. For an interruption, recover the current task via [§5](../operational/PORTFOLIO.md#5-handover--resume-protocol), compare current main and unpushed work, follow the existing job and attempt, verify the destination, then perform only the missing step. On the next natural quota switch or compaction capture the prior and resumed deltas and final effect. Never trigger a limit for measurement. For this audit use only existing Claude Cloud records. A current comparison would need matching first-call counters after the instruction change.

## Existing evidence

| Source | Observed | Interpretation |
|---|---|---|
| [v1.2 matched benchmark](benchmark.json), 8 Dec | 3 to 2 scoped adapter read calls (33.3% fewer); 9,698 to 6,131 returned UTF-8 content bytes (36.8% fewer); 2,967 to 878 exact-field context-envelope bytes (70.4% fewer); same three logical outputs | One intentionally duplicated immutable read; support/setup excluded from the compared read counts (three shared setup reads, eight actual batch calls). No provider token, latency, cost or subscription-usage saving established. |
| [v1.2 acceptance](acceptance-v1.2.0.json) | 224 passing checks, including 29 new checks; exact source matching and field retention in the POC | Accepted limited scope, opt-in, not production middleware or broad quality benchmark. |
| [Usage economy, AGENTS.md](../../AGENTS.md#usage-economy-owner-27-december-2026), 27 Dec | Reported about 97% of Claude Code usage in POCO Debian was context rereads; one three-day cloud session about 340k tokens per call | Historical reported observation; raw figures not independently rechecked for this preparation. Do not infer percentage of subscription quota saved, or generalize to every provider/client. |

Reuse [engine.mjs](engine.mjs): metric provenance/comparison, exact immutable read identity and coalescing, matched outputs, and exact-field projection. Its eight-call cap and the 4,096-byte benchmark envelope are historical local POC values, not global provider limits or new operational policies. If an expanded implementation needs this utility, adapt the relevant code to the real task rather than inheriting arbitrary fixture constraints. Do not coalesce mutable state reads or repeat uncertain side effects. Retain source identity, required context and real verification.

## Usage Audit — 29 December 2026

Baseline source: [PR #108](https://github.com/khoa412729/Fundamentals/pull/108), verified on GitHub `main` at [`cdc7f7d3`](https://github.com/khoa412729/Fundamentals/commit/cdc7f7d3eba9562e62473fbab95bf9a17f3a92b0). The device counters were sampled around 14:00 ICT. Session timestamps below use their recorded zone.

| Surface | Observed | Scope and gaps |
|---|---|---|
| ChatGPT and Codex Cloud | Local Codex App Server `account/read` returned account type `chatgpt`. `account/rateLimits/read` returned RPC error `-32603`. No session files at the configured or default Codex session root in this checkout environment. | ChatGPT allowance, Codex Cloud allowance/reset windows, model requests, and input/output/cache use of this cloud session remain unavailable. App Server probes made no model turn. |
| POCO Harness 6.0, Codex native | Four local session log files, 11 events with token-usage snapshots. At 03:12:22 UTC the latest cumulative snapshot reported 37,810 input, including 34,266 cached input (90.6%), plus 146 output, 0 reasoning output and 37,956 total tokens. | One session snapshot. Cached input is a subset of input. Repeated cumulative events were neither summed nor counted as model requests. Cache attribution to specific context sources, allowance and session quality were unavailable. |
| Claude and Claude Code | Native POCO Claude had one project log with no counted assistant usage records. The POCO Android bridge answered a computing status query, but the Debian metadata command exited with `EHOSTUNREACH`. | No token total or request count inferred from an empty log. Debian was unavailable in the initial pass and later [rechecked successfully](#poco-debian-recheck--29-december-2026-1415-ict). Cloud token and allowance data were unavailable in this pass and later [read from session events and `/usage`](#independent-claude-check--29-december-2026). |
| Desktop Commander on POCO | Reported 8,726 calls over 13 days of use and 136 sessions, including 8,707 successful, 19 failed, 5,919 process starts and 2,622 output reads. Process starts and output reads together account for 97.9% of calls. Output reads alone account for 30.0%. | Connector counters and ratios. Calendar bounds and per-task attribution are unavailable. Process output reads include necessary result retrieval. In this audit, the first Debian probe returned two empty output reads, and a second command returned the connection failure after about 64 seconds. Each subsequent status or retry needs fresh evidence that it can advance the task. |
| POCO jobs and session continuity | The [phase 4 receipt](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-4-Persistent-Execution-Survey.md#result) records one 45-minute job with 2,700 ordered output lines, final exit 7 and one execution through network interruption. A [targeted Remote Control disconnect trial](../operational/RDC-INDEPENDENCE-RESEARCH.md#provider-remote-control-socket-interruption--28-december) verified one tool execution and same-turn completion after reconnect. [App Server client recovery](../operational/RDC-INDEPENDENCE-RESEARCH.md#local-app-server-reconnect--follow-up-experiment-27-december) also passed on POCO Debian and Zenny. | Historical execution and recovery evidence. Current Debian receipts were unavailable through the failed route. Usage-limit handoff and full inference outage need separate evidence. |
| Zenny Universal Agent | Desktop Commander listed Zenny offline during the survey. The [accepted Zenny record](../personal-os/devices/OPERATIONAL-STATUS.md#zenny-windows) includes one verified send call and two verified coexistence deliveries. | Historical execution evidence. The [later online audit](#zenny-windows-audit--29-december-2026) adds Windows CLI and connector counters. Per-job polling and retry attribution remain open. |
| GitHub Actions | PR #108 [PR run](https://github.com/khoa412729/Fundamentals/actions/runs/52307766380) and [main push run](https://github.com/khoa412729/Fundamentals/actions/runs/52307909930) both passed on attempt 1, each with five verification commands. Verify jobs lasted 13 s and 8 s. The PR head and main commit have identical Git trees. | Observed CI execution, including repeated verification of this tree. The two triggers check different events and can test different trees on other merges. Keep both checks. Runner duration is separate from model and connector usage. |

Source handling: native log aggregation ran in the device shell and returned counts and numeric fields only. Desktop Commander usage comes from its aggregate statistics, including zero retained background Remote MCP calls at query time. This measure gives no per-tool correlation across sessions or estimate of avoided calls. No new provider-token estimate, subscription allowance conversion, or monetary savings were calculated. The historical v1.2 byte-derived token estimate remains an estimate.

### Matched CI receipt comparison and adoption

Used the jobs endpoint for the two #108 runs above, once per run per arm, through the existing authenticated `gh` client. Compared the full JSON stdout against stdout projected in the CLI. Both arms yielded the same job/step IDs, names, status, conclusions, head SHA and job timestamps for the requested runs. The comparison parsed both responses, checked exact equality against the independently extracted fields, and verified one successful job and five successful Node verification commands per run.

| Metric | Full | Focused |
|---|---:|---:|
| GitHub API requests | 2 | 2 |
| Exact verification receipts | 2 | 2 |
| CLI stdout, UTF-8 bytes | 5,199 | 2,506 |
| Failed or retried requests | 0 | 0 |

The focused route removed 2,693 stdout bytes (51.8%). Both arms ran in one shell invocation. Both verification routes use read-only GitHub requests and deterministic projection. GitHub HTTP bytes, inference tokens, elapsed-time savings, and allowance were outside this comparison. For an investigation, retrieve specific failed steps or logs as needed. The PR and main checks stay in place.

Use this existing CLI route for a known run ID when its structured verification receipt is enough. Batch related IDs in one shell call and retain the exact head in the handoff. This is a recipe, not a requirement for other clients.

```sh
for run_id in 52307766380 52307909930; do
  gh api "repos/khoa412729/Fundamentals/actions/runs/$run_id/jobs?per_page=100" --jq '
    {total_count,jobs:[.jobs[]|{id,run_id,name,head_sha,status,conclusion,
     started_at,completed_at,steps:[.steps[]|{number,name,status,conclusion}]}]}'
done
```

Compare `total_count` with the number of returned jobs. For larger runs, read the remaining pages or query the known job. For live checks, wait on the current PR with `gh pr checks --watch --fail-fast` or on the known run with `gh run watch --exit-status`. Capture the final receipt and verify its head before proceeding. For long POCO work, use the existing job receipt and reconcile by job ID before retrying, especially when the command may have taken effect.

### POCO Debian recheck — 29 December 2026, 14:15 ICT

The POCO bridge reported the terminal ready and ADB endpoint synced. A read-only Debian command exited successfully and identified Python 3.11.2. The metadata aggregation then finished in one Desktop Commander call through the existing POCO route. It read local session logs and returned aggregates only.

| Client | Observed local usage | Coverage |
|---|---|---|
| Claude Code | 83,398,083 input tokens, comprising 986 ordinary input, 2,074,995 cache creation and 81,322,102 cache reads. Cache reads account for 97.51% of input. The records also report 361,192 output tokens. | 16 project log files, 19–26 December ICT. Kept the latest usage row per assistant message ID: 443 distinct messages with all four counters, 921 duplicate rows skipped, and one invalid line skipped. No usage row was present for 27 December ICT in these logs. |
| Codex | Latest cumulative snapshot at 00:56:40 ICT on 28 December: 162,634 input, including 150,767 cached input (92.70%), plus 451 output, including 10 reasoning output, and 163,085 total tokens. | Seven session files with 146 token-count events. Each event had rate-limit metadata, which reflects its recording time. The token values shown are from one snapshot. |

The Claude Code sample independently shows high cache-read volume. The 27 December observation and the separate cloud session used different evidence. Claude log rows and Codex cumulative snapshots provide different scopes for comparison. Current subscription allowance and the contribution of individual context sources remain unmeasured.

## Zenny Windows audit — 29 December 2026

Desktop Commander listed Zenny online and a read-only Windows shell command completed. The survey processed local logs on the device and returned numeric aggregates. The Codex account readout below was checked at 14:30 ICT.

| Surface | Observed | Scope |
|---|---|---|
| Claude Code | 78,657 input tokens, comprising 4 ordinary input, 15,290 cache creation and 63,363 cache reads (80.56% of input), plus 681 output tokens. | Two logs. The one from 19 December ICT holds two distinct assistant messages with all four fields after removing two repeated usage rows. The other, from 09:48 ICT on 29 December, records an expired sign-in and no usage. This is a small historical sample. Claude allowance was unavailable until the owner [signed in again](#independent-claude-check--29-december-2026). |
| Codex | Latest snapshot at 09:49:41 ICT on 29 December reported 67,437 input tokens, including 56,825 cached input (84.26%), and 236 output tokens, for 67,673 total. | Three local session files with eight usage snapshots. The shown values are cumulative for one session and snapshots were kept separate. |
| Codex subscription allowance | The Windows App Server returned live 5-hour and 7-day usage windows with used percentages and reset times. The read used `account/read` and `account/rateLimits/read` without starting a model turn. | One account snapshot. The account-specific meter values were reported privately. Account identity and allowance overlap with ChatGPT, Codex Cloud or another host were not verified. |
| Desktop Commander | 7,496 calls over 20 days of use and 43 sessions: 7,474 successful and 22 failed. Reported 3,855 starts and 1,658 output reads (22.1% of all calls), plus 931 file reads, 706 file writes and 138 multiple-file reads. | Aggregate lifetime-style counters exposed by this client. Calendar bounds, per-task attribution and the number of unnecessary output reads were unavailable. |
| Zenny Universal Agent | Located the installed runtime. The scoped runtime and operational directory search returned two JSON receipt objects without a job identifier, step list or status counter and no candidate job database. | No live job count or retry rate derived from the file inventory. Reuse the existing [accepted execution results](../personal-os/devices/OPERATIONAL-STATUS.md#zenny-windows). No job or UI action was dispatched in this survey. |

Zenny and POCO both show a meaningful share of process-output retrieval in their connector histories. Read the terminal result in one call when available and preserve the existing job or call ID for a longer wait. Validate avoidable retrieval on a matched task before estimating savings from these aggregate shares.

## Independent Claude check — 29 December 2026

Claude continued from [`c26f1c6`](https://github.com/khoa412729/Fundamentals/commit/c26f1c63518c9b0ccf362ff3f6d7c93d6a210b34) (PR #112) in a Claude Duet cloud session, 14:35 to 14:46 ICT. `main` advanced to `ff0a5bb` during the check with a POCO-only change. The live Codex meter on Zenny was below its limits, so this counts as a continuation test from a checkpoint. A switch caused by a usage limit is still to be observed. Account meter values were reported to the owner in chat.

| Checked | Result | Source and scope |
|---|---|---|
| POCO Debian token totals | A separately written script returned the same four counters, 443 messages, 921 duplicate rows and one invalid line as the [Debian recheck](#poco-debian-recheck--29-december-2026-1415-ict). Every final row carries a stop reason, so its output count is complete. | Local Claude Code logs, recipe below. |
| About 340k tokens per call, 27 December | 4,432,067 input tokens over 13 calls, or 340,928 per call. | One turn of the three-day cloud session, ended 18:03 ICT. It is not an average of the session. |
| Claude allowance readout | Available. `claude -p "/usage"` on a signed-in client prints the plan windows, used percentages and reset times, and reported zero tokens and zero turns. Signed out, it prints session cost only. | Claude Code 2.1.353 on Zenny, after the owner signed in at 14:45 ICT. |
| Shared allowance | On 27 December a Claude Code cloud session (18:15 ICT) and a Claude Duet task (18:25 ICT) reported the same utilization and reset time in both windows, and both were refused. On 29 December Claude Code on Zenny reported the same weekly reading and reset as that cloud session. | Server rate-limit events and `/usage`. Direct evidence for these surfaces at these times. Since 02:07 ICT on 28 December, Duet sessions have reported only a 5-hour window that stays unused while they work. Claude Chat was not read. |
| Start of a new Duet channel session | 327,740 input tokens in the first call: 2 ordinary input, 213,686 cache creation and 114,052 cache reads. | Session events. The streamed output counter is provisional, so no output figure is given. |

Corrections to the readings above:

- **Cache share is a token share.** Cache reads are 97.51% of the Debian input tokens. Weighted by [API list prices](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) for Opus 5.5 and 5.6 (cache read 0.05x, one-hour cache write 2x and output 5x the input price), the same sample is about 41% cache reads, 41% cache writes and 18% output. Sonnet rows, 0.9% of the input, use the same ratios. How the subscription weighs each counter is unknown.
- **Waking an idle session rewrites its cache.** The cloud session that resumed at 18:15 ICT on 27 December, after almost three hours idle, wrote 155,431 cache tokens in that turn. Count cache creation next to cache reads in later comparisons.
- **The Debian sample is concentrated.** 19 December alone holds 61,584,106 of the 83,398,083 input tokens (73.8%) and 334 of the 443 messages. Do not use the total as a weekly baseline.
- **A new session is not always light.** The advice to start a new session for the next piece fits clients that start with a small context. A new Duet channel session already carries about 328k tokens.

The checkpoint was enough to identify finished work, open work and the next step without asking the owner. Three things had to be found or made again: the Claude sign-in state on both devices, the counting script, and a selected next task with acceptance criteria. This recipe replaces the script. It keeps the latest usage row per assistant message and prints counts only.

```sh
python3 - <<'PY'
import glob, json, os
m = {}
for f in glob.glob(os.path.expanduser('~/.claude/projects/**/*.jsonl'), recursive=True):
    for line in open(f, encoding='utf-8', errors='replace'):
        try:
            r = json.loads(line); a = r['message']; u = a['usage']
        except (ValueError, KeyError, TypeError):
            continue
        if r.get('type') == 'assistant' and a.get('model') != '<synthetic>':
            m[a['id']] = u
keys = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens')
print(len(m), {k: sum(u[k] for u in m.values()) for k in keys})
PY
```

## Fresh Claude Duet task baseline — 29 December 2026

The owner supplied Duet's answer and usage report for a read-only task pinned to [`157bc13`](https://github.com/khoa412729/Fundamentals/commit/157bc1316fb4d2ee1a63a240e4c11f4839ac62b8). Duet reported 3/3 correct in 142 words in the fresh task. Codex checked the three answers supplied in chat against the pinned audit: the CI receipt kept the verification fields and reduced output by 2,693 bytes, the Debian resume route saved two connector calls and 1,832 bytes, and the peer continued from the checkpoint while Codex still had allowance. The counters below come from the supplied Duet report. Codex did not query the session log independently. A [later read of that log](#cloud-session-on-the-pinned-task) found the same counters.

| Metric | Fresh Duet task |
|---|---:|
| Ordinary input tokens | 8 |
| Cache creation input tokens | 202,854 |
| Cache read input tokens | 891,447 |
| Total input tokens | 1,094,309 |
| Output tokens, including 2,670 reasoning tokens | 4,380 |
| Model calls | 4 |
| Tool calls, including one repo read | 7 |
| Tool retries | 0 |
| API retries | Unavailable |

The mean was 273,577 input tokens per model call. Duet reported about 256k input tokens on the first call, before the repo read. It also reported an earlier run at about 561k per call over two calls (about 1.12M input). In this comparison, the lower input per call in the fresh task was accompanied by twice as many calls, leaving total input close to the earlier run. The exact earlier counters and subscription-allowance delta are unavailable. Keep total work, model calls, and the four token counters together when comparing runs.

### Same task for the Claude Code comparison

```text
Tác vụ đọc repo cho Usage Economy. Dùng khoa412729/Fundamentals tại commit 157bc1316fb4d2ee1a63a240e4c11f4839ac62b8.

Đọc agent-harness/resource/USAGE-ECONOMY.md. Xác định ba điểm và dẫn mục nguồn cho từng điểm:
1. Phép thử CI receipt đã giảm bao nhiêu byte và giữ được kết quả xác minh nào?
2. Phép thử resume trên POCO Debian đã giảm bao nhiêu lượt Desktop Commander và bao nhiêu byte?
3. Lần Claude tiếp tục từ checkpoint đã xác minh được gì, và tình huống bàn giao nào còn chưa được thử?

Trả lời tối đa 150 từ. Không sửa repo. Sau tác vụ, nếu phiên có telemetry, ghi riêng input, cache creation, cache read, output, số lượt gọi model, số lượt gọi công cụ và retry. Trường nào không thấy thì ghi “không có dữ liệu”.
```

Start a fresh Claude Code session when it can run. Compare against the recorded fresh Duet run using the same task and commit. Preserve the user's model choice and record the model and effort when exposed. Compare token and call counts alongside the three verified answers. Keep account windows and allowance deltas separate when they are observable.

## Baseline survey reference

Use existing legitimate telemetry and receipts, preferably from already completed work. Read only usage metadata needed for the measurement; do not publish prompts, private task payloads, raw session files, local paths, account identifiers, credentials or authentication tokens.

| Surface | Look for |
|---|---|
| ChatGPT and Codex | Existing account allowance/reset information exposed to the user; Codex session/CLI/App Server usage metadata when available, model/effort and actual execution receipts. Distinguish shared allowance from provider-reported input/output/cached token counters. |
| Claude Code (cloud/remote, POCO Debian and native where available) | Existing local session usage metadata or supported account usage readout; input, cache-read/create, output, repeated context and session length as exposed. Record whether metrics cover the same subscription window and distinguish tool calls from model requests. Do not consume inference quota merely to retrieve telemetry. |
| POCO / Zenny / GitHub / connectors | Existing command/job/test/CI and handover receipts; tool calls, output size, waits/polling, retries and task completion. Device commands and CI are not equivalent to a model request. |

Where an account meter or provider token field is unavailable, report unknown rather than infer it from bytes, requests, or another provider. Record the meter's units and observation window; total token counters, cache activity, subscription allowance and money are separate measures. Avoid comparing allowance deltas across overlapping unrelated sessions unless attribution is known.

## Work packages

### Master roadmap — UE-00 to UE-05

The owner approved these workstreams on 29 December 2026 ICT. The table reflects the transition to monitoring on 30 December. The original research briefs and dated experiments below remain reference material. The [handoff](#handoff) governs current work.

| Workstream | Current disposition | Intended outcome |
|---|---|---|
| UE-00 — Usage Audit | VERIFIED in scope. Use existing [audits](README.md#on-demand-session-usage-audit) on demand. Quota attribution remains open. | Attribute actual provider usage where visible, context/cache, tool calls, waits, retries and completed work. |
| UE-01 — Context Economy | VERIFIED in scope. Reuse [pinned selections](#matched-tasks-and-recoverable-handoff) and recover missing evidence from source. | Lower unnecessary context per useful task while preserving required information and equivalent results. |
| UE-02 — Execution Economy | VERIFIED in scope. Use local execution, [batching and focused observations](README.md#handoff-across-pinned-observations). | Reduce unnecessary model turns through deterministic computation, Code Mode, batching and existing device execution. |
| UE-03 — Model & Reasoning Economy | VERIFIED for the [four tested configurations](#cloud-quality-and-observation-handoff). [Claude measurements](#claude-code-measurements-31-december-2026-ict) recorded on 31 December, one sample each. | Compare appropriate model/effort choices for actual workload classes, within the owner's chosen subscriptions and capabilities. |
| UE-04 — Session & Cache Economy | PARTIAL. Verified [controlled compaction](#automatic-compaction-and-cache-stability), [two-hour gaps](#two-hour-cache-observations) and [manual continuation after exhaustion](#natural-usage-limits-and-continuation). Default trigger unverified. | Optimize context lifetime, cache creation/read, resume, handoff and useful peer consultation. |
| UE-05 — Integrated Adoption | VERIFIED for deployment. Shared instructions and [Claude Code startup](#claude-code-startup) checked. [Claude task costs](#claude-code-measurements-31-december-2026-ict) measured on 31 December. See the [controlled comparison](#guidance-comparison-and-coding). | Apply proven improvements in real recurring work, measure and consolidate evidence without adding infrastructure. |

#### UE-00 — Usage Audit

- Extend existing ChatGPT/Codex, Claude Code/Duet, POCO Native/Debian, Zenny Windows and connector/CI evidence using recent real tasks and legitimate telemetry. Use existing account readouts, session metadata and execution receipts; do not create another monitoring service or publish account details.
- Reuse the [fresh Duet task baseline](#fresh-claude-duet-task-baseline--29-december-2026): 1,094,309 reported input tokens, four model calls, seven tool calls, three verified answers. The same pinned task is ready for comparison in Claude Code when available; it is not a quota measurement.
- Attribute ordinary input, cache read/creation, output, reasoning (only where separately exposed), model calls, tool calls, overhead, retries, outcomes and subscription windows separately. Mark unavailable fields unknown; do not infer charged usage from tokens or bytes.
- Compare total resource use per verified completed task, including retrieval/index preparation, cache creation/read, retries and rework. Record quality and completion separately from byte reductions; include direct usage counters wherever exposed and never convert estimated output tokens into subscription savings.
- Deliverable: comparable baseline measurements and a short record of missing data, not a blanket audit requirement for ordinary tasks.

#### UE-01 — Context Economy

- Trace the large initial context and recurring input where exposed: instructions, necessary skills, tool schemas, retrieved files, prior turns and tool results. Compare fresh and resumed scopes; a new session is not necessarily lighter.
- Use relevant skill/knowledge retrieval, exact-source reuse, selected lines/fields, source pins and compact handoffs. Return needed evidence rather than repeated full logs or large files. Expand when needed; preserve sufficient context, correctness and required instructions.
- Reuse the v1.2 pure resource utility and verified focused CI/POCO resume techniques. The POC's historical caps are not general limits.
- Evaluate Context Mode-style recoverable observations: keep complete authorized raw output in existing artifacts; expose compact receipts with exact source references and content hashes, and retrieve only relevant excerpts with existing search/Code Mode/local tools. Test observation masking only where the host explicitly supports it; otherwise test a compact handoff, not a claim that historical context was removed. Preserve instructions, decisions, errors, edit anchors, and evidence required by the task.
- Deliverable: evidence-backed improvements and matched reads or real task comparisons showing equivalent useful outcomes, context and call changes. Subscription benefit remains unknown until observed.

#### UE-02 — Execution Economy

- Local-first: use the owner-approved native shell, existing runtime or Local MCP preference with Remote fallback where needed. The [15:07 ICT deployment record](#local-first-device-execution--29-december-2026-1507-ict) verifies the six instruction files and two natural Codex shell selections; explicit Local MCP has also worked. Fresh Claude behavior and genuine fallback behavior remain untested. No change to routing permissions or account settings is implied.
- Use existing Code Mode, scripts, deterministic computation and grouped tool calls for repetitive file work, hashing, sorting, filtering, test/build automation and structured checks. Let the model reason about task design, anomalies and outcomes rather than every deterministic step.
- Batch independent commands, reuse existing durable device jobs and GitHub Actions; capture relevant output and terminal receipts. Stop redundant polling or subscriptions when their purpose is complete; reconcile unknown side effects before retrying. Local execution is not free model inference.
- Evaluate RTK-inspired deterministic, command-specific projections for actual output-heavy Git, build and test tasks, prioritizing the measured payload concentrations. Preserve exit status, failures, paths, provenance and a full-output fallback; measure full-workflow resource use, not only filtered bytes. Prefer improving existing commands/receipts over a global wrapper or proxy.
- Deliverable: ordinary-task route and output verification, measured tool/model calls and overhead, and reusable working patterns in existing skills. No new scheduler, independent runtime or routing policy engine.

#### UE-03 — Model & Reasoning Economy

- Compare deterministic code, suitable lightweight/instant conversational assistance, ordinary coding/reasoning, and extended reasoning for workload classes such as simple questions, repository changes, difficult debugging/architecture and deep research. Preserve tool and connector capabilities needed by each task.
- Use the same requested result, inputs and appropriate quality verification when assessing model/effort choices. Record provider/model/effort when exposed and distinguish model token measurements from subscription allowance.
- Do not automatically switch models or accounts, reduce reasoning solely to meet an invented usage limit, or assume a lighter client can complete unsupported tool tasks. The owner retains model/effort choice.
- Compare owner-selected reasoning levels on equivalent completed tasks, including extra tool calls, retries and verification. Treat adaptive routing as a research finding, not an automatic routing mechanism or permission to change the owner's settings.
- Deliverable: evidence-based task-class recommendations and actual usage/quality comparisons when permissible; not enforced routing or a permanent model selection policy.

#### UE-04 — Session & Cache Economy

- Compare fresh versus resumed sessions and useful short versus long context for matched tasks; consider cache-read and cache-creation separately, including idle-cache rebuild. Do not infer subscription weighting from API list-price ratios.
- Reuse compact canonical handoffs and durable job receipts. Finish current work before handing off, and avoid peer rereads or duplicate reviews that add no technical value; consult peers when useful.
- Verify manual continuation after a real usage-limit event when it occurs, including state/effect reconciliation and resuming existing long jobs. Use existing background execution for work that does not require ongoing inference. No automatic account/model switching, additional timer, or model-driven polling.
- Test stable relevant prefixes and deliberate handoffs against retained context and fresh starts when comparable. Report cache hit/read and creation separately from uncached input; compaction or masking may reduce input while losing cache benefit. Do not assume a resumed session hits cache. Semantic-cache ideas are limited to exact-equivalent, read-only reuse with provenance or bounded research comparisons; do not reuse stale answers or side effects.
- Deliverable: verified continuation and workload comparison notes on useful session boundaries, cache and peer communication, not compulsory session resets.

#### UE-05 — Integrated Adoption

- Use representative real workloads: GitHub development/maintenance, device tasks, teaching/administrative delivery, file and knowledge organization, research and writing. Pilot improvements as the opportunity arises, rather than waiting for all research to finish.
- Compare comparable goals, inputs, model/effort (when relevant) and scope; verify actual useful results, correctness and any rework or intervention. Use safe deterministic read-only repeats when appropriate; never duplicate real writes or external effects for a control. Include setup, support, retries and verification costs.
- Use existing metrics and project records. Adopt the smallest useful improvements in current instructions, skills, handoffs, resource utilities and workflows as justified. No new independent runtime, quota manager, scheduler, policy engine, blanket prompt truncation or enforcement of historical POC caps.
- Pilot recoverable raw-output references, selective retrieval and command-level projections in the existing resource module only after equivalence and recovery are demonstrated. Record actual task completion, provider counters where observable, latency, error recovery and intervention; reject savings that increase overall cost or reduce outcome quality. Keep full authorized evidence accessible without exposing private payloads.
- Deliverable: verified real improvements with evidence, measured subscription usage when observable and limitations where not. Avoid unsubstantiated percentage targets or treating lower token counts alone as success.

**Maintenance.** Continue using verified techniques. Revisit the affected part when real work reveals a regression, new evidence changes a conclusion or the owner requests a change. Preserve the owner’s model, effort and account choices.

### External research integration and next experiments (29 December 2026)

The owner's token-reduction research is incorporated into the six existing workstreams, not a separate roadmap. These are **research-informed candidates**, not implemented or verified PAOS capabilities. Existing evidence from the actual same-config Codex comparison is the reason to compare end-to-end costs: focused fresh input fell from 50,247 to 21,136 tokens (57.9%), but uncached input rose from 9,274 to 11,792 (27.2%); both returned the same three verified facts. One observation per arm is not a quota or causal claim. Prior verified Git receipts, Code Mode projection, lazy schema discovery, retained deltas, PR metadata/range reads, device jobs and session audits remain the baseline.

| Research / primary source | Practical integration and priority |
|---|---|
| [Context Mode](https://github.com/mksglu/context-mode) ([architecture](https://github.com/mksglu/context-mode/blob/main/docs/how-it-works.md), [benchmark](https://github.com/mksglu/context-mode/blob/main/bench/README.md)) | UE-01/02/05 — high: retain raw authorized outputs out of active context, compact receipts and selective retrieval. Upstream's benchmark reports median 99.4% byte reduction for outputs at least 10 KB; not provider tokens or subscription usage. Reuse existing artifacts and search; consider on-demand indexing only if needed, not an independent database service/runtime. |
| [The Complexity Trap: observation masking](https://arxiv.org/abs/2508.21433) ([research code](https://github.com/JetBrains-Research/the-complexity-trap)) | UE-01/04 — high: compare retaining verbose observations with recoverable masking/handoff, preserving instructions and decision history. The studied coding-agent setup found roughly half the cost with comparable solve rates; not a transferable subscription result. |
| [RTK](https://github.com/rtk-ai/rtk) ([audit guide](https://github.com/rtk-ai/rtk/blob/develop/docs/usage/AUDIT_GUIDE.md)); [independent benchmark](https://github.com/zuwasi/rtk-token-benchmark) | UE-02/05 — high: deterministic filtering of noisy command output while preserving failures and full evidence. Vendor output estimates are not billing measurements; independent agent results vary by workload and configuration. No global wrapper, automatic hooks or blanket suppression. |
| [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching), [Claude prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) | UE-00/04 — high: stable relevant prefixes, separate cache read/creation and uncached input, matched fresh/resumed workloads. API documentation explains mechanisms, not subscription accounting or approval to use paid APIs. |
| [LLMLingua](https://github.com/microsoft/LLMLingua), [Awesome Agent Context Compression](https://github.com/YerbaPage/Awesome-Agent-Context-Compression) | UE-01/03 — lower priority: investigate lossy compression only for nonauthoritative public natural language if equivalent facts and full-source fallback can be validated. Author-reported compression ratios do not transfer to PAOS. Never compress required instructions, verbatim code, errors, identifiers or security boundaries lossily; no new model installation or paid API. |
| [Minification study](https://arxiv.org/abs/2606.01326), [Token Reduction Is Not Cost Reduction](https://arxiv.org/abs/2607.12161), [Beyond Token Savings](https://arxiv.org/abs/2609.32961) | UE-00/05 — evaluation guardrail: studies report tradeoffs including reduced resolution, higher billed cost despite smaller raw tool outputs, and longer task execution. Measure task success and all observed resources rather than optimizing a proxy. |

**Original research sequence, 29 December 2026.**

1. **Baseline and cache attribution (UE-00/04):** identify the next real verbose tool workload using the existing session/tool audits. Compare comparable stable-prefix, retained-context and fresh/handoff routes where supported. Record actual input/cache/output/effort counters, completed results, wall time, retries and rework; subscription delta only when defensibly attributable. Do not force quota exhaustion or rerun completed evidence merely to fill a table.
2. **Recoverable observations (UE-01/02/04/05):** use existing authorized local job output or repository artifacts. Record a compact receipt with source/pin, hash, exit status, errors, relevant excerpt and recovery pointer; independently retrieve exact omitted evidence on demand. Compare complete raw output with selective retrieval and, if supported, recoverable masking; otherwise label the experiment a compact handoff. No hidden edits to platform history or destructive deletion.
3. **Command-level projection (UE-02/05):** use a measured high-volume Git/build/test command from real work. Compare full and candidate outputs including success, failure and unexpectedly verbose cases. Verify exact error/path/anchor recovery and equivalent task outcome before adoption in existing utilities; expand to full output when necessary.
4. **Model and session comparisons (UE-03/04):** when owner-selected configurations and comparable data are available, assess model/effort and session choices by verified complete tasks and observed resource counters, not token targets alone. Claude remains deferred; no automatic switching.
5. **Adopt or defer (UE-05):** apply verified changes in ordinary repository maintenance first, then real device/document/research tasks when relevant. Record the baseline, candidate, correctness/recovery evidence and limitations; only extend to lower-priority lossy compression or semantic reuse if these experiments justify it. Preserve permission boundaries and retain exact sources. No new runtime, scheduler, policy engine, quota manager or blocker.

### Owner's 14 Usage Economy forks — selective source harvest (30 December 2026 ICT)

Reviewed the owner's newly forked Usage Economy cohort at the revisions linked below (README for all 14; implementation or methodology where it contributes a transferable mechanism). This is an incremental source map within UE-00–UE-05, not a new project, dependency installation, blanket fork merge or change to the owner-selected runtime/model. Preserve the prior research and verified work. Links pin the inspected source revisions; source claims are not PAOS benchmark results. On 30 December the owner requested cleanup of redundant forks: eight research-only references (RTK benchmark, Paritok, SWE-Pruner, LLMLingua, ACON, ARES, OmniParser, and the compression bibliography) now point directly to the same verified upstream commits, independent of the owner's fork copies. The six operational candidates Context Mode, RTK, GrepMem, TokenPilot, Mantis and Tarsier remain available for potential engineering work; no research conclusion is removed.

| Fork/source | Transferable mechanism and disposition |
|---|---|
| [context-mode](https://github.com/khoa412729/context-mode/blob/adf7c3c05771dd3495974d67cac8937b008d6905/src/core/tools/search.ts) (ELv2) | UE-01/02/05: externalize an authorized artifact, retrieve relevant text, include source locations; existing observation receipts already implement exact recovery. Search relevance/timeline is a reference, not a dependency or default hook. |
| [rtk](https://github.com/khoa412729/rtk/blob/71ee8894753c3069f1d7170af8018e20cae2e998/src/cmds/system/search.rs) (Apache-2.0 CLI; engine/proxy BUSL-1.1) | UE-02: grouped search results and recoverable overflow, preserve exact engine semantics. Existing successful-test projection and new coalesced search below use original local code; not upstream truncation, caps, hooks or proxy. [Savings explanation](https://github.com/khoa412729/rtk/blob/71ee8894753c3069f1d7170af8018e20cae2e998/docs/guide/resources/savings-explained.md) distinguishes output byte estimates from cost. |
| [rtk-token-benchmark](https://github.com/zuwasi/rtk-token-benchmark/blob/9803a553838ae59e66c31a55295dd57e56a94fe0/agents/agent_bench.py) (MIT) | UE-00/05: compare complete task outcome, raw tool bytes, separate provider input/cache/output and elapsed time. Agent integrations diverge; keep existing per-turn ledger, no default hook or repeated paid trials. |
| [GrepMem](https://github.com/khoa412729/GrepMem/blob/b7e3744c2f7489feac4060b379be6936960dc7bd/agents/flows.py) + [method](https://github.com/khoa412729/GrepMem/blob/b7e3744c2f7489feac4060b379be6936960dc7bd/docs/method.md) (MIT) | UE-01/02/04: recover exact retained observations via regex instead of loading a full log or building an index. **Adopted** below: one on-demand search/retrieval over existing artifact. Upstream training/turn/regex payload budgets are experiment-specific, not PAOS rules. This does not mask host-managed history. |
| [TokenPilot](https://github.com/khoa412729/TokenPilot/blob/3d50c2786864d8e3a586c1341e8d1385dfaeb0e5/components/tokenpilot/adapters/openclaw/src/context-stack/request-preprocessing/root-prompt-stabilizer.ts) (MIT) | UE-04: separate stable prompt prefix from volatile metadata before inference; retain a stable read path, group lifecycle changes instead of repeatedly invalidating cache. Host-adapter implementation needs request control; apply insight to controllable context only and compare existing fresh/resumed paths, not an OpenClaw runtime or rewrite of platform instructions. |
| [paritok-4b-v1](https://github.com/Paritok-official/paritok-4b-v1/blob/f4c03320c1a3042903c6276542c554c1b02ae2e5/paritok/pipelines/tool_discovery.py) + [compression](https://github.com/Paritok-official/paritok-4b-v1/blob/f4c03320c1a3042903c6276542c554c1b02ae2e5/paritok/pipelines/compress.py) (Apache-2.0) | UE-01/04: discover relevant full schemas and avoid repeated transformations for identical source; existing focused discovery and pinned receipts cover the controllable case. Consider additional measured catalog selections, not a proxy/account credential route, 4B compressor or mandatory schema stubs. |
| [swe-pruner](https://github.com/Ayanami1314/swe-pruner/blob/96171b5f3ecaf89745cbeb436c8893b57f3400bd/swe-pruner/src/swe_pruner/prune_wrapper.py) (MIT) | UE-01: task-conditioned line scoring/chunking for code. Compare deterministic known symbols/ranges first; model-based pruning is a research candidate with model/runtime and omitted-context correctness costs. No lossy authoritative source replacement. |
| [llmlingua](https://github.com/microsoft/LLMLingua/blob/2c6af3f84b9a8f85d6b0903ec13dbed26b7dccf8/llmlingua/prompt_compressor.py) (MIT) | UE-01: token-level learned compression with context allocation; retain reference for optional nonauthoritative prose after checking exact facts and full-source availability. No model install or required instruction compression. |
| [acon](https://github.com/microsoft/acon/blob/d63f9ae18959dc7215ff62899c94c5e8c56847ae/experiments/prompt_optimizer/unified_compress_update_observation_prompt.py) (MIT) | UE-01/05: derive useful compression changes from actual full-success vs reduced-failure differences. Use ordinary existing output/tests and fix lost information if found; do not run a separate optimizer/training pipeline. |
| [Ares](https://github.com/UCSB-NLP-Chang/Ares/blob/ddbc968d0b5cc60eb66cad63a176171af714cecb/ares/router.py) (MIT) | UE-03: compare minimal sufficient reasoning by step and task, including total outcome/rework; the router is built for configurable model inference and needs training/model control. Keep owner-selected model/effort and actual paired measurement, not automatic override. |
| [mantis](https://github.com/khoa412729/mantis/blob/e1c1cce7d2119c0727f498edf57a4dc3d38a518d/src/diff.ts) + [benchmark caveats](https://github.com/khoa412729/mantis/blob/e1c1cce7d2119c0727f498edf57a4dc3d38a518d/bench/RESULTS.md) (MIT) | UE-02/05: stable element references, report actual changed/removed/added state after interaction, fresh full state when reference invalid or insufficient. Review existing Universal HCI/browser/device receipts when authorized real GUI workload exists; no replacement browser/runtime or fixed upstream diff budget. |
| [Tarsier](https://github.com/khoa412729/Tarsier/blob/f548f9d1afb37edcce1d814a40939a83f47643d4/tarsier/core/elements.py) + [desktop backends](https://github.com/khoa412729/Tarsier/blob/f548f9d1afb37edcce1d814a40939a83f47643d4/tarsier/core/desktop.py) (MIT) | UE-02/05: compact semantic accessibility state with actionable roles, labels and identifiers; compare existing GUI structured/native/screenshot routes on equivalent task. Preserve necessary state, geometry and visual fallback; no cross-platform stack install. |
| [OmniParser](https://github.com/microsoft/OmniParser/blob/a25511420c0785b4d1b92c0809aabf29cbb01285/util/omniparser.py) | UE-02/05: screen region grounding when accessibility/DOM is insufficient; actual detector/caption dependencies and visual accuracy must be measured. Root LICENSE in this fork is CC BY 4.0; README describes MIT current weights and older AGPL detector variants; check component-specific terms before any code/weights reuse. Reference only. |
| [awesome-agent-context-compression](https://github.com/YerbaPage/Awesome-Agent-Context-Compression/blob/2b5f32ac4da91ee23dd02146e3e3a05ba13a79cd/README.md) (MIT) | UE-00/01/04/05: classify observation, trajectory, reasoning, memory and representations; identify targeted effectiveness studies and missing evidence, not a new workflow or benchmark obligation. |

**Adoption order within existing work:** (1) exact on-demand search/retrieval over retained evidence (implemented below), (2) broader measured high-volume output and discovery classes, (3) stable-prefix/session comparison using recorded provider counters, (4) relevant real visual/semantic state comparisons using existing device routes and independently verified effects, (5) owner-selected reasoning comparisons when available. Learned compression and host-level masking remain candidates where supported, not dependencies. Do not repeat completed trials for inventory purposes. No third-party code/weights imported; no new runtime, proxy, index database, scheduler, policy, quota, or mandatory gate.

## Measurement for the comparison

| Metric | Evidence / interpretation |
|---|---|
| Useful outcomes | Same requested result and relevant correctness/effect verification; count completed results, failures and rework. |
| Provider model usage | Model/effort, actual input/output/cached tokens and model requests where exposed. Label scope, session and source; avoid double-counting cache and total fields. |
| Subscription allowance | Meter before/after and measurement window if available, attributed only when defensible. Distinguish actual usage from remaining allowance and time-window resets. |
| Execution overhead | Actual tool calls including support/failed calls, returned UTF-8 bytes, waits/polls, wall time and retries where recorded; not equivalent to provider tokens. |
| Quality and friction | Verified correctness, user corrections/intervention and actual completion. Do not treat reduced effort alone as success. |

Record comparable baseline/candidate values, change and evidence provenance; unavailable stays unknown, estimates stay labeled. Compare absolute and relative results only within the same units and context. The target is improvement in completed work and resource efficiency, not an invented percentage or fixed threshold.

## POCO Debian resume comparison — 29 December 2026

Reconstructed the Usage Economy handoff for the completed [Debian recheck, PR #110](https://github.com/khoa412729/Fundamentals/pull/110). Used the existing POCO Debian checkout through Desktop Commander and verified all three source blobs against [`4dc2707`](https://github.com/khoa412729/Fundamentals/commit/4dc27077749abf4df9305014b7d22ba35fa85b2e). The comparison ran on the device from local Git objects. Both routes were read-only.

| Observed metric | Separate section reads | Batched selected lines |
|---|---:|---:|
| Desktop Commander calls | 3 | 1 |
| Local Git blob reads | 3 | 3 |
| Process output retrieval calls | 0 | 0 |
| Returned receipt payload, UTF-8 bytes | 8,286 | 6,454 |
| Time from tool request to response, one sample | 14.74 s across 3 serial calls | 4.07 s |
| Verified source sections and required lines | 3 sections, all 13 required lines | 3 sections, all 13 required lines |

The separate reads returned complete sections. The batched command preserved the commit, path, blob and section heading for each source, and selected the exact lines needed for this handoff. Parsed both results and compared those fields and all 13 lines verbatim. Each command exited 0. Output decreased by 1,832 bytes (22.1%) and the batched command removed two tool calls. The byte count covers the three JSON receipt lines including their prefixes and line endings. The timing includes the Desktop Commander round trip and comes from one serial comparison.

Shared readiness checks and trial setup are outside the two measured routes. One hash-check preflight failed and took a start and output read. The first comparison attempt also failed in the client-side byte counter, so the corrected comparison reran its first read. Include this overhead when evaluating a one-off use. The measured routes made no provider calls. Tokens, billed usage, and subscription allowance were unavailable for this comparison.

### Resume from the verified checkpoint

- **Authority.** Keep the owner's manual session switch, current scope, and existing peer autonomy. The selected peer lines cover on-demand consultation, no recursive calls, turn ownership and no added limits. [Peer communication at the tested commit](https://github.com/khoa412729/Fundamentals/blob/4dc27077749abf4df9305014b7d22ba35fa85b2e/AGENTS.md#peer-communication)
- **Reconcile.** Keep all five numbered handover steps. Check actual state and reconcile pending effects before any retry, then record and verify the next checkpoint. [Handover protocol at the tested commit](https://github.com/khoa412729/Fundamentals/blob/4dc27077749abf4df9305014b7d22ba35fa85b2e/agent-harness/operational/PORTFOLIO.md#5-handover--resume-protocol)
- **Reuse.** PR #110 merged at `4dc2707` and its [main CI](https://github.com/khoa412729/Fundamentals/actions/runs/52471285724) passed all five checks. The POCO Debian telemetry is already verified for the recorded windows. Continue with new evidence and expand to the precise source section if the task or state changes. [Debian telemetry at the tested commit](https://github.com/khoa412729/Fundamentals/blob/4dc27077749abf4df9305014b7d22ba35fa85b2e/agent-harness/resource/USAGE-ECONOMY.md#poco-debian-recheck--29-december-2026-1415-ict)

Use these three references together when continuing this checkpoint. In a reachable checkout, resolve the source revision once and group the selected Git reads in one shell call. Check the current project state before relying on the pinned material for a later task. The selectors here were specific to the Debian recheck. The trial verified equivalent deterministic reconstruction of the required evidence, and a peer's live continuation at an actual usage limit remains to be observed. Zenny was still offline at the trial's device check.

## Local-first device execution — 29 December 2026, 15:07 ICT

Owner approved local native shell/runtime or Desktop Commander Local MCP as the default on the intended device; RDC Remote only when a local route cannot reach, execute or verify the task. Cloud-only clients still use the existing Remote bridge where needed. The rule is preference in agent instructions, not a hardcoded gate or a guarantee about provider billing.

- Shared [AGENTS.md](../../AGENTS.md) and POCO/HCI skills updated, along with the ChatGPT instruction reference copy; actual ChatGPT/Claude cloud account settings were not edited.
- Applied the same marked block (append-only, prior bytes preserved) to global Codex and Claude instructions in POCO Android native, POCO Debian, and Zenny Windows; all six files verified. Debian shared skill checkout fast-forwarded to bef1fd5; Zenny existing HCI skill received the local-first block without replacing its previous content.
- Fresh Codex `debug prompt-input` diagnostics on all three environments positively matched the marker without publishing the prompt or requesting model inference. Claude instruction files verified, but fresh Claude inference/loading and fallback behavior were not tested.
- Post-change natural read-only tests: Android Codex chose native `stat` on POCO and obtained 56 bytes, exit 0 (14.55s); Zenny Codex chose native PowerShell and obtained 848 bytes, exit 0 (18.34s). No remote tool invocation inside either agent turn. Previously explicit Local MCP call worked; unprompted file tests chose shell. Outer ChatGPT test orchestration used RDC Remote and no usage delta was measured. Model receipts Android input 34,804 / cached 26,682 / output 67; Windows input 44,650 / cached 34,404 / output 85. Local does not mean free model inference.
- Existing nonblocking Chrome certificate and Windows unrecognized config setting warnings remain; no approvals, MCP servers, credentials, settings, APK or runtime changed.

## UE-01 — Dot Code Mode projection trial (29 December 2026, 15:18 ICT)

Chip continued the owner-approved roadmap on the same three-question [pinned read-only workload](#same-task-for-the-claude-code-comparison). No external coding agent, device command, provider API or additional subscription was used. Two GitHub connector reads of [the exact file at 157bc13](https://github.com/khoa412729/Fundamentals/blob/157bc1316fb4d2ee1a63a240e4c11f4839ac62b8/agent-harness/resource/USAGE-ECONOMY.md) returned identical text and blob `ea90487285665654f9e0ccaae8ad03e420d6eb80`. Code Mode held the full response in the native execution block and returned selected exact source lines with their line numbers and source identity.

| Metric | Full payload equivalent | Projected receipt |
|---|---:|---:|
| UTF-8 bytes of serialized JSON | 29,770 | 2,740 |
| Three required facts retained | 3/3 | 3/3 |
| GitHub reads (actual, one per arm) | 1 | 1 |

The serialization used `{ref,path,blob,content}` for the full document and `{ref,path,blob,selected:[{line,text},...]}` for the projection, with compact JSON and no added whitespace. The exact selected 1-based lines were 37, 39, 45, 48, 87, 89, 158, 165, 167, 169 and 171; compare verbatim against the immutable revision. The retained facts are: CI receipt reduction 2,693 bytes with exact job/step IDs, names/status/conclusions, head SHA and timestamps and five successful commands per run; Debian handoff reduction two connector calls and 1,832 bytes with 13 exact lines; Claude continued from the checkpoint but a real usage-limit switch remained untested. All three assertions matched the source.

This is a 27,030-byte (90.80%) reduction in the *defined serialized payload*, not a live full-output versus focused model-turn A/B: the full payload was reconstructed in code and not returned to the model. The first read included exploratory selector output; that overhead is outside the byte comparison, as are outer tool wrappers, prompt, inference and result delivery. Actual Dot model call, token and allowance deltas were unavailable. Do not compare these bytes to Duet token counters or infer subscription savings. The practical reusable pattern is to keep full authorized source inside the existing code execution block, project evidence with exact source pins and selector verification, and expand only when the task requires it. Reuse selectors only with the same immutable revision; no new runtime or policy.

## UE-01 / UE-02 — Reusable pinned Git context receipts (29 December 2026)

Implemented [git-context.mjs](git-context.mjs) in the existing resource utility: resolve a commit once, read unique paths in one Git batch, verify Git blob hashes, and return requested exact lines or a textual Markdown heading range with source identity. Multiple selectors on the same path reuse one checked object. This is on-demand native execution, not middleware, a model call, a new runtime, or a fixed context budget. The complete source remains accessible; use the full current AGENTS and additional context when needed. No mutable worktree reads or side effects are coalesced.

Actual read-only comparison on the GitHub checkout at [5863ca0](https://github.com/khoa412729/Fundamentals/commit/5863ca00edab0b15537277839b03fed60feb1f39), after PRs #115 and #116. The task was reconstructing current Usage Economy direction, relevant economy guidance, portfolio cross-track ownership and handover, and measurement definitions. Baseline resolved the current commit once and ran git rev-parse and git show for each of four unique paths; candidate resolved once and used git cat-file --batch. Independently compared all six receipts with exact source lines and blob IDs.

| Metric | Separate full source reads | Batched selected receipt |
|---|---:|---:|
| Git subprocesses (including source resolution) | 9 | 2 |
| Unique source paths | 4 | 4 |
| Serialized UTF-8 JSON payload, including final newline | 95,712 | 13,140 |
| Required exact source lines retained | 71/71 | 71/71 |
| One local timing sample, including candidate Node launch | 56 ms | 190 ms |

The candidate removed 82,572 bytes (86.3%) and seven Git subprocesses (77.8%), but was slower in this one local sample. The full baseline payload was assembled in the comparison code; neither arm was a full provider-turn A/B. Checkout, script development, tests and comparison orchestration are outside these scoped counters. The comparison code made no provider calls; model tokens and allowance delta were not observed. This complements, rather than repeats, the previous Dot projection trial: the implemented reusable route operates on a real Git checkout and groups different selectors on the same pinned blob.

Reproduce at the pinned commit using the current script and the following selected ranges (one-based inclusive; pin these ranges to this commit):

| Path | Required ranges | Git blob |
|---|---|---|
| AGENTS.md | 52–63 | a869d78808bd3a43f7034a1ab879ca8086584196 |
| ROADMAP.md | 15–27 | aa5c9d82d62759281f36f91e63c2b777777746bd |
| agent-harness/operational/PORTFOLIO.md | 28–40; 135–143 | 340b6798aca6f23614e8e506d6149a264fdee8d3 |
| agent-harness/resource/USAGE-ECONOMY.md | 172–183; 229–240 | 8e78d65a5ef666d5ea084bc233596cf721acfa09 |

The [Node tests](git-context-test.mjs) cover repeated path selection, actual Git hashes, exact Unicode and CRLF lines, empty and large blobs, changed worktree ignored, missing/non-UTF-8 inputs, missing/ambiguous heading, and invalid range. Full reads are available via the explicit wildcard selector; no POC 8-call or 4,096-byte cap is inherited. Adoption is optional in the current [resource README](README.md#on-demand-git-context-receipt) and shared instructions; CI exercises the utility.

**UE-00 continuation:** #115 and #116 were merged, and both pull-request and main-push workflows completed successfully: [115 PR](https://github.com/khoa412729/Fundamentals/actions/runs/52480159436), [115 main](https://github.com/khoa412729/Fundamentals/actions/runs/52480243636), [116 PR](https://github.com/khoa412729/Fundamentals/actions/runs/52480391236), [116 main](https://github.com/khoa412729/Fundamentals/actions/runs/52480552206). The current cloud checkout had zero local Codex JSONL session files in the default session directory when queried; current turn model calls, cache/input/output and allowance remain unknown. Desktop Commander reported POCO online and Zenny offline. This does not establish the status of an individual device CLI or provider session. Do not restart the closed projects or re-run the earlier telemetry baselines merely to fill these gaps.

## UE-00 / UE-01 / UE-02 / UE-05 — Live adoption and prompt-source trace (29 December 2026)

[PR #117](https://github.com/khoa412729/Fundamentals/pull/117) merged at [46e4797](https://github.com/khoa412729/Fundamentals/commit/46e47974c03599bc19f74f39837b954f0fbbe1c4). GitHub main, the reviewed PR tree and verified local tree matched exactly (`7eade8a27dfef81bf04b93277f417bc5fff48967`); [PR CI](https://github.com/khoa412729/Fundamentals/actions/runs/52523460432) and [main CI](https://github.com/khoa412729/Fundamentals/actions/runs/52523552678) passed. PR verify ran all six commands (five pre-existing and the new focused Node test).

**POCO live adoption.** Existing Remote Desktop Commander bridge reached the Debian shell; the cloud client had no direct device shell. The device's runtime skill context was read first. The checkout was initially clean on main at bef1fd5, then fast-forwarded to 46e4797. Because the shared checkout is sparse, the two new script files were extracted from the exact Git commit to a temporary directory, tested using existing Node 18.20.4, then removed. Both test cases passed on the device. One native batch read current AGENTS economy guidance and Usage Economy measurement definitions; a separate deterministic Git read verified the blob and all 24 returned lines in two receipts. Actual result: 3,609 JSON UTF-8 bytes, two Git subprocesses, 24/24 requested lines, clean checkout after operation, exit 0. The bridge operation required one process start and one output read (8.12 s process runtime); skill loading and readiness were two additional starts. This is a new real execution, not a device UI fixture or inference benchmark. The existing core readiness response reported 6.0.1-poco/144; no installation or version acceptance was performed in this work. APK, runtime and permissions were not changed.

**UE-00 new coverage:** POCO Debian local Codex logs had seven files but no new token-count snapshots at or after 07:15 UTC on 29 December (14:15 ICT, the earlier audit cutoff); no usage may be inferred from absent rows. Zenny was offline. The cloud CLI `codex debug prompt-input` failed before rendering in both tested directories with read-only filesystem error; no model calls were started by the diagnostic. A new POCO Debian Codex App Server read at approximately 19:52 ICT succeeded: existing ChatGPT account type and both 300-minute and 10,080-minute allowance windows were returned by `account/read` (no token refresh requested) and `account/rateLimits/read`, without starting a thread or model turn. The account-specific percentages and reset times are private; one current snapshot cannot establish a delta, cross-client account identity, or savings attribution. The existing server subprocess was terminated after the read.

**Fresh Codex prompt-source diagnostic, POCO Debian.** The noninteractive shell missed Codex on PATH for the first attempt; the existing executable was located from the login-shell environment or installed path. A successful second batch rendered the same fixed diagnostic prompt in the home directory and the Fundamentals checkout at 46e4797, with the current CLI configuration. No provider inference or actual user task was dispatched. Only item types/roles, aggregate serialized sizes and repository/global instruction markers were returned; full prompt content was not published.

| Observed diagnostic field | Home | Fundamentals checkout |
|---|---:|---:|
| Rendered JSON stdout bytes | 56,726 | 69,859 |
| Items | 7 | 7 |
| Additional-tools item, compact UTF-8 JSON bytes | 20,399 | 20,399 |
| Instruction-bearing user item, compact UTF-8 JSON bytes | 1,835 | 14,970 |
| Repository AGENTS and Usage Economy markers present | No | Yes |
| Local-first instruction marker present | Yes | Yes |

The scoped stdout difference is 13,133 bytes; the instruction-bearing item grew by 13,135 bytes. Additional-tools metadata was unchanged, and the other developer message items totaled 27,975 bytes in home and 27,973 in the checkout (compact item serialization). Different cwd scopes deliberately load different instructions; these are not equivalent task contexts, nor a recommendation to skip instructions or move out of the repository. The diagnostic does not measure model tokenization, cached tokens, billing, server-added context, history or model requests. It isolates actual tool metadata and repository-instruction overhead that must be distinguished from later retrieval output.

**Code Mode tool-schema economy.** At the current cloud surface, an actual broad GitHub tool inventory contained 89 descriptions. The six operations required for the completed PR publication sequence (create branch, tree, commit, update ref, create PR, merge PR) were selected by exact names in the same execution block. All six descriptors matched the broad inventory verbatim.

| Observed serialized metadata | Broad inventory | Exact required operations |
|---|---:|---:|
| Descriptors | 89 | 6 |
| UTF-8 JSON bytes | 110,590 | 8,430 |

The reduction is 102,160 bytes (92.4%) in the two defined serialized arrays, not observed provider tokens. The compared arrays were constructed in one Code Mode block; only the compact comparison receipt was returned. No provider or connector request was issued by the comparison itself. In the actual task broad inventory discovery had produced an oversized/truncated response; direct exact schema discovery was sufficient for publication. Adopt [focused tool discovery](README.md#focused-tool-discovery-in-code-mode) for known operations, widening when uncertain. This is distinct from the initial `additional_tools` prompt item: it reduces avoidable *retrieved* schema output, not the automatically injected client schema.

UE-03 remains open for owner-selected comparable model/effort runs. UE-04 has a fresh-source comparison but no new resumed-session or cache-token comparison; the real quota-driven handoff remains unobserved. These gaps do not prevent the live adoption above. The pinned Claude Code workload remains open until a legitimately available session can run it without automatic model/account switching.

## UE-00 / UE-04 / UE-05 — Reusable session usage audit (29 December 2026)

Implemented the on-demand [session-usage.py](session-usage.py) utility in the existing resource module, using the native Python standard library and existing local JSONL usage records. It replaces repeated ad hoc aggregation with a reproducible, metadata-only receipt. It deduplicates Claude assistant rows by latest timestamp/message ID, reports completed and provisional/incomplete counts separately, and retains Codex cumulative and last-usage snapshots without summing cumulative events or inferring model calls. The optional Codex `cache_write_input_tokens` counter was actually present in this device's schema and is retained when observed; it is not assumed additive to total input. The tool returns no prompts, local paths, session/message IDs, account details, or rate-limit values; it creates no monitor or provider call. Optional UTC-normalized windows filter the observed records, not cumulative token deltas. [Seven focused tests](session-usage-test.py) cover duplicate streams and session files, time boundaries, provisional/invalid/missing counters, optional cache writes, and cumulative decreases.

**Live POCO Debian:** main clean at [a7d5f01](https://github.com/khoa412729/Fundamentals/commit/a7d5f01ead9ec58c784e81a55ac089175de9cf5f), including the independent POCO documentation update. The candidate was fetched without switching the checkout and the two scripts were extracted to a temporary directory at exact commit [4c8bdf3](https://github.com/khoa412729/Fundamentals/commit/4c8bdf398ba967bba36df39b7a8af3bc36bb3519). All seven tests passed locally and again on the device; the same batch ran real logs, returned the compact JSON receipt, removed the temporary files, and confirmed the main checkout remained clean, exit 0. Transport: one process start plus one output read for the live test/audit batch, 4.94s process runtime. Earlier skill/readiness/schema inspection and development are separate overhead. This validates the new utility against real evidence rather than repeating the prior audit as a new result.

| Historical coverage | Observed |
|---|---:|
| Claude JSONL files / usage rows | 16 / 1,364 |
| Duplicate Claude message rows removed | 921 |
| Completed Claude messages (9 recorded sessions) | 443 |
| Invalid JSON rows | 1 |
| Codex JSONL files / token-count events | 7 / 146 |
| Distinct Codex cumulative snapshots | 143 |
| Repeated cumulative snapshots | 3 |
| Codex events with both cache-write counter fields present | 146 |

The Claude totals exactly match the prior independently verified audit: 986 ordinary input, 2,074,995 cache creation, 81,322,102 cache reads, 361,192 output. Codex latest cumulative snapshot also matches prior evidence: input 162,634 (cached 150,767), output 451 (reasoning 10), total 163,085, cache-write counter 0. These are validation cross-checks, not new provider consumption. In the cloud checkout the default Codex root existed but had zero JSONL files; Claude root was absent. The utility correctly returned null usage totals rather than zero inferred provider usage.

### New historical first/latest session observations

The following sums pair one earliest and one latest observed row **within the same recorded session**; include only sessions with two usable distinct rows. Codex uses provider-reported last-usage fields, not cumulative deltas; Claude uses completed assistant message records. These are different provider schemas, not directly interchangeable.

| Codex, six paired sessions | Earliest observed sum | Latest observed sum |
|---|---:|---:|
| Input tokens | 101,313 | 331,237 |
| Cached input (subset of input) | 61,056 | 328,366 |
| Provider cache-write field | 0 | 0 |
| Output tokens | 803 | 1,932 |
| Reasoning output (subset of output) | 31 | 113 |

Latest paired input was 3.27 times earliest paired input; cached share grew from 60.26% to 99.13%.

| Claude, seven paired sessions | Earliest observed sum | Latest observed sum |
|---|---:|---:|
| Ordinary input | 14 | 16 |
| Cache creation input | 216,763 | 12,135 |
| Cache read input | 186,695 | 817,449 |
| Total input (sum of the three fields) | 403,472 | 829,600 |
| Output tokens | 2,001 | 6,197 |

Latest paired Claude input was 2.06 times earliest; cache creation was 5.60% of its earliest paired sum while cache reads were 4.38 times the earliest paired sum. The historical records are not matched tasks, may begin/end mid-session, and output lengths differ. Neither table establishes that a reset would improve the same task, that caching lowers the user's allowance by a given amount, or that any model was more efficient than another. They demonstrate why repeated input and cache-read/create must be measured separately from useful work. Actual model request count and subscription allowance were not recovered from the log schema and remain unknown for these paired records.

Adopt the [on-demand audit recipe](README.md#on-demand-session-usage-audit) in the existing resource module for future matched workload comparisons and handoffs. No additional monitoring process, policy, session-reset requirement, model change, or account switching. UE-03 and a truly matched fresh/resumed task remain separate comparisons.

## UE-01 / UE-02 / UE-03 / UE-04 / UE-05 — Actual same-config Codex read-only comparison (29 December 2026)

Continued independently of device development using existing POCO Debian Codex CLI 0.179.0 and the owner's existing configured model/effort (`gpt-6.3-astra`, high). No model/account flag override or settings change; no new scheduler/runtime. The existing checkout was clean at [a7d5f01](https://github.com/khoa412729/Fundamentals/commit/a7d5f01ead9ec58c784e81a55ac089175de9cf5f) throughout the trials. The source is the same public immutable document used for the previous Duet comparison, [157bc13](https://github.com/khoa412729/Fundamentals/blob/157bc1316fb4d2ee1a63a240e4c11f4839ac62b8/agent-harness/resource/USAGE-ECONOMY.md), blob ea90487285665654f9e0ccaae8ad03e420d6eb80.

**Design.** One fresh CLI thread answered the three pinned questions using the existing checkout. A second turn resumed that exact thread (thread identity matched) with the identical prompt; the prompt allowed reuse of source evidence already verified in the same thread. A third, fresh thread used the same question plus an independently verified source receipt, instructing the agent to expand the source if needed. All three used the existing configured model/effort, CLI read-only sandbox and JSON event output. The prior Duet work asked the model to supply its own usage if available; this run explicitly obtained telemetry from CLI events instead. It is therefore a matched useful-answer repeat for the two Codex fresh variants and the Codex resumed variant, not a randomized fresh/resume test on a new unrelated assignment or an exact cross-provider prompt/effort comparison.

The third trial prepared the receipt with [git-context.mjs](git-context.mjs) from the existing checkout, reading exactly L37–48, L87–110 and L158–171 of the pinned file. One Git object read produced 50 selected source lines, verified blob, 7,085 UTF-8 JSON bytes; two Git subprocesses plus one script-extraction Git subprocess, 0.322 s preparation. No provider model call was needed to prepare the receipt. The existing durable device-job interface executed the trials; the outer bridge collected final job outputs. All three exited 0, no failed/error events, checkout remained clean, configuration was unchanged. A metadata-only log read then confirmed three recent turn_context rows across two session files, all reporting gpt-6.3-astra/high. No retry or additional forced model trial was made.

**Correction (29 December, later metadata audit):** the original report treated the resumed thread's cumulative snapshot as that turn's standalone usage. The table below is corrected to per-turn deltas, independently reconciled using the [turn-boundary audit](#ue-00--ue-04--ue-05--turn-boundary-cache-attribution-29-december-2026). The fresh and focused fresh values and independently verified answers/timings did not change. The earlier uncorrected results remain in Git history.

| Reconciled CLI turn result | Fresh | Same thread resumed | Focused fresh |
|---|---:|---:|---:|
| Input tokens | 50,247 | 24,179 | 21,136 |
| Cached input tokens (subset) | 40,973 | 18,609 | 9,344 |
| Noncached input remainder (input minus cached) | 9,274 | 5,570 | 11,792 |
| Cached input share (derived) | 81.54% | 76.96% | 44.21% |
| Provider cache-write field | 0 | 0 | 0 |
| Output tokens | 750 | 428 | 422 |
| Reasoning output (subset) | 0 | 8 | 10 |
| Completed user turns | 1 | 1 | 1 |
| Completed command_execution items | 2 | 0 | 0 |
| Completed generic tool_call items | 2 | 0 | 0 |
| Verified public answer facts | 3/3 | 3/3 | 3/3 |
| Words (whitespace-separated, Markdown link labels retained) | 130 | 130 | 136 |
| CLI wall time (s) | 31.54 | 21.33 | 20.33 |
| Native receipt preparation (s) | — | — | 0.322 |
| Scoped total duration (s) | 31.54 | 21.33 | 20.652 |

Facts were checked independently against the immutable source: CI receipt removed 2,693 bytes while preserving two exact receipts, fields and successful Node verification; POCO resume removed two connector calls and 1,832 bytes, retaining thirteen required lines; Claude continued from a checkpoint and the real usage-limit-triggered handoff remained untested. All three replies cited the correct source and remained under 150 words. Generic tool-call items may be another representation of command execution, not four independently established tool invocations. Completed user turns are not a model-forward-pass count; model request count and API retries were not exposed separately. CLI counters are actual provider-reported usage for these turns, not byte estimates. Fresh thread does not imply cold provider cache. Timing excludes outer bridge, preflight, design, and independent answer verification; focused duration includes measured local script preparation.

**Corrected result.** The resumed turn avoided all completed tool items and was 32.4% faster than fresh; standalone input fell 51.9%, uncached remainder fell 39.9% and output fell 42.9%. The focused fresh turn preserved all three outcomes without completed agent tool items, reduced total input 57.9%, cached input 77.2%, output 43.7% and scoped time 34.5% versus ordinary fresh. Its noncached remainder rose 27.2%. Relative to the resumed turn, focused fresh input was 12.6% lower but uncached input was 111.7% higher. The best observed route depends on the relevant usage weighting, which is unknown for subscription allowance. Do not assume a new session is cheaper than useful retained context. Corrected combined experiment usage was 95,562 input (68,926 cached subset, 26,636 noncached remainder) and 1,600 output across the three completed turns; receipt preparation made no model calls. The trial was sequential, with different cache warmth and one sample per arm. No universal saving, randomized causal conclusion, or blanket reset policy follows. A post-trial read-only POCO Codex App Server meter query around 20:17 ICT also returned the two 300-minute and 10,080-minute windows with the same reported reset times as the earlier 19:52 ICT snapshot; utilization increased over the interval. Exact percentages remain private. There was no per-arm meter snapshot, and other concurrent client usage/account overlap were not isolated, so the observed interval delta cannot be attributed to these three trials or to the focused method. No model turn was created by the metadata read.

**UE-03 cross-client observation:** the existing owner-supplied fresh Duet report had the same three verified facts with 1,094,309 input and 4,380 output; ordinary fresh Codex here reported 50,247 input and 750 output. The two surfaces, provider accounting, starting contexts, effort/model and telemetry instructions differ; the numbers are descriptive only and do not attribute the difference to model selection or establish allowance savings. The owner-selected model/effort and Claude Code matched comparisons remain open rather than auto-switching.

**Adoption:** use a verified focused source receipt when the task can be answered from selected immutable evidence, expanding whenever required. Do not omit applicable instructions, assume cached context is cheaper, or automatically reset/switch sessions. For known repeated questions, distinguish reduced tool/elapsed overhead from increased model input. This is actual turn-level evidence for the existing context utility, not a new routing policy or context cap. Real quota-triggered handoff, other workload classes, model/effort-controlled comparisons and attributable subscription-allowance savings are still open.

## UE-01 / UE-04 / UE-05 — Retained context delta across real checkpoints (29 December 2026)

Extend the existing [Git context utility](README.md#reuse-a-retained-prior-receipt) with optional `--prior receipt.json`. The current commit and blobs are still read and verified. For each requested path/selector, exact current line strings are compared with a caller-retained previous full receipt. Unchanged selections carry current source identity/range, the retained prior identity/range, and a selected-line SHA-256; changed/new/unavailable selections carry full current text. The existing full-receipt command is unchanged. `materializeContext` reconstructs the ordinary verified current receipt from the delta and the prior receipt, checking range, identity and digest. Missing/malformed prior data yields full text; missing/tampered retained lines at reconstruction require a full current read, not guessed content. There is no new cache daemon, authorization layer, mandatory context limit, or automatic session reset.

**Actual paired Git checkpoint task.** Reconcile the already-completed Usage Economy handoff between [5417658 (#119)](https://github.com/khoa412729/Fundamentals/commit/541765892284994da68f5f94cb8eece459335987) and [987137d (#120)](https://github.com/khoa412729/Fundamentals/commit/987137d099ef93194d70ea31d5a1e081daddcfca). Use seven task-specific selections across four files:

| Source | Selector at both pins | Delta |
|---|---|---|
| AGENTS.md | Usage economy heading | reuse (same blob) |
| ROADMAP.md | Cross-track direction heading | full (changed) |
| operational/PORTFOLIO.md | Cross-track direction heading | full (changed) |
| operational/PORTFOLIO.md | L135–143 (handover protocol) | reuse (changed containing blob; equal selected lines) |
| resource/USAGE-ECONOMY.md | L172–183 (workstream status) | full (changed) |
| resource/USAGE-ECONOMY.md | Measurement for the comparison heading | reuse (changed containing blob; equal selected lines) |
| resource/USAGE-ECONOMY.md | Handoff heading | full (changed) |

The full current control and the delta candidate used the same current pin and selectors. The prior full receipt was prepared once for the controlled comparison, retained in a temporary directory, then the current delta was materialized and deep-equality checked against the ordinary full current receipt. Identical reconstructed source commits, blob IDs, ranges, request ordering and 78/78 lines. Three selections (33 exact lines) were reused; four were included in full.

| Metric | Full current | Current delta with prior retained |
|---|---:|---:|
| UTF-8 JSON bytes including stdout newline | 16,777 | 11,273 |
| Git subprocesses | 2 | 2 |
| Required selected lines available after reconstruction | 78 | 78 |
| Local cloud CLI wall time (one sample) | 159 ms | 200 ms |
| POCO Debian CLI wall time (one sample) | 304 ms | 337 ms |

The delta removed 5,504 bytes, 32.8%, from the already-focused current payload, on both environments. Reconstructing took 3.43 ms on cloud and 18.39 ms on POCO in the measured samples. The previous receipt cost 16,009 bytes to prepare (236 ms cloud, 3,864 ms POCO). If it must be recreated/emitted just for this comparison, previous-plus-delta is 27,282 bytes, 62.6% more than the ordinary full current receipt. Thus use the option only when the exact earlier source selection is actually retained and useful; otherwise ordinary focused reads are the direct route. All timings are samples including CLI startup; no latency gain is asserted. No provider inference was dispatched for the comparison; the receipt bytes are not provider tokens or subscription savings.

**Live verification:** the device remained on clean main at 987137d; the candidate [c581a2d](https://github.com/khoa412729/Fundamentals/commit/c581a2d8e3ac96cf67d1b1eb5e1e90fd56a561f4) was fetched without changing the checkout and extracted to a temporary directory. All three Node tests passed on the cloud checkout and on POCO Debian (including changed/shifted headings, tampered prior, unavailable prior, exact reconstruction, and existing source checks). The device reproduced the exact byte counts and line equivalence, then removed temporary files, exit 0. The device's existing Claude CLI read-only auth status returned logged_in=false, exit 1, so the fresh Claude Code comparison remains unavailable there; Zenny was offline. No sign-in, model/account change, device UI task or runtime change was made.


## UE-02 / UE-05 — Batched POCO job status reconciliation (29 December 2026)

The owner restored ADB, verified green runtime readiness and asked to defer Claude. Main was [88f43a4 (#121)](https://github.com/khoa412729/Fundamentals/commit/88f43a4f11deef0e6a6ace458786af2da143f86f), clean on POCO Debian; the existing skill context and native job commands were used through the authorized Remote Desktop Commander bridge. No workload was started, stopped, replayed or removed via job commands for the comparison, and no Android foreground or runtime changed.

**Actual workload:** reconcile the status of all already-ended records in the device's current native job registry. A locally parsed `poco-job list` inventory held 12 records (11 done, one running; identity/effect of the running job was not inferred). For the 11 terminal IDs, the control executed one native `poco-job status ID` per ID. The candidate executed one fresh `poco-job list` and selected those same IDs. The full JSON objects matched exactly for all 11 jobs, including their ID, state, terminal exit, timing, title and other metadata; no rows were missing. The requested status projection retained all nine observed status fields without returning command or cwd content to the model. No raw job IDs, titles, commands, paths or payloads are published.

| Metric | Individual status reads | Bulk list and status projection |
|---|---:|---:|
| Local CLI subprocesses (after shared inventory) | 11 | 1 |
| Local CLI wall time (one sample; excluding projection) | 866.89 ms | 84.06 ms |
| Raw UTF-8 output bytes | 21,169 | 23,142 (includes the running record) |
| Status payload bytes (control raw; candidate compact list + newline) | 21,169 (raw individual status output) | 2,131 |
| Exact full terminal records before projection | 11/11 | 11/11 |

The candidate eliminates 10 of 11 separate status subprocesses (90.9%) and its scoped payload is 89.9% smaller than the raw individual status output. An unprojected bulk list was actually larger than the raw selected individual status outputs. Shared discovery consisted of one inventory read: 23,142 bytes kept locally, 74.56 ms. Including that common read, the comparison is 12 vs 2 native subprocesses, 941.45 vs 158.62 ms before projection. This is a controlled read-only comparison of actual records in one local device batch, not 11 observed separate Remote calls or model turns. No raw comparison payload was sent to the model. No provider inference was dispatched; token and allowance effects remain unobserved.

**Integrated adoption:** added [poco-job-receipt.py](poco-job-receipt.py), a pure on-demand JSONL projection of the existing list, and [usage examples](README.md#on-demand-poco-batched-job-status-receipt). The normal job interface remains available. Explicit ID selection reports missing rows without inferring their status. The receipt is not a new runtime, cache, monitoring, polling or policy service; actual job outputs and application/file effects still use their existing verification routes. Adopt the pattern in the POCO skill and existing CI.

**Candidate live check:** fetched [c68b5c4](https://github.com/khoa412729/Fundamentals/commit/c68b5c4ffdbc914bd19e11895b44d2c0835d9573) on POCO without switching the clean main checkout; extracted the candidate scripts temporarily, ran four focused tests (also four passed locally), and invoked the actual CLI on a new native list snapshot. Its 11 selected terminal rows' nine status fields matched the reference projection exactly, with no missing records, 2,157 serialized bytes including the receipt envelope, vs 22,927 raw list bytes. New sample timings were 76.22 ms to list and 33.48 ms for the projection subprocess. This later receipt measurement is a separate snapshot, not a subtraction from the earlier individual status output. Temporary files removed, main unchanged, clean status, exit 0. No claims about job business effects, provider usage or account-wide savings follow from status equality.


## UE-01 / UE-02 / UE-05 — Pinned copy receipt on live POCO (29 December 2026)

For an actual read-only deployment-reconciliation task, compare the existing POCO runtime copy with the exact committed top-level files in the public POCO `runtime` directory at [ce2e4ee](https://github.com/khoa412729/POCO/tree/ce2e4ee516cfbfb23459394c747017c452ba2b1c/runtime). This covers 40 tracked immediate files, not subdirectories, private configuration, target-only files or installed APK behavior. The local POCO source checkout was clean at a56c6ad with that pin absent; fetch the GitHub main object without switching or altering that checkout. Fundamentals remained on clean [d5f9d03 (#122)](https://github.com/khoa412729/Fundamentals/commit/d5f9d0371cb1d9281559b243bf792cf9c9535009). No development work was reopened, no runtime or APK was changed, and no unrelated private paths were read.

**Actual paired task:** in one native Debian execution reached through the existing Remote bridge, the control listed the pinned tree and directly compared each of the 40 source blob byte strings with the existing corresponding local file bytes. The candidate [git-copy-receipt.py](git-copy-receipt.py) resolved the pin and object format, obtained one Git tree manifest and streamed the local files into Git blob hashes, comparing against expected OIDs without materializing source blob contents. The candidate's 40 path/status classifications exactly matched the independent byte control: 40 match, zero missing/different/read/type errors. Candidate manifest SHA-256: `0f71f41ac3e9ef71795c7ee3f52d7bf1d36b83538372ce6ce865b56331908980`.

| Metric | Direct per-file byte comparison | Pinned manifest + local hashes |
|---|---:|---:|
| Git subprocesses | 41 (one tree + 40 blob reads) | 3 (resolve, format, tree) |
| Git tree manifest bytes | 3,014 | 3,014 |
| Raw Git source blob bytes materialized | 315,992 | 0 |
| Target file bytes read | 315,992 | 315,992 |
| Path/status classifications verified | 40/40 | 40/40 |
| Local wall time (single sample) | 795.87 ms | 32.92 ms |

The candidate used 38 fewer Git subprocesses (92.7%), avoided materializing the full source file contents, and reduced local wall time by 95.9% in this one sample. Its detailed receipt for the same candidate result was 7,627 UTF-8 JSON bytes including newline; the exception-only view with the scope/pin, manifest digest, counts and no anomaly rows was 317 bytes (95.8% smaller; both constructed within the same local execution). These are local subprocess/serialized-byte measurements, not actual individual remote calls, model tokens or subscription consumption. Both direct and hash routes were executed without provider inference; raw source/destination contents stayed on device.

**Implementation and adoption:** the on-demand CLI supports recursive or explicit flat source scopes, exact Git SHA-1 or SHA-256 object format, local streaming hashes, symlinks as link text, explicit missing/type/read/change status, optional exact per-file metadata and a compact exception receipt. It is not a new runtime, quota manager, background monitor, file-copy operation or permission layer. It does not check extra target files, executable mode or running application effects; an apparent difference requires the relevant actual provenance before any repair. Where the question differs, use the existing appropriate native check. Added four focused tests to existing CI and the optional [usage recipe](README.md#on-demand-pinned-copy-receipt) to existing instructions.

**Live verification:** candidate [6602980](https://github.com/khoa412729/Fundamentals/commit/6602980a3c7e33c2ef31729817b0d860d72d2822) fetched from Fundamentals without switching; candidate source and test extracted temporarily. Four tests passed locally and on Debian, and actual candidate comparison passed as above. Both checkout HEADs and clean working status verified afterwards, exit 0. The source-only fetch and temporary tests did not install or change any runtime files. This scoped content verification is not an APK acceptance, a new POCO development phase or a claim about general file integrity under concurrent updates.


## UE-00 / UE-01 / UE-02 / UE-05 — Recorded Codex tool payload audit (29 December 2026)

The owner deferred Claude; inspect only the existing Codex session logs on POCO Debian. Fundamentals clean at [885ceed (#123)](https://github.com/khoa412729/Fundamentals/commit/885ceed8201eba88411192390811d2968b5c1884), existing runtime skill loaded. A schema-only native scan found 9 JSONL files with `response_item` function/custom call and output items. Extend the existing [session-usage.py](session-usage.py) with optional `--codex-tools`, no new monitoring process, account adjustment, session reset or provider inference. The command reads the Codex log root only when selected. It associates request and result by recorded session, family and call ID; ignores parallel tool-event representations; distinguishes duplicated/ambiguous rows, orphan/missing results and missing payloads; returns tool-level numeric aggregates and private-comparison-key repeat counts, never arguments, key values, output content, session/call identities or private paths.

**Actual structured-data comparison:** one native batch extracted candidate [491c501](https://github.com/khoa412729/Fundamentals/commit/491c5019cd406a3b60ed348bf4abdec8b6ff797c) temporarily; the 11 focused tests passed on cloud and POCO. An independent direct enumeration of the selected 266 request/result JSONL rows from the same unchanged nine-file inventory paired 133 request/result identities and directly calculated the same aggregate metrics for all five tool groups, including repeat counts. Candidate matched all five groups exactly; all 133 calls have known input and output payloads and no repeated request/result rows, conflict or unpaired records were observed in this sample. Seven recorded sessions contain these calls. File list, size and mtime were unchanged across the two calculations. Exit 0, device checkout unchanged/clean, temporary files removed. No new Codex turn was launched and no Claude logs were read.

| Actual historical log scope | Observed |
|---|---:|
| Recorded call / paired result identities | 133 / 133 |
| Request payload bytes, defined serialization | 105,211 |
| Result payload bytes, defined serialization | 835,454 |
| Code Mode custom `exec` identities | 127 |
| Code Mode `exec` request / result payload bytes | 104,591 / 828,553 |
| Other function call identities | 6 |
| Other function result payload bytes | 6,901 |
| Largest single recorded result payload | 97,371 B |
| Five largest result payload bytes (sum) | 258,935 B |
| Same-session repeated exact recorded inputs / exact input-output pairs | 0 / 0 |

Code Mode accounts for 95.5% of recorded identities and 99.2% of result payload bytes; the largest five results comprise 31.0% of recorded result bytes. An exact duplicate-input removal would not have helped this observed sample. This does not establish that responses were excessive or that semantic duplicates, polling or retries are absent. A read-only metadata pass on the largest five Code Mode records found a literal `view_image` reference in the largest 97,371-byte result's request, and literal tool-catalog references in two requests with 42,000 and 41,638-byte results. These are static references in recorded input, not proof of which nested operation executed, image token cost, or unnecessary visual detail. The remaining two had no matching known literal references. Existing focused schema discovery already has separate verified evidence; preserve required full observations and images rather than applying blanket truncation or automatic deduplication.

**Projection outcome:** the 266 selected raw JSONL event rows occupied 1,068,079 UTF-8 bytes on disk (including event metadata, recorded input and output); the candidate compact aggregate receipt was 2,126 serialized bytes including newline, 99.8% smaller, preserving all five exact task-specific aggregate groups. Raw logs stayed on device. The direct reference aggregation took 33.13 ms and the candidate CLI including process startup 96.20 ms (one sample; no latency gain claimed). String payloads are UTF-8 bytes and structured values compact sorted-key ASCII-escaped JSON bytes. These are reproducible payload measures, not actual transport bytes, model context tokens, forward-pass count, or subscription allowance. A recorded Code Mode call can represent multiple underlying tool operations; those counts remain unknown. No causal inference about the user's subscription allowance is supported.

**Adoption:** add the optional [diagnostic recipe](README.md#diagnose-recorded-codex-tool-payloads) and existing instruction link for output-heavy workflows, retaining the existing default session-usage audit behavior. Aggregate machine-readable data locally, return the relevant verified fields and expand when required. Prioritize actual task-specific output projection rather than presumed exact duplicate removal; no automatic model, account, session, observation, size or tool limit is introduced.

## UE-01 / UE-02 / UE-05 — Focused merged-PR reconciliation (29 December 2026)

Resume from the owner's verified [PR #124](https://github.com/khoa412729/Fundamentals/pull/124), main [dfeff8e](https://github.com/khoa412729/Fundamentals/commit/dfeff8eea872ed821a480ea88f31fc978c16bfbb). The actual next handoff check was to reconcile three completed changes (#122, #123, #124) against GitHub, preserving exact PR status, base/head and merge commit identities, changed-file counts and paths. This is a different workload from the prior exact-head CI receipt, Git content receipts and recorded log diagnostic. Executed using native Dot Code Mode with the authorized GitHub connector, not Codex/Claude CLI or a device. No new provider inference turn was launched for the comparison; no device state or user data was read or modified.

For each PR, obtained a real full PR response, paginated changed filename list and exact merged commit response. The full structured payloads were kept inside Code Mode. The [focused recipe](README.md#focused-merged-pr-reconciliation-in-code-mode) emitted exact 15 PR metadata fields, commit SHA/URL, sorted filenames, reconciliation booleans and scope. Independently compared returned filenames to the merge commit's actual file metadata and required the PR's changed-file count, unique path sets, merge SHA and closed/merged state to agree. All 23 of 23 paths and all 45 projected PR field values matched, including the current main checkpoint. The read-only comparison did not fetch or infer CI conclusion, review approval, patch equality or installed state. Verification of those facts uses their existing routes.

| Actual GitHub PR | Changed files matched | Full structured payload UTF-8 bytes | Focused receipt UTF-8 bytes |
|---|---:|---:|---:|
| [#122](https://github.com/khoa412729/Fundamentals/pull/122) | 8/8 | 138,747 | 1,188 |
| [#123](https://github.com/khoa412729/Fundamentals/pull/123) | 8/8 | 169,781 | 1,179 |
| [#124](https://github.com/khoa412729/Fundamentals/pull/124) | 7/7 | 206,027 | 1,130 |
| Total | 23/23 | 514,555 | 3,497 |

The full measure is UTF-8 bytes of compact `JSON.stringify({pr,filenames,commit})` for each actual structured connector response group; the focused measure is the corresponding compact serialized receipt, no newline. Combined reduction: 511,058 bytes (99.32%). Each group uses three connector reads on both modeled serialization routes (nine total actual source reads); no connector-call savings claimed. Full data was not emitted to the model as a second control turn; the actual model received only selected verification/measurement fields. Neither simulated serialization nor source tool bytes establish model-token, wall-time or subscription savings. Seven negative checks based on altered copies of returned response shapes rejected a wrong merge SHA, missing filename, duplicate filename, open/unmerged PR, absent merge SHA on both sides, missing changed-file count and missing commit file list; no GitHub data was changed by the tests. An initial measurement attempt used unavailable TextEncoder in the Code Mode isolate; retried with a Unicode code-point UTF-8 byte counter and reran the checks. No false successful receipt was published.

**Adoption:** the executable Code Mode recipe is part of the existing resource documentation and linked from the existing shared guidance. Use it for this actual reconciliation scope only and expand ambiguous/incomplete evidence. No new runtime, scheduler, policy engine, constraint, quota, model switch, or blanket truncation. Claude remains deferred. Continue identifying further output-heavy task classes from actual observed use, and separately measure provider counters if comparable turns become available.

## UE-01 / UE-02 / UE-05 — Lightweight PR status source read (29 December 2026)

Continued from merged [PR #125](https://github.com/khoa412729/Fundamentals/pull/125), main [1c54810](https://github.com/khoa412729/Fundamentals/commit/1c5481084bd97e0e04bab8ebe7fca71290021e7c). The preceding reconciliation projected large responses after retrieval. This experiment changes the **source read** only for a narrower practical status-only question: can the caller establish that a known PR is merged or open without fetching diff? It used real native Dot Code Mode GitHub connector reads; no separate provider inference, device operation, or Claude/Codex CLI was launched.

Fetched the exact issue-number view and full PR view on five real Fundamentals PRs: three recently merged (#123–#125), and two closed but unmerged (#106 and #11, the latter draft). The source search found no open PR in Fundamentals; no open PR was created just to test. For the three merged rows, the lightweight view's exact PR URL and number, closed state and valid merge timestamp supported MERGED. All seven selected metadata fields (number, title, state, draft, merged_at, closed_at, URL) per row matched the full PR read (21/21). The two remaining lightweight views omitted `merged_at`; the tested projection correctly marked them unknown and required full PR lookup to distinguish closed/unmerged. Both full PRs explicitly reported `merged=false`. Actual ordinary issue [POCO #3](https://github.com/khoa412729/POCO/issues/3) was rejected as not a PR; no issue details beyond identity/state were published. Eight checks covered ordinary issue, wrong number, wrong repository, simulated open status, contradictory open/merge timestamp, invalid timestamp, missing merge timestamp and missing payload. At this initial five-PR comparison, open-state behavior was fixture-only, not live acceptance.

| Actual PR | Full PR structured bytes | Issue-number structured bytes | Candidate including conservative fallback |
|---|---:|---:|---:|
| [#125](https://github.com/khoa412729/Fundamentals/pull/125) merged | 53,057 | 1,460 | 1,460 |
| [#124](https://github.com/khoa412729/Fundamentals/pull/124) merged | 90,284 | 1,848 | 1,848 |
| [#123](https://github.com/khoa412729/Fundamentals/pull/123) merged | 75,697 | 1,854 | 1,854 |
| [#106](https://github.com/khoa412729/Fundamentals/pull/106) closed unmerged | 35,598 | 1,096 | 36,694 |
| [#11](https://github.com/khoa412729/Fundamentals/pull/11) closed unmerged | 92,121 | 1,444 | 93,565 |
| Total | 346,757 | 7,702 | 135,421 |

Compact UTF-8 byte measurement of each actual `structuredContent` using `JSON.stringify` and Unicode code-point byte lengths; not the transport envelope or provider tokens. Merged-only: same three source calls, 219,038 → 5,162 bytes (97.64% reduction). Mixed workload: five direct full PR calls vs seven modeled candidate reads (five issue lookups plus two necessary full fallbacks), 346,757 → 135,421 bytes (60.95% reduction), but **two additional reads**. A successful lightweight receipt itself was 277, 281 or 282 serialized bytes. Ten actual paired source reads plus discovery/ordinary issue check were performed for the experiment, not a separate live A/B model turn; no raw full payloads or comments were emitted to the model. No inference, time, allowance or token savings are attributed. The fallback overhead demonstrates why the route is appropriate only for known status-only questions, not when exact SHA/patch/CI/review is required or history suggests ambiguous cases dominate.

**Separate live open-state check:** after opening the real implementation PR [#126](https://github.com/khoa412729/Fundamentals/pull/126), read both views while PR state was still open at head `d6cb32b`. The same lightweight OPEN projection agreed with all seven selected fields; full view `state=open`, `merged=false`. Issue view 1,432 bytes vs 50,666 full PR bytes, 239-byte receipt (97.17% source reduction). This is a separate live snapshot, not included in the five historical rows above; the PR was opened to publish actual work, not as a test fixture.

**Adoption:** [lightweight status recipe](README.md#lightweight-pr-status-without-diff) precedes focused PR reconciliation in the existing guidance for status-only reads. Preserve actual full source and fallback, no automatic deduplication or truncation, no new infrastructure or limit. Claude remains deferred. Continue other source-level opportunities and matched provider telemetry where feasible.

## UE-01 / UE-02 / UE-04 / UE-05 — Pinned connector line-range reads (29 December 2026)

Continued from [PR #126](https://github.com/khoa412729/Fundamentals/pull/126), pinned main [e69257c](https://github.com/khoa412729/Fundamentals/commit/e69257cfd8ec1e016bcf56d0d4349cfeeef5990c). Actual task: recover the current Usage Economy handoff, implementation recipe for lightweight PR status, and existing roadmap/portfolio cross-track scope at one fixed verified checkpoint. This is a targeted continuation read, not a substitute for required full AGENTS or relevant current project instructions. Unlike previous full-fetch projection and native Git-context receipt, this comparison selects lines at the connector call itself. Used native Dot Code Mode with the existing GitHub connector, no separate agent or provider inference and no device access.

Read the complete four pinned files once for the reference, selected actual complete sections by heading, and issued connector `fetch_file` with exact inclusive ranges on the same immutable commit. The candidate returned the exact full-file blob SHA and immutable URL in every case; its UTF-8 content matched the full reference's exact selected lines, including blank lines, 65/65. Measured the compact JSON structured response payloads (UTF-8 bytes, no envelope or newline), not the remote Git backend traffic or model context. Repeated the final candidate source reads after adding an exact URL validation and obtained identical metrics.

| File at pinned commit | Inclusive lines | Blob SHA | Full structured bytes | Range structured bytes |
|---|---:|---|---:|---:|
| USAGE-ECONOMY.md | 566–572 | `63d509063141443952dc2fbac9ded747ece37a8c` | 93,358 | 2,235 |
| resource/README.md | 165–198 | `4afe3418956964813fd5cc158b24f82915349080` | 25,516 | 3,550 |
| operational/PORTFOLIO.md | 28–39 | `e080fde8b3a7b5a0e1a5d01edb37a89f6ef8a68b` | 34,846 | 2,372 |
| ROADMAP.md | 15–26 | `8796387ec8bd9ee32445ee12c5d49d97469ddf51` | 4,872 | 2,474 |
| Total | 65 | — | 158,592 | 10,631 |

The selected-scope comparison models four complete reads versus four range reads once the exact source selections are already known; actual experiment used four reference reads, four initial range reads, two boundary refinements, one stale-offset lookup, and four final confirmation reads (not a two-turn matched model A/B). The measured returned structured-payload reduction is 147,961 bytes (93.30%). The explicit compact checked receipt group totals 10,733 bytes. No claims of call count savings, provider tokens, latency or allowance effect; obtaining the prior exact selection has a cost and should not be done just to claim savings.

**Actual shifted-section case:** on #125 blob `a43b016d140083489d13a13f0330fc55810dcde4`, Handoff began at line 545; after #126 its actual heading moved to 566. An actual read of current pinned lines 545–551 returned the newly inserted lightweight PR status evidence heading, and the blob differed. The stale selection was rejected, not reused as current context. Eight negative fixture checks additionally rejected wrong blob, mutable ref, wrong heading, wrong number of lines, reversed range, missing response, wrong encoding and wrong immutable URL. Do not adapt old numeric ranges to changed source without resolving the current scope. When current source information is incomplete, read directly rather than imposing a new gate.

**Adoption:** add [pinned connector range recipe](README.md#pinned-connector-line-range-reads) and link it from the existing shared guidance. It complements the verified native Git context receipt and optional retained delta when immutable source identity and selected range already exist. No new persistent cache, scheduler, runtime, permission, quota, or automatic model switch. Claude remains deferred. Continue wider source-level and actual provider usage evidence when feasible.


## UE-01 / UE-02 / UE-05 — Recoverable CI observations (29 December 2026)

First scoped implementation of the [integrated external research sequence](#external-research-integration-and-next-experiments-29-december-2026) from [PR #128](https://github.com/khoa412729/Fundamentals/pull/128), main `8ae3952`. Reuse the existing resource module and actual GitHub-produced job log; no Context Mode/RTK installation, extra service, index database, runtime, provider request, source modification or automatic history masking.

**Actual read-only workload:** recover the nine CI verification command lines and three Python test-count summaries (each summary plus the following two lines) from [PR #128 CI run 52560918881, job 162627620307](https://github.com/khoa412729/Fundamentals/actions/runs/52560918881/job/162627620307). The job status was independently success, all nine verification steps successful. The available GitHub job-log connector returned decoded text; two reads returned identical strings. Save its UTF-8 representation in a private temporary workspace, not the repository. SHA-256 of that decoded UTF-8 representation: `50d0fa8b0bb75609a31f2bc7b1f825e9504e5baa0924d9d2d2ccff284f5bd8b9`. This is not a hash of the upstream compressed/transport log. The source had 210 LF-delimited lines, 16,040 bytes; literal markers `Run node` (6), `Run python3` (3), `Ran ` (3), `##[error]` (0), `FAIL` (0). These are literal observations, not a replacement for real CI conclusion or detection of every failure. Process exit status in the receipt is unknown unless separately supplied.

The optional [observation-receipt.py](observation-receipt.py) keeps the caller-selected authorized artifact unchanged. It returns source identity, SHA-256, byte/line count, optional observed exit status, exact literal-match locations and counts. Retrieve caller-selected inclusive line ranges only after verifying the original digest, returning exact original bytes represented as UTF-8 or base64 plus byte offsets and per-fragment SHA-256. No persistent archive is created by the utility; the original must remain available through the existing local artifact or source retention. No default truncation, summary inference, secret transfer, cache or new permission.

| Same actual CI log | Measured bytes |
|---|---:|
| Full decoded original | 16,040 |
| Inspect JSON receipt incl. newline | 521 |
| Selected 12-range retrieval incl. newline | 3,618 |
| Combined inspect + retrieval | 4,139 |
| Full-range JSON recovery incl. newline (separate check) | 16,880 |

All five marker-location lists and all 12 requested excerpts matched independent direct enumeration and byte slicing. Every excerpt SHA-256 agreed; whole-range recovery matched the original byte-for-byte, including newline boundaries, and the original was unchanged. Scoped inspect + selective retrieval returned **74.2% fewer bytes** than emitting the full decoded source in this example; full recovery is larger than raw because of JSON envelope/escaping. Native Python subprocess wall time 61.694 ms inspect and 63.678 ms retrieve in the final single sample; full-log acquisition and local data preparation are shared and not measured as saved. Two local utility subprocesses vs direct raw read; two actual connector reads were for stability verification, not a net tool-call reduction. No model inference dispatched for the paired calculation. No provider-token, cache, quota, subscription or causal latency improvement claimed. Dot's precise counters are unavailable, and account allowance is shared with unrelated activity.

**Tests and adoption:** eight local unit tests passed (literal/exit metadata, exact UTF-8/CRLF and multiple ranges, invalid UTF-8 base64, changed SHA rejection, invalid ranges, empty and varied line endings, invalid literals, CLI exact recovery and safe failure). Negative/invalid-byte cases are synthetic fixtures, not real failed CI observations. Use the [on-demand recipe](README.md#recoverable-observation-receipt) for authorized existing text output when future exact retrieval adds value. For ordinary low-volume output or a full read needed now, use the direct route. This is a recoverable output projection, not an observed reduction of platform history or a model/cache experiment. Next: verify command-specific failure/verbose handling and actual matched end-to-end usage where available.


## UE-02 / UE-05 — Command-specific successful test-output projection (29 December 2026)

Continued from [PR #129](https://github.com/khoa412729/Fundamentals/pull/129), pinned main `99b507d`. Implement the RTK-inspired candidate from the [research sequence](#external-research-integration-and-next-experiments-29-december-2026) inside the existing optional observation receipt, not a global hook, terminal wrapper, new runtime or independent service. Use actual captured combined stdout/stderr and separately recorded process exit status.

**Scope:** `project-tests` recognizes a strictly bounded successful output grammar for top-level Node TAP 13 and standard Python `unittest -v`. It preserves ordered test identity, count and durations (per-case where present; total where observed), source digest, raw bytes and actual exit status. Exact recognized cases have no diagnostic, failure, skip, TODO, cancellation, nested suite, unknown emission or control sequence. A nonzero or unknown exit status, any unrecognized syntax/diagnostic, explicitly verbose request, or compact serialization not smaller than raw yields a full raw fallback with original digest, original exit status and reason. Full fallback uses UTF-8 or base64; the original artifact stays unchanged. The utility's own return code is its read/projection status, not the test-command exit; inspect `exit_status`. It cannot infer a successful deployment or validate business effects. Select full or targeted verified retrieval when necessary.

**Actual existing workload:** extracted the pinned git-context and existing Python resource scripts/tests to a temporary authorized Dot Cloud workspace and ran them without model inference, external runner or device changes. Node 24.24.0, Python 3.12.16 and Git 2.56.1; actual `node --test --test-reporter=tap git-context-test.mjs` and `python -B <test>.py -v` (three existing suites). All 22 existing tests passed; original command exits were all 0. No repeat run was required for the projection comparison. Independent parsing of original logs verified all 18 names selected by the three compact receipts, their counts and observed durations; the remaining four-test log was recovered in full. The full fallback and all receipts matched original SHA-256, byte count and exit status; input unchanged.

| Actual command output | Raw UTF-8 bytes | Returned JSON bytes (incl. newline) | Result |
|---|---:|---:|---|
| Git context Node TAP, 3 tests | 855 | 542 | compact |
| Session usage Python unittest, 11 tests | 1,377 | 946 | compact |
| POCO job receipt Python unittest, 4 tests | 424 | 668 | full: compact not smaller |
| Git copy receipt Python unittest, 4 tests | 504 | 460 | compact |
| Combined, including full fallback overhead | 3,160 | 2,616 | 17.22% smaller |

The three compact arms jointly went from 2,736 to 1,948 bytes (28.8%); the full JSON fallback **increased** the small 424-byte output by 244 bytes. This includes the provenance/exit-status envelope and shows why command-specific projection is optional, not universal. If output is short or full detail is needed, ordinary raw output is preferable. One projector subprocess per original log (45.502–98.140 ms in this sample), no original-command or model-call reduction measured. No provider token/cache/allowance telemetry for the native paired calculation and no inferred subscription savings.

**Actual execution of negative/verbose fixtures (not real repository failures):** temporary Node and Python tests with intentional failing assertions returned exit 1; a synthetic Node test with an extra console diagnostic returned exit 0. All three produced complete exact raw fallback, preserving original stack/file/diagnostic text without interpretation (925→1,194; 701→962; 300→550 bytes, respectively). An explicit verbose request on the real 855-byte Git context success returned the exact original in a 1,107-byte JSON envelope. Original and reconstructed bytes and SHA-256 matched in each case. Distinguish these executed fixtures from an observed production/test regression. No hidden source mutation or blanket truncation.

**Verification/adoption:** 15 local unit tests passed (original eight receipt/retrieval tests plus seven projection tests for strict success, unexpected/failed output, verbose, contradictory summary, no savings, and CLI digest validation). Extend only the existing [observation receipt recipe](README.md#command-specific-test-output-projection); the existing CI test step exercises this suite. No installation of RTK or new mandatory checks. Current measurements support the known grammar only; expand for unsupported output or use direct full logs. Continue real provider/cache-attribution comparisons and other measured high-volume outputs, rather than generalizing this modest saving to everything.


## UE-00 / UE-04 / UE-05 — Turn-boundary cache attribution (29 December 2026)

The next controlled comparison could not be responsibly started at the late-evening check because the displayed Work/Codex 5-hour remaining percentage was 0 and no new allowance was observed. A rounded meter alone is not proof of a failed request; no new provider turn was attempted, no quota was forced and no account/model settings were changed. Claude remains deferred. The existing authorized POCO Debian Codex session logs provided new attribution evidence without consuming another model turn. After 13:17 UTC (20:17 ICT), the existing nine-file audit had no new token-count observations or terminal turns. Earlier verified workloads were not repeated.

**Independent metadata read and correction.** On the two actual controlled session files (timestamps 13:10:46–13:14:01 UTC), inspect only `task_started`, matching `turn_context`, unkeyed `token_count.info` counters and `task_complete` boundaries. All three actual turns used the configured `gpt-6.3-astra`, high effort. The shared first session had the following terminal cumulative input/cached/output counters: first turn 50,247 / 40,973 / 750; after resume 74,426 / 59,582 / 1,178. Their difference is the resumed turn's actual 24,179 / 18,609 / 428, exactly the recorded distinct last-usage increment. The focused fresh session independently ended at 21,136 / 9,344 / 422. First cumulative snapshots in both fresh sessions equaled last usage, supporting an explicitly inferred zero baseline; there were three, one and one distinct counter increases in the three turns. Counter increases are not model-call counts. The previous reported resumed input and combined total double-counted the first turn; the [controlled comparison above](#ue-01--ue-02--ue-03--ue-04--ue-05--actual-same-config-codex-read-only-comparison-29-december-2026) is corrected in place, with Git history retained.

**Optional reusable diagnostic:** extend existing [session-usage.py](session-usage.py) with `--codex-turns`, not a new process or runtime. Read earlier boundary metadata for baseline even if only later completions are in the target window; associate snapshots with a single active turn and reconcile monotone increments with provider last-usage fields. Separate inferred-zero baselines from prior observed cumulative baselines. Unknown, overlapping, malformed, missing, conflicting, decreasing and unmatched boundaries are not guessed; duplicate session files are excluded from this mode to avoid double counting. Return metadata and counters only, no raw session IDs, prompts, transcripts, paths, rate-limit payloads or credentials. Retain original audit mode and distinguish raw cumulative snapshots from per-turn deltas; missing optional counters stay unknown. Terminal event does not mean independently verified business result.

**Actual native validation:** after fetching the new source/test Git objects at `c3fddf1` without switching POCO's existing clean checkout `dfeff8e`, extracted temporary scripts, ran 18/18 focused tests in both Dot Cloud and POCO, and compared the final diagnostic to the independent direct metadata arithmetic. All three controlled turns match exactly, total 95,562 input (68,926 cached; 26,636 uncached), 1,600 output, 18 reasoning output subset, 0 observed cache-write, total 97,162 tokens under this provider schema. No new model request. All nine existing files' size/mtime inventory was unchanged, source checkout unchanged, execution exit 0. Across those nine files: 17 terminal records, 15 reconciled and two excluded from attributable sums (one had no distinct usage snapshot, one overlapping/incomplete turn; an overlapping prior start also lacks a terminal record). Aggregate reconciled-only input 8,356,722, of which 8,079,420 cached (96.68%); not a complete usage estimate, representative cache-rate claim or subscription bill. Scope includes unrelated historical tasks and is not a paired experimental control. The latest actual controlled result is the three-turn comparison, not the historical aggregate. Actual output quality was independently verified previously; no new inference, external model API or device state change beyond Git object fetch and temporary test files.

**Adoption:** use the [turn-boundary audit recipe](README.md#codex-turn-boundary-cache-attribution) for actual future matched tests so cumulative snapshots cannot be accidentally counted as per-turn usage. Establish actual model/effort, same requested outcomes, complete boundaries and independent correctness, then distinguish cache read, provider-reported cache write, uncached input, output, time and any observable attributable allowance. New matched provider experiment remains open when the owner-selected configuration has usable allowance, rather than force or bypass a limit. No automatic model or account switch; do not repeat these already measured turns.

## UE-00 / UE-01 / UE-02 / UE-04 / UE-05 — Actual fresh CI-observation token comparison (30 December 2026 ICT)

Following [the turn-boundary correction](#ue-00--ue-04--ue-05--turn-boundary-cache-attribution-29-december-2026), perform a different matched useful read-only task, not a replay of the three pinned-document facts. Evidence: Fundamentals [CI run 52565155181](https://github.com/khoa412729/Fundamentals/actions/runs/52565155181), job 162642343645 from PR #131, confirmed successful by GitHub. Raw decoded UTF-8 log 18,288 bytes, SHA-256 `b2adfb915566f34c7d162f1fac9a275d41c2766008a2840f2303b704665a929f`. Existing observation-receipt utility from main `b4d58ff` produced a 426-byte inspection receipt and 5,189-byte exact retrieval envelope (55 lines, 3,508 exact source bytes, seven ranges L127–156, L157, L164–172, L178–181, L187–190, L196–199, L220–222). Independent byte slicing and SHA-256 verified 7/7 ranges; source unchanged. The combined 5,615-byte evidence is 69.30% smaller (including locator and digest overhead); complete supplied prompt plus evidence fell from 19,200 to 6,527 UTF-8 bytes (66.01%). Raw artifact is not published or altered.

**Matched design.** Two separate fresh sessions, sequential raw then focused, native authorized POCO Debian Codex CLI 0.179.0, same owner-configured `gpt-6.3-astra` / high effort, read-only sandbox, two isolated temporary working directories, no model/effort/account override, no new runtime, no new schedule, no external model API. Identical 912-byte prompt asked for eleven exact JSON fields from CI evidence, including six regression-suite counts, history and production counts/classification, harness/PGE totals, Git context counts and four Python-suite counts. Both were instructed to use only provided evidence, no tools or outside knowledge, null for absent evidence. Both completed with exit 0, one agent-message item, no command/tool calls or error/failed events. Independent exact JSON comparison with ground truth from the original log verified 11/11 top-level fields including all nested values in both arms. Production structural/integrity checks are not independent semantic acceptance. No new CI build was triggered for the observation experiment.

| Actual reconciled fresh turn | Raw log | Exact selected evidence | Focused change |
|---|---:|---:|---:|
| Input tokens | 23,830 | 18,942 | −20.51% |
| Cached input subset | 9,344 | 9,344 | unchanged |
| Noncached input (derived) | 14,486 | 9,598 | −33.74% |
| Cached input share (derived) | 39.21% | 49.33% | +10.12 pp |
| Cache-write field | 0 | 0 | unchanged |
| Output tokens | 198 | 173 | −12.63% |
| Reasoning output subset | 0 | 39 | +39 |
| Total input + output tokens | 24,028 | 19,115 | −20.45% |
| CLI process wall time | 10.903 s | 9.985 s | −8.42% |
| Terminal-reported duration | 7.737 s | 6.626 s | observed |
| Exact JSON fields correct | 11/11 | 11/11 | unchanged |

**Telemetry and limits.** Native raw start/end 2026-12-29T17:01:52.164115314Z / 17:02:03.067429225Z; focused 17:02:21.275677785Z / 17:02:31.260756178Z (00:01–00:02 ICT on 30 December). Fresh CLI terminal event usage agrees exactly with the existing `session-usage.py --codex-turns --since 2026-12-29T17:01:50Z --until 2026-12-29T17:02:35Z` audit: two terminal, two reconciled, one distinct usage snapshot each, inferred-zero baseline supported by first total matching last usage, no unresolved turns in the window. Combined actual 42,772 input, 18,688 cached, 24,084 noncached, 371 output, 39 reasoning subset, total 43,143. No retries. Account-level meter was checked before, between and after, but rounded shared allowance is not attributable to either arm; do not infer subscription savings. Order was not randomized and there is one observation per arm; equal cached tokens were observed, not guaranteed. Timing includes CLI setup, not raw acquisition, preparation or connector overhead; native evidence selection takes additional local work. This is a measured provider-token benefit for one real task, not a causal generalization, platform history masking or universal cache saving. Existing POCO checkout remained clean at `dfeff8e` and source hash unchanged; no model configuration changes.

**Adoption:** use existing recoverable observation receipts when known exact ranges can answer a bounded high-volume observation question. Preserve original raw evidence and expand when insufficient; for unbounded triage/failures or small logs, read the necessary raw evidence. Continue broader actual workload classes and session/cache comparisons when useful; do not rerun these arms solely to increase counters. Claude stays deferred. No new runtime, scheduler, policy engine, quota or execution blocker.

## UE-01 / UE-02 / UE-05 — Exact one-call observation search (30 December 2026 ICT)

Implemented the GrepMem/RTK-inspired mechanism in the existing [observation-receipt.py](observation-receipt.py) as optional `search`, not an external dependency or general transcript manager. Repeated literals and Python regex matchers locate physical lines; regex operates on decoded single LF/CRLF lines, preserving Unicode and invalid bytes through surrogateescape for matching. Caller-selected surrounding context is merged into nonduplicated contiguous ranges. Return every match location and exact original excerpts with source and excerpt SHA-256 and original byte offsets, using the same in-memory original read; optional expected digest is verified by the CLI. No mutation, automatic truncation, index or inferred success. Old inspect/retrieve/project-tests behavior remains available.

**Actual artifact comparison:** successful main [CI run 52570852681, job 162662240386](https://github.com/khoa412729/Fundamentals/actions/runs/52570852681/job/162662240386), head `bf4c74d`. One fetched decoded log, 17,217 UTF-8 bytes, SHA-256 `7ec5c6e42e4c82020ed60d531da94292bd424f6a069dbfc23726a7fd89c941df`, 218 lines. Task: recover all six explicit suite summary lines matching `Ran <number> tests in` or `<number> checks passed` with one neighboring line on either side. Independent exact literal enumeration and byte slicing verified all 6 match locations and 6 excerpts (1126 original bytes); no missing matches, repeated excerpts or source mutation. Both paths preserved externally recorded success status; retrieval compared exact content, byte offsets and excerpt hashes. No new provider inference.

| Actual native path | Process calls | Returned UTF-8 bytes (incl. newline) | Wall time one sample |
|---|---:|---:|---:|
| Full original data | — | 17,217 | not timed |
| Existing inspect + selected retrieve | 2 | 309 + 2420 = 2,729 | 137.776 ms |
| New search with exact merged ranges | 1 | 2,621 | 53.553 ms |

One fewer native subprocess (and no second observation selection step if the question is already specified); output **84.78% smaller than raw, 3.96% smaller than existing two-stage receipt**, complete selected evidence identical. These are payload/process measurements, not provider tokens, model calls, representative time or subscription allowance. Raw acquisition is shared and excluded. Six new focused tests plus 15 prior tests passed locally (21/21), covering mixed regex/literal matches, CRLF/Unicode/invalid bytes, adjacent/disjoint windows, repeated hits, empty/no hits, malformed pattern/context, and CLI digest mismatch. CI uses the existing test suite. See the [optional search recipe](README.md#one-call-exact-observation-search); ordinary raw output remains appropriate for small/unbounded queries and full inspection for unrecognized failures. No provider usage or device deployment claimed.

## UE-00 / UE-01 / UE-02 / UE-03 / UE-04 / UE-05 — Native GitHub tree and cache comparison (30 December 2026 ICT)

**Actual source and selection.** Pinned Fundamentals main `d9d8ac7e42cdd87ac0ebbbed98a66a8c77f1dbd9`, tree `ccc62988ad5fee817460cca720b2d95e4fb76331`; recursive GitHub tree returned 344 entries, `truncated=false`. Select nine exact existing paths (AGENTS, roadmap, portfolio, usage/resource README, session audit source/test, POCO and Universal HCI skills). The compact receipt preserves the commit, actual tree, truncation flag, each path, mode, type, SHA and size. All 9/9 blob identities matched pinned independent GitHub file reads. Serialize the same original tree response in Code Mode: 87,960 → 1,345 UTF-8 bytes (98.47% smaller). No source mutation, new Git tool, wrapper, cache or runtime. This is exact selected metadata, not a substitute for full tree or necessary content.

**Real provider comparison.** POCO Android native Codex 0.180.0 (existing enrolled ChatGPT login; Android 6.0.1-poco/144). Debian runtime skill-context and subsequent guest commands timed out; direct probe returned EHOSTUNREACH despite Android VM/service reporting active. Native existing app-server route worked independently, without new login, account/model/effort overrides, reboot, guest mutation or daemon. Four read-only turns in three fresh threads, sequential raw/focused then continuation/fresh follow-up; same owner-configured `gpt-6.3-astra`. Actual effective effort is **unobserved** (null in thread response and absent from all four native turn_context rows); do not infer high/low or claim cross-model comparison. All threads used one isolated temporary working directory, removed by the runner; Codex session logs were retained normally. Prompt requested nine exact blob SHAs, then a different follow-up asking total sizes, largest path and count of those nine paths. No command/tool-call items observed. Independently compared exact decoded JSON with original pinned metadata. Four completed actual turns, exit 0, 9/9 both initial arms, 3/3 both follow-ups. Native app-server notification cumulative/last fields independently matched turn-boundary reconciliation from three actual session files; native metadata was selected and identities replaced before running the audit in Dot Cloud. Log scope 2026-12-29 18:40:49.671–18:41:21.521 UTC (01:40–01:41 ICT).

| Actual reconciled turn | Raw fresh | Focused fresh | Focused continuation | Focused independent follow-up |
|---|---:|---:|---:|---:|
| Prompt bytes | 88,464 | 1,849 | 522 | 1,878 |
| Input tokens | 50,215 | 17,589 | 18,058 | 17,596 |
| Cached input subset | 9,728 | 9,728 | 17,586 | 9,728 |
| Noncached input (derived) | 40,487 | 7,861 | 472 | 7,868 |
| Output tokens | 329 | 329 | 82 | 82 |
| Reasoning output subset | 0 | 0 | 48 | 48 |
| Cache-write field | 0 | 0 | 0 | 0 |
| Total tokens | 50,544 | 17,918 | 18,140 | 17,678 |
| Notification interval ms | 10,840 | 9,777 | 3,895 | 4,938 |
| Exact fields | 9/9 | 9/9 | 3/3 | 3/3 |

Initial focused input −64.97%, noncached input −80.58%, total tokens −64.55%; output unchanged. For the same follow-up question, continuation retained prior selected evidence rather than resending it: noncached input −94.00%, cached input +7,858, total input **+2.63%**, output unchanged, duration −21.12% in this single sample, versus fresh with selected evidence. Continuation's cumulative total input 35,647 is not its per-turn input; the difference from 17,589 matches 18,058 exactly. All four provider turns together: 103,458 input, 46,770 cached subset, 56,688 noncached, 822 output (96 reasoning subset), 104,280 total. No claim that cached tokens are free or that continuation always saves total tokens. Single sample per arm, sequential order, nonrandomized; acquisition/selection and app-server initialization excluded from interval timing.

**Observed actual account meter.** The native existing app-server account rate-limit read reported 300-minute and 10,080-minute windows. Before / after raw / after focused / after continuation / after independent follow-up: 5-hour used percentage **50 / 52 / 53 / 53 / 53**; weekly used percentage **55 / 55 / 55 / 55 / 55**. Reported resets 2026-12-29T22:02:02Z and 2027-01-05T00:55:50Z (05:02 ICT 30 Dec and 07:55 ICT 5 Jan). Rounded shared meters may include other activity and delayed or coarse accounting; these are observations, not per-turn attributed allowance or pricing. No forced limit or quota policy.

**Grouped audit and adoption.** Extend existing session-usage.py with optional `--codex-turn-summary`: retain the exact turn reconciliation and group by observed model/effort, first/later recorded, and terminal status; unknown/conflicting configuration stays unknown, durations counted separately, no individual turn details. Two added unit tests plus prior 18 pass in Dot Cloud (20/20); native Python execution in Debian remains unavailable. From the three redacted actual native session metadata extracts, full turn audit and grouped mode agreed on 4/4 reconciled turns and all actual counters; three first recorded (85,400 input, 29,184 cached, 740 output) and one later recorded (18,058 input, 17,586 cached, 82 output). Actual compact JSON report 1,417 bytes versus 2,559 full per-turn report (44.63% smaller) for this input. Original native logs not changed by the audit; no transcript, paths, session IDs, credentials or quota payloads copied. Four underlying provider requests were the experiment, not extra requests for the audit. Use [focused tree lookup](README.md#focused-immutable-github-tree-lookup) for exact known paths and [grouped turn audit](README.md#codex-turn-boundary-cache-attribution) for aggregation; use full evidence when needed.

**GUI availability.** Existing native Android read-only accessibility observation on managed display 31 returned five nodes (2,058 bytes, text excluded); display 0 returned no nodes (595 bytes). Neither is adequate evidence for a new high-volume GUI/action-completion comparison; do not claim savings from zero-node projection. Existing HCI app-session/look and prior verified POCO/Zenny evidence remain intact. Zenny was offline and Debian guest bridge unreachable; no change to UI, launch of another app, or installation was necessary for the actual native provider experiment. Continue representative GUI work when the existing supported device route is available. Native safe read and provider experiments are verified; no new cross-model/effort test, Debian/Zenny deployment, forced quota or subscription saving claimed. Claude remains deferred.

## UE-00 / UE-01 / UE-02 / UE-05 — Actual POCO GUI observation and verified batch (30 December 2026 ICT)

**Restored actual device route and deployment.** After the owner opened Debian, the existing Desktop Commander POCO exec skill-context returned the installed POCO skill (2026-12-29.2) and Universal HCI 1.0.1-candidate. Debian successfully fetched and fast-forwarded its clean Fundamentals main from `dfeff8e` to [PR #135](https://github.com/khoa412729/Fundamentals/pull/135) `c9702f3`. The sparse checkout initially omitted `agent-harness/resource`, so direct script execution failed even though the Git objects existed. Extracted the four pinned resource source/test blobs into a temporary directory and ran actual Debian Python 3.11.2: 20/20 session-audit and 21/21 observation-receipt tests passed. Then materialized the existing resource directory with `git sparse-checkout add agent-harness/resource`, preserving all previous paths; direct audited execution on the deployed clean checkout succeeded. No new runtime or service; the local Codex executable was found at the existing login-shell path, CLI 0.179.0, ChatGPT logged in. Zenny remained offline.

**Actual GUI context comparison.** Used the installed `app_session.App` / `--auto-session paired` on POCO Android 16 (checked 6.0.1-poco/144, device locked, existing Debian/ADB/screen ready), package `com.android.deskclock`, virtual/hidden display. On a single capture per page, compare the full JSON observation (compact UTF-8 serialization of existing observation fields) to the existing `look` rendering using `describe` and its standard header. Do not publish alarm content or owner UI text. No synthetic UI, timer, alarm, audio, owner physical-screen action, permission change or new runtime. Initial selected tab Báo thức, then Bấm giờ, Hẹn giờ, Đồng hồ thế giới; verified actual selected tab at each stage, restored Báo thức and closed the session (exit 0). All four captures untruncated.

| Actual page | Raw JSON bytes | Look UTF-8 bytes | Raw nodes | Look lines of items |
|---|---:|---:|---:|---:|
| Báo thức | 15,921 | 1,264 | 39 | 27 |
| Bấm giờ | 6,191 | 424 | 14 | 9 |
| Hẹn giờ | 6,976 | 513 | 16 | 11 |
| Đồng hồ thế giới | 7,782 | 655 | 18 | 12 |
| Combined | 36,870 | 2,856 | 87 | 59 |

92.25% fewer serialized bytes across all four pages, 93.15% for the stopwatch page. The compact representation is intentionally task-scoped, not lossless full accessibility state; exact current raw evidence remains available in the existing session. Actual private stopwatch capture used temporarily for the following paired exercise; only public control identities/counts and measured counters belong in the report.

**Matched actual provider GUI task.** Two fresh native Debian Codex CLI 0.179.0 turns, same owner-configured `gpt-6.3-astra` / high effort (confirmed in both session turn contexts, no override). Identical 633-byte prompt asked for selected tab, presence of Start, and three unselected tab pressable-parent IDs/center coordinates mapped from the actual observation. Raw and look supply equivalent required fields. Both completed exit 0, no tool/command/error items observed, exact 5/5 JSON fields including nested coordinates against an independently computed raw-tree answer. No app actions requested in these inference arms. Sequential raw then focused, one fresh turn per arm; read-only sandbox, isolated transient working directories.

| Actual per-turn counter | Raw | Look |
|---|---:|---:|
| Prompt bytes | 6,824 | 1,057 |
| Input tokens | 18,133 | 16,666 |
| Cached input subset | 9,344 | 9,344 |
| Noncached input | 8,789 | 7,322 |
| Output tokens | 95 | 95 |
| Reasoning output subset | 0 | 0 |
| Cache-write field | 0 | 0 |
| Total input + output | 18,228 | 16,761 |
| CLI process wall ms | 7,685 | 7,592 |
| Terminal-reported duration ms | 4,384 | 3,967 |
| Exact fields | 5/5 | 5/5 |

8.09% input, 16.69% noncached input and 8.05% total-token reduction on this small actual GUI task, not 93.15% token reduction. The current deployed `--codex-turns` and `--codex-turn-summary` independently reconciled both CLI replies exactly (two terminal, two reconciled, 34,799 input, 18,688 cached, 16,111 noncached, 190 output, 34,989 total; 19:24:36–19:24:57 UTC, 02:24 ICT). Whole-existing-log audit before these two requests: 11 files, 19 terminal records, 17 reconciled, 2 unresolved; 8,399,494 input / 8,098,108 cached over reconciled scope, with recorded Astra High, Astra effort unknown, Sol XHigh and ambiguous groups. These different historical tasks are observational, not a causal model/effort ranking. Account meter before / after raw / before focused / after focused was 65 / 65 / 65 / 66% used (300 minutes) and 57 / 57 / 57 / 57% (10,080 minutes); shared, rounded and not individually attributable. No forced limit. Model-list read confirms the existing account advertises Astra 6.3 and Sol 6.2 low/medium/high among other settings, without a model request or configuration change; distinct model/effort controlled comparison requires the owner's chosen benchmark options.

**Actual equivalent execution batch.** Sequential arm measured existing `app.press` plus actual `page` verification for each of the same three tabs: 3,359 + 3,579 + 3,617 = 10,555 ms. In a separate existing hidden session started at the same Báo thức state, one native job-run used the three known labels as targets and the actual unique `com.android.deskclock:id/action_bar_title_expand` plus each expected label as the post selector (the bottom-tab text alone is already on the screen). The job returned DONE, 3/3 dispatch acknowledgements plus 3/3 post observations, 8 native observations and zero stale retries; native elapsed 1,176 ms, caller wall 2,544 ms. Independent final captured state selected Đồng hồ thế giới and had exactly the expected page header (2,060 ms additional). Batch + final independent observation 4,604 ms vs 10,555 ms, 56.38% lower observed caller wall, excluding setup/restoration in both arms. The postcondition engine checked each intermediate page, not merely the final tab. Restored initial tab and closed session, exit 0; later session list empty. This was one local command per arm, not a measured reduction in model calls or connector calls. One ordered sample each; action timings and context effects depend on real application state. No extra runtime, mandatory guard, or replacement for direct raw evidence. Documented the [existing GUI recipe](README.md#focused-gui-observation-and-verified-batching-on-poco) and updated the [Clock app card](../personal-os/devices/references/app-cards.md).

## UE-00 / UE-03 / UE-05 — Owner-selected four-configuration comparison (30 December 2026 ICT)

**Scope and actual availability.** Owner explicitly selected Luna 6 Light, Sol 6.2 High, Astra 6.3 Light and Astra 6.3 High. Existing authorized POCO Debian Codex CLI 0.179.0 was logged in; app-server `model/list` advertised exact IDs `gpt-6-luna`, `gpt-6.2-sol`, `gpt-6.3-astra` with `low`/ `high`; no literal `light` effort. Use `low` for this selected Light benchmark, not a claim that every ChatGPT UI Light label means precisely the same execution setting. Each fresh isolated read-only CLI turn had its one-time requested `--model` and `-c 'model_reasoning_effort="low"'` (or high) override; no account change. The actual local config file checksum was unchanged and default was/is Astra 6.3 High. No new selector, scheduler, runtime, automatic switching or model routing rule.

**Two matched tasks and deterministic ground truth.** (1) Actual compact 424-byte hidden Clock observation retained from the [POCO GUI experiment](#ue-00--ue-01--ue-02--ue-05--actual-poco-gui-observation-and-verified-batch-30-december-2026-ict): exact 1,057-byte prompt (SHA-256 `03fb18f5c0ea9d49bbed57e23205dd082c53bfd025f3d6b3e2fc9c894c4bfaeb`), selected tab, Start presence and three tab identities/centers, 5 top-level fields / 11 scalar leaves, independent original frame metadata as answer. (2) Actual terminal cumulative counters and shared meter series from [native GitHub tree/cache experiment](#ue-00--ue-01--ue-02--ue-03--ue-04--ue-05--native-github-tree-and-cache-comparison-30-december-2026-ict), pinned main `b0932a3`, four distinct turns across three threads: exact 2,012-byte prompt (SHA-256 `5fb4999e69e4540ed3621f91f9af3238ab453f25adaeae5ea0565744e27eb34a`), derive resumed delta, savings, independent follow-up difference, integrated totals and shared meter caveats. Independently computed answer from actual cumulative numbers with integer arithmetic/Decimal round-half-up to 2 decimals, 5 top-level fields / 28 scalar leaves. Require the requested JSON structure and scalar values, booleans typed correctly, no extra keys. No tools or app actions requested. No original screen data or transcripts published.

Each configuration got exactly one fresh thread per task, same task prompt bytes across configurations. GUI order Luna Low, Sol High, Astra Low, Astra High; usage order reversed, partially balancing sequence but not randomized or replicated. Eight actual completions, exit 0, only agent_message item in all eight, zero command/tool and error items. Seven fully exact answers. Wall is CLI process elapsed including startup, excluding preparation and meter reads.

| Task | Owner-selected configuration | Correct leaves | Input | Cached subset | Noncached input | Output | Reasoning subset | Total tokens | Wall s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GUI | Luna 6 Light | 11/11 | 16,897 | 9,600 | 7,297 | 71 | 0 | 16,968 | 6.643 |
| GUI | Sol 6.2 High | 11/11 | 18,597 | 11,264 | 7,333 | 110 | 0 | 18,707 | 8.032 |
| GUI | Astra 6.3 Light | 11/11 | 16,658 | 9,344 | 7,314 | 71 | 0 | 16,729 | 7.511 |
| GUI | Astra 6.3 High | 11/11 | 16,660 | 9,344 | 7,316 | 95 | 0 | 16,755 | 7.752 |
| Usage | Astra 6.3 High | 28/28 | 16,842 | 9,344 | 7,498 | 645 | 336 | 17,487 | 18.409 |
| Usage | Astra 6.3 Light | 28/28 | 16,840 | 9,344 | 7,496 | 386 | 77 | 17,226 | 13.353 |
| Usage | Sol 6.2 High | 28/28 | 18,779 | 11,264 | 7,515 | 646 | 337 | 19,425 | 18.242 |
| Usage | Luna 6 Light | 20/28 | 17,077 | 9,600 | 7,477 | 200 | 0 | 17,277 | 8.378 |

Luna Light was exact on the GUI task but incorrect on eight of 28 usage leaves (two noncached savings percentages and the six integrated totals). All three other configurations were exact on both tasks, including the required nested values. No model self-reported success accepted in place of independent comparison.

| Configuration (two tasks) | Correct leaves | Exact tasks | Input | Cached subset | Noncached input | Output | Reasoning subset | Total tokens | Sum wall s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Luna 6 Light | 31/39 | 1/2 | 33,974 | 19,200 | 14,774 | 271 | 0 | 34,245 | 15.021 |
| Sol 6.2 High | 39/39 | 2/2 | 37,376 | 22,528 | 14,848 | 756 | 337 | 38,132 | 26.274 |
| Astra 6.3 Light | 39/39 | 2/2 | 33,498 | 18,688 | 14,810 | 457 | 77 | 33,955 | 20.864 |
| Astra 6.3 High | 39/39 | 2/2 | 33,502 | 18,688 | 14,814 | 740 | 336 | 34,242 | 26.161 |

For this matched scope Astra Low vs Astra High: same 39/39 and 2/2 exact, wall −20.25%, output −38.24%, reasoning output −77.08%, total tokens −0.84%; noncached input almost unchanged (14,810 vs 14,814). Relative to High on the accounting task alone Low was faster (13.353 vs 18.409 s) and used 77 rather than 336 reasoning tokens, while both were 28/28 exact. Luna Low fastest in this sample (15.021 s total) but not equivalent answer quality; Sol High exact but higher measured total-token count. These are small paired observations on two bounded tasks, not a universal model ranking, pricing or guaranteed subscription savings. Same user prompt does not imply identical model-specific scaffolding/tokenization/cache state.

**Reconciliation and actual allowance.** POCO direct `session-usage.py --codex-turns` and `--codex-turn-summary`, complete UTC window 2026-12-29T23:08:05Z–23:09:50Z (06:08–06:09 ICT, 30 December), matched all eight actual model IDs, effort fields, provider usage and terminal boundaries exactly, no unreconciled selected turns. Aggregate 138,350 input, 79,104 cached, 59,246 noncached, 2,224 output (750 reasoning subset), total 140,574; cache-write observed 0. Across before and each after observation: five-hour used `6,6,6,7,8,9,10,10,11%`; weekly `59,59,59,60,60,60,60,60,60%`. Account-level deltas +5 and +1 percentage points, shared/rounded and not reliably attributable to individual arms, model weights or causal unit costs. Preserve original owner config; no quota was forced. Results now available in the existing [usage audit recipe](README.md#owner-selected-model-and-reasoning-comparisons). The owner can choose models manually with scope-specific evidence; no automated router introduced. Zenny unavailable in prior handoff; representative broader workload and individually attributable subscription savings remain open; Claude deferred.

## Matched code review and evidence synthesis (30 December 2026 ICT)

The four configurations selected for PR #137 ran one additional fresh read-only turn each on the same Debian Codex CLI. The 1,775-byte prompt (SHA-256 `d69a2a9bbd39beb0f6c84663dc056eea34001c5154ee67a3f1c313daa2d716c4`) combined a synthetic Python reducer bug with the actual CI, Clock and Git tree measurements above. The task required predicting original and corrected results for six cases (interleaving, repeats, impossible cache increments, decreases, empty and fully cached input), choosing three edits, and computing aggregate weighted savings with source attribution. An independent Python calculation checked the JSON structure and 34 expected scalar positions. This measures offline code reasoning and supplied-source synthesis. It does not measure autonomous patching or open-web research.

| Configuration in run order | Correct positions | Input | Cached | Output | Reasoning subset | Total | CLI wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Astra 6.3 Low | 34/34 | 16828 | 9344 | 246 | 89 | 17074 | 10.612 |
| Astra 6.3 High | 34/34 | 16828 | 9344 | 385 | 206 | 17213 | 13.559 |
| Sol 6.2 High | 34/34 | 18771 | 11264 | 467 | 288 | 19238 | 14.777 |
| Luna 6 Low | 15/34 | 17065 | 9600 | 121 | 0 | 17186 | 7.247 |

Each CLI process exited successfully with one agent message, no tool items and no error events. Luna missed original and corrected cases, the skip and increment edits, and four aggregate fields. The other three returned exact objects. The existing audit reconciled 4/4 selected turns, model/effort and totals for 23:18:00–23:18:54 UTC on 29 December (06:18 ICT on 30 December), 70,711 tokens including 39,552 cached input. Default Astra High config checksum unchanged. One sample per configuration and task. Across this trial and PR #137, 10 of 12 answers were fully correct.

### Meter coverage and adoption

Historical Debian token-count records from 19–30 December ICT include partial 300-minute and 10,080-minute meter observations. Sparse samples, moving reset timestamps and activity outside this client prevent a complete per-cycle productivity comparison. On 29 December UTC the weekly reset value 1799110550 was observed with 38% used at 13:10 and 63% by 23:18. The local audit reconciled 19 terminal turns and 386,579 tokens between 13:10:00 and 23:18:54. The same five-hour reset 1798603466 was reported at 6% before PR #137 trials, 11% after them, 26% before this trial and 30% after. The interval 23:08:05–23:18:54 contained exactly the 12 benchmark turns (211,285 tokens). No additional Debian terminal turns explain the intervening 15 percentage points. Shared usage and delayed accounting cannot be separated here. Compare verified completed work with the existing audit and meter observations only where coverage permits. No additional monitoring service.

Root instructions and the portfolio now point to existing detailed recipes and evidence on demand. POCO and HCI skills specify focused observations and expansion when needed. Across those four files, 63,816 bytes before and 60,397 after, measured as UTF-8 source. Actual loaded context depends on the client. No automatic model switching.

## Ranked tool audit and live trials

30 December 2026 ICT, POCO Debian, base c78b797. Applied the prior context-mode finding locally: rank metadata, inspect the source only as needed, keep expansion possible. No upstream service, output cap or model selection rule. Before 2026-12-29T23:25:52Z, 133 paired calls produced 835,454 payload bytes. Five largest by request time and size classified locally as image display (97,371), Markdown reads (42,000, 41,638 and 40,518) and tool discovery (37,408). No exact repeated inputs. Use pinned headings for narrow document questions. Actual git-context Handoff receipt was 903 bytes including provenance versus 157,398 bytes for the entire source. Different scope, no inferred token savings. Android terminal readback confirmed Android 16, 1268x2756, density 520. This was a device check outside the model trials.

Eight sequential fresh Codex CLI 0.179.0 read-only turns. Light maps to low. Model and effort from local turn contexts, token counts reconciled to CLI events. Reasoning is included in output. Wall seconds from shell time. Items count completed shell commands or web searches, not provider calls.

| Task | Model | Effort | Input | Cached | Noncached | Output | Reasoning | Wall s | Items | Checks |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Debug | gpt-6-luna | low | 33459 | 26237 | 7222 | 202 | 0 | 11.25 | 1 | 9/9 |
| Debug | gpt-6.2-sol | high | 76121 | 73441 | 2680 | 1301 | 187 | 36.13 | 4 | 9/9 |
| Debug | gpt-6.3-astra | low | 32987 | 25748 | 7239 | 194 | 0 | 12.38 | 1 | 9/9 |
| Debug | gpt-6.3-astra | high | 33001 | 25748 | 7253 | 243 | 34 | 14.07 | 1 | 9/9 |
| Web | gpt-6-luna | low | 62726 | 47002 | 15724 | 413 | 0 | 20.26 | 2 | 2/4 |
| Web | gpt-6.2-sol | high | 71909 | 54203 | 17706 | 550 | 42 | 23.58 | 2 | 4/4 |
| Web | gpt-6.3-astra | low | 68564 | 59982 | 8582 | 623 | 0 | 28.57 | 3 | 4/4 |
| Web | gpt-6.3-astra | high | 82861 | 65276 | 17585 | 582 | 0 | 29.37 | 3 | 4/4 |

Debug task: inspect separate Markdown spec and broken Python via shell, return complete replacement without edits. Independently executed each reviewed answer using one-pass iterators. All passed empty, missing cache, same-client addition, later tie cancellation, older revision after fully cached winner, stale invalid cache, negative cache, excessive cache and cross-client replacement. Sol attempted its own tests, including a python invocation then python3. High gross input can coincide with low noncached input. This exercise covers retrieval through executable verification, not autonomous repository delivery.

Live web task: cross-check Git and GitHub primary docs. Scored merge-base comparison, object versus working tree, first-page-only 300-file comparison limit and safe recovery from truncation. Luna used single-commit pagination for Compare, missing the last two checks. Others answered all four. See [verified retrieval guidance](README.md#from-a-large-tool-result-to-a-focused-read). One task per configuration per domain. No general ranking.

Shared meter samples 29 December UTC 23:18:51 to 23:28:52 moved 30 to 47 percent (300 min, reset 1798603466) and 63 to 66 percent (weekly, reset 1799110550). First trial started after 23:25:52. Gaps, concurrent clients and reporting lag prevent attributing those changes to these trials. Seven fully correct trial answers, not seven production tasks or a full cycle.

## Zenny Windows verification

30 December 2026 ICT, main 6abcd9d. Windows Python 3.15.2 passed all 20 session audit tests. The existing Codex log directory yielded four reconciled terminal turns from 27 December 07:11:36 to 29 December 08:07:14 UTC. Input 224625, cached 170645, noncached 53980, output 681 including 30 reasoning, total 225306. Six paired tool calls, 1318 input and 4839 output payload bytes. Largest three outputs 2354, 1210 and 384 bytes. This is Windows-local coverage only. It predates the Debian matched trials and cannot explain their shared meter movement. No inference or account change on Windows.

Installed five current Universal HCI documents from the sparse checkout, preserving local evidence and backups. The device-local agent.py now reads the version from installed metadata instead of returning a stale constant. Both compact and full skill-context reported 1.0.1-candidate. The runtime file lives outside Fundamentals. After a runtime reinstall check the live value against SKILL.md. Windows command from the checkout: `python -B agent-harness/resource/session-usage.py --codex-tools --largest 3`.

## Device routing adoption, 30 December 2026 ICT

Supersedes the separate HCI installation described above. Fundamentals #141 (7e9204d) and POCO #106 (9aab44f). Both devices used Fundamentals main. At #142, the ChatGPT uninstall operation returned not_installed for both private plugins, and the owned releases still existed. The old plugin ACC wake procedure was intentionally excluded because ACC was deleted. [Routing and checks](../personal-os/README.md#native-task-routing) and [device binding](../personal-os/devices/references/runtime-binding.md) replace those plugin entry points.

Windows agent.py now reads the shared guide and exposes local reference paths. Confirmed after moving the former installation into the device backup directory. This runtime is device-local, so verify the live binding again after replacement. Windows branch and SHA readback passed. Shared strategy tests 41/41 on each device. POCO main runtime suite 161/161 with Kotlin sources present, no PR checks reported. Debian installed runtime blob 10398adf0494400c4b061e7f8ac7d92a5fd89503, no standalone HCI link. Live Android display returned 1268x2756. No APK or rebirth deployment.

POCO --skill-context stdout measured with wc -c went from 25,582 to 10,282 bytes. The entry remains available and detailed references are fetched on demand. This is a change in initial payload scope only. No measured token or quota savings. A fresh ChatGPT conversation and host settings were not verified by #142.

**Host cleanup verified 30 December 2026 ICT (Chip).** With the owner's explicit approval, permanently deleted the two separately owned plugins (Universal HCI 1.0.3 and Personal AI OS 1.0.0) in the ChatGPT plugin UI. Reloaded the catalog and independently confirmed the owned-personal-plugin inventory was empty. In the private project Sắp xếp tổ chức 2, replaced only the retired `ai-skills/local/universal-hci/SKILL.md` reference with `agent-harness/personal-os/devices/interaction-guide.md`; reopened Project settings and compared the entire saved instruction text to the intended revision, confirming all other text unchanged. No global instructions or device runtimes were changed. Fresh-chat automatic skill discovery remains unverified.

## Matched repository and document edits

30 December 2026 ICT, POCO Debian, base d1beef0. Separate local Git directories, identical input per task, Codex CLI 0.179.0 workspace-write. Each trial used a new conversation. Runs within each task were sequential in table order. Different task groups overlapped. One sample each. CLI turn.completed token counters, wall seconds including startup, completed tool_call and web_search events (not provider requests).

| Task | Model | Input | Cached | Noncached | Output | Reasoning | Seconds | Tool | Web |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Code | Luna low |138614|126970|11644|479|0|24|6|0|
| Code | Sol high |176896|159631|17265|1155|64|43|6|0|
| Code | Astra low |90613|80684|9929|654|0|30|4|0|
| Code | Astra high |104979|90481|14498|718|7|30|4|0|
| Research + edit | Luna low |124098|100975|23123|1032|0|36|4|2|
| Research + edit | Sol high |254683|222052|32631|2742|450|78|6|3|
| Research + edit | Astra low |71890|61650|10240|1253|0|43|3|1|
| Research + edit | Astra high |237589|216308|21281|2142|35|82|9|5|

Code task used session-usage.py and its test file. Subtract exactly one largest measured output per tool and overall, null if unmeasured. All four changed code, executed tests and independently passed the original 20 tests. Separate fixture A=[é,abcd,1234], B=[empty string], C=[missing], D=[zz] returned 6,0,null,0 and total 8 with largest=1. Luna omitted requested regression tests. Sol and Astra high each added one, Astra low added two. Adopted Astra low after review. Live UTC 01:58:00–02:00:07 audit window (overlapping activity): 179314 measured bytes minus 32370 = 146944. This window is not an isolated model cost.

Document task corrected the same inaccurate Vietnamese Markdown note in place using live web search. Reviewed endpoint vs merge-base diffs, multiple bases, order, unpaged commit limit, first-page file cap and local recovery with shallow history. All four preserved both boundary lines and linked [diff](https://git-scm.com/docs/git-diff), [merge-base](https://git-scm.com/docs/git-merge-base) and [Compare](https://docs.github.com/en/rest/commits/commits#compare-two-commits). A source link does not prove every page was retrieved. This does not evaluate rich document formatting.

POCO native entry returned 10282 bytes. Shared strategy 41/41. On the same virtual Settings session, look, open Lock screen, inspect the long-press explanation, back, verify original row. Full reads 3809 bytes vs targeted reads 576 (-84.88%). Both found the same inner text and outer row twice. Save complete output before trimming it. Closing a live pipe early interrupted an exploratory session. Restarted and confirmed a complete run with cleanup.

All four CLI device attempts issued the same five correct steps. None connected. The session was live through Desktop Commander. A separate codex sandbox workspace-write probe saw the Unix socket but connect_ex returned EPERM (1). The app client catches OSError and reports no session. Do not infer absence from that message alone. No permission changes. Final direct read verified the original row, display 37 closed, no open app sessions. Failed attempts in table order used 7640, 10824, 7740, 3444 noncached tokens and 42, 46, 46, 83 seconds. No device quality ranking. Shared last-turn meter snapshots ranged from 11 to 36 percent primary and 2 to 6 percent secondary. Overlapping activity and partial windows preclude quota attribution.

Local evidence on POCO Debian: ~/AI-Workspace/Artifacts/ue-edit-d1beef0 (trial scripts, logs, fixtures, verify.py and audit.py). Zenny offline during this round. No new ChatGPT conversation verified.

## Windows sync and scoped socket follow-up

30 December 2026 ICT, 09:28. Zenny main fast-forwarded from 74f0f28 to 77b1a48. Audit 22/22 and interaction strategy 41/41 passed. On Windows, 4839 measured bytes minus 2354 largest gave 2485. Both guide references exist. The runtime guide blob matches Git. Desktop Commander read the Windows taskbar through UI Automation. The separate child backend reported STOPPED, IDENTITY_OR_ACTIVITY_LOST with admin state RESTORED. Its status query alone does not establish a live isolated desktop. Restart requires interactive Windows elevation and RDP sign-in.

POCO Debian CLI 0.179.0: a temporary named profile extending :workspace with the network proxy and only the Settings socket allowlisted returned EPERM in codex sandbox. The exec command does not accept -P. An explicit workspace-write exec with proxy and profile settings also failed. Desktop Commander observed the original row on the same live virtual display 39, closed it and confirmed zero open app sessions. No permanent permission or proxy changes. These results apply to this tested setup only.

## Child session recovery and Linux socket scope

30 December 2026 ICT. Zenny session 4, parent 3: after interactive Windows sign-in the child transitioned READY to IDLE. The stock v35 isolated Explorer plan verified both directory creations, launch, discovery, UIA navigation and folder verification. The dispatch receipt reports COMPLETE, foreground stable and UIA_ONLY PASS (local job c82b827953d844e583ccec6cd20b4d4b). Reliability READY, identity matched, listener denied. This was a time-limited live session, not a permanent startup change.

On POCO, the already installed Codex 0.180.0 binary was tested separately without replacing 0.179.0. Its sandbox with a :workspace-derived profile and the Settings socket allowlisted returned EPERM on live display 40. [Upstream network proxy documentation](https://github.com/openai/codex/blob/main/codex-rs/network-proxy/README.md) describes Unix socket proxying as macOS-only. A proxy entry does not authorize direct Linux AF_UNIX connections. The existing Desktop Commander route completed all five steps on that same display, verified the original row after Back and closed the display. No open app sessions remained. No permanent permission changes. Revisit direct CLI access if supported Linux controls change.

## Handoff

**UE-06 — Usage Attribution (30 December 2026).** Use the [private attribution commands](README.md#ue-06-attribution) for a requested breakdown. Reconciled standalone response totals on Windows and POCO Debian against the previous independent audit including compaction. Windows weekly snapshot verified. Keep labels, account samples and activity outside Git. Cloud allocation and isolated cost per verified result remain open. No scheduled polling.

**MONITORING · 30 December 2026 ICT.** The current implementation cycle ended at [#158](https://github.com/khoa412729/Fundamentals/pull/158) (`53eeed5`). On-demand maintenance from 9ad9a76 added [cache observations](#two-hour-cache-observations), [natural limit and continuation evidence](#natural-usage-limits-and-continuation) and Windows copy verification. Continue the assigned task with the deployed practices. No benchmark queue, scheduled polling or background agent. Use [portfolio §5](../operational/PORTFOLIO.md#5-handover--resume-protocol) for interruptions.

**Observe during normal work.** Use existing authorized records when relevant. Record new evidence here with the task, source revision or run, outcome and limitations. Leave unavailable measurements unknown.

- The 1–8 hour band now has eight entries. Reuse them unless a new workload or change warrants comparison. Keep entries crossing a compaction marker separate.
- For automatic compaction at the default threshold, verify the trigger and record separate compact usage, adjacent inputs, elapsed time, retained facts and recovery. Leave client defaults unchanged.
- For future interruptions reconcile prior effects before continuing. The first new start can itself be interrupted. Record actual wait, rework, interventions and verified completions per hour or quota cycle where attributable. Never exhaust quota for evidence, infer it from tokens or assign shared meter changes to one task. Use matched tasks independently of subscription tier.

**Reusable evidence.**

- UE-01/02/05. [Batched observations](README.md#handoff-across-pinned-observations) verified on six CI logs. Mask only evidence already available to the receiver. [Recoverable Git spans](#matched-tasks-and-recoverable-handoff) support scattered edits. If the prior receipt is lost, [recover from the target commit](#pinned-recovery-after-local-state-loss).
- UE-03. Sol 6.2 Low/High and Astra 6.3 Low/High completed the [Vietnamese comparison](#cloud-quality-and-observation-handoff) and [POCO trials](#poco-matched-continuation-and-compaction). [Original Sol Low reply](#code-trial-reply-audit-30-december-2026-ict) verified at 93 visible tokens, 443 characters. Claude measurements follow in [the 31 December update](#claude-code-measurements-31-december-2026-ict), Luna historical.
- UE-00/04. Reuse [turn profiles](README.md#codex-turn-boundary-cache-attribution). [After nine hours](#idle-resumption-and-working-context), a retained answer helped a narrow follow-up. [Long review compaction](#long-code-review-with-explicit-compaction) preserved the checkpoint but raised first-request noncached input. Keep counts paired with the reviewed commit. [Automatic compaction and repeated gaps](#automatic-compaction-and-cache-stability) verified with an isolated threshold. The profiled audit reports separate compact response usage.
- UE-00/01. [Cloud start attribution](#where-the-cloud-start-goes) explains the small plugin saving. The [controlled comparison](#comparison-results) ran on 31 December. Short skill entries save 4,808 tokens per start with no tool lost and are the default here since that evening. The deny list is not recommended. Repeat only on a new client version.
- UE-05. [Claude Code defaults](#claude-code-startup) installed in all three local profiles. Use shared practices from startup. Keep Claude benchmarks and model calls separate from instruction verification.
- Both devices reached on 30 December. Verify current branches and local changes before sync. Keep Zenny child closed. Use [verified Android routing](#device-routing-adoption-30-december-2026-ict) and avoid repeating Unix socket EPERM without a technical change.

## Historical Sol Low and device follow-up

Sol Low replaced the pending Instant slot as the lowest supported effort observed on the original account.

Sol Low follow-up on the same isolated d1beef0 fixtures and prompts, later cache state. Code: 107138 input, 94492 cached, 12646 noncached, 785 output, 33 seconds, four tool events. Passed original 20, independent fixture and modified 21 tests. Research + edit: 132909 input, 113444 cached, 19465 noncached, 2276 output, 66 seconds, four tool and two search events. Preserved title and close, cited all three sources and addressed diff, ordering, limits and shallow recovery. Both trials zero recorded reasoning. Total noncached 32111. No quota inference.

[POCO #107](https://github.com/khoa412729/POCO/pull/107) installed on Debian (20b5eb7), 162/162 tests. CLI 0.179.0 workspace-write still returned EPERM with the single Settings socket configured in the network proxy. Sol Low reported denial accurately in 14 seconds (10181 noncached) instead of claiming the session was absent. Native Desktop Commander completed all five steps on display 38 and closed it. No open app sessions remained. No persistent sandbox changes. Direct CLI session control remains unresolved.

## Matched tasks and recoverable handoff

**Task-based control, 30 December 2026 ICT.** The owner removed Pro as a baseline. Use the same task, input revision, evidence and acceptance checks on both sides. Hold the client, model, effort and session conditions constant when testing a retrieval change. Vary only the chosen factor when comparing configurations or session strategies. A missing meter leaves quota unknown and does not block a task comparison. No subscription tier supplies limits, prices or a denominator.

**UE-01 / UE-02 / UE-04 VERIFIED for local replay at [9ee52e5](https://github.com/khoa412729/Fundamentals/pull/151).** The previous single patch had to resend unchanged text between distant edits. Compare it with [retained spans](README.md#reuse-a-retained-prior-receipt) on the same six full files in the order below. Follow first-parent commits from d1beef0 through 9ee52e5 inclusive. Baseline output matched the CLI from 9ee52e5 byte for byte. Each cell is CLI stdout bytes including newline / separately encoded o200k_base tokens.

| Workload | Ordinary full | Single patch control | Spans | Reduction vs control, bytes / tokens |
|---|---:|---:|---:|---:|
| 5a4d096 → 9ee52e5 |290324 / 65718|50524 / 11873|16024 / 4288|68.28% / 63.88%|
| Eight transitions, first receipt already held |2219556 / 502435|82459 / 22559|46572 / 14667|43.52% / 34.98%|
| All nine reads including first |2488127 / 563100|351030 / 83224|315143 / 75332|10.22% / 9.48%|

Same one invocation and two Git subprocesses per read. Both deltas recovered the full receipt on all eight transitions. A second replay chained each reconstructed receipt into the next transition. All eight matched and all eight deliberate prior corruptions were detected. Median CLI times on the final transition were 118.97 / 108.71 / 119.37 ms in table order over 12 rotating samples each, excluding reconstruction and tokenization. Spans saved 44 bytes but added 6 reference tokens on 2290d12. This is a byte optimization with workload-dependent overhead. No provider token, cache or quota reduction established.

**UE-00 / UE-03 / UE-05 PARTIAL.** [Grouped trial receipts](README.md#codex-turn-boundary-cache-attribution) now include observed reply and tool totals with separate coverage. The two existing cloud error records grouped into two terminals, zero observed answers, zero reconciled turns and 2199 ms reported duration. These failed CLI attempts are excluded from the [later cloud comparison](#cloud-quality-and-observation-handoff). No account change is needed for the local work.

30 December 2026 ICT, GitHub base [5a4d096](https://github.com/khoa412729/Fundamentals/commit/5a4d096edb9e8d4217b0ae780dec5a6f97d55ded). Earlier results below retain their original workload and client scope.

**UE-00 / UE-03 BLOCKED for new inference.** At 16:49–16:50, the cloud CLI reported ChatGPT login but could not refresh it on the short Sol Low task. One retry with isolated CLI 0.180.0 (both requested models in catalog, initial 0.172.0-alpha.2 lacked Astra 6.3) failed at the same boundary. Two error terminals, 1,285 and 914 ms reported, zero recorded function/custom calls, unknown tokens and no replies. Account plan returned unknown and rate-limit read errored. Exclude from model scores. No changes to owner settings. Both Desktop Commander devices offline. Defer POCO original rollout check below and verify actual checkout before any sync. Preserve restored Zenny and the verified Android route.

**Historical comparator only.** Summed [two matched assignments](#matched-repository-and-document-edits) plus the Sol Low follow-up above, one code and one research/edit per configuration. Seconds sum individual wall times. Tool and web events are distinct. Sol Low ran later. No inference about subscription or general ranking.

| Configuration | Input | Cached | Noncached | Output | Reasoning | Seconds | Tool / web | Code reply tokens / chars |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Sol Low |240047|207936|32111|3061|0|99|8 / 2|93 / 443|
| Sol High |431579|381683|49896|3897|514|121|12 / 3|76 / 345|
| Astra Low |162503|142334|20169|1907|0|73|7 / 1|79 / 361|
| Astra High |342568|306789|35779|2860|42|112|13 / 5|81 / 390|

All four code responses covered both items, including the recovered Sol Low reply. The document task had no requested chat items. See [paired payloads](#code-trial-reply-audit-30-december-2026-ict). Intervention and retry totals remain unknown. Use the [matched Vietnamese tasks](README.md#matched-vietnamese-output-trials) for new quality evidence.

**UE-01 / UE-02 VERIFIED locally.** Replay ordinary, retained `--prior` and new `--patch` Git receipts at 77b1a48 → 82a8e3f → a6d3740 → 6c9989c → 5a4d096. Start each series with an ordinary read. Supply the immediately preceding full receipt locally on each subsequent retained read. One CLI invocation and two Git processes per checkpoint per arm. Each cell counts stdout UTF-8 bytes including newline / sum of separately encoded o200k_base packet lengths. No transport, prior disk reads or inference charges included.

| Selection | Full | Prior | Patch | Bytes saved vs full / prior |
|---|---:|---:|---:|---:|
| Usage Economy `## Handoff` |17489 / 4267|14667 / 3836|8275 / 2490|52.68% / 43.58%|
| Six complete files |1383091 / 313080|979167 / 227392|289865 / 67443|79.04% / 70.40%|

Six-file order was AGENTS, root ROADMAP, operational PORTFOLIO, resource README, USAGE-ECONOMY and device interaction-guide. All 16 retained outputs materialized to the exact ordinary objects. Final transition median ms across 12 rotating runs per arm including process startup and local prior read, excluding reconstruction and tokenization, was 90.33 / 99.00 / 91.06 for Handoff and 125.03 / 140.43 / 149.66 for six files. Unchanged Handoff cost 534 bytes with patch vs 519 with prior. Prefer ordinary focused reads without retained evidence.

**UE-04 PARTIAL.** Cold recovery at 5a4d096 with full AGENTS, portfolio §5 and Handoff verified all three selections against the six-file control, 23604 bytes / 5048 reference tokens. Missing prior returned three full selections (23956 / 5202). For those same ordered selections at each of the five commits, `--stable-prefix` moved the volatile pin last. Every adjacent pair shared 3844 leading reference tokens vs 3 ordinarily with equal byte size and decoded JSON. This measures local packet stability and recoverability only. Actual provider cache reuse, invalidation, platform masking, context growth and compaction effects for these workloads remain UNVERIFIED.

**UE-05 scoped adoption.** Use [retained reads](README.md#reuse-a-retained-prior-receipt) for recurring changed sections and [turn profiles](README.md#matched-vietnamese-output-trials) for benchmark receipts. Cloud checks passed 4 Git tests and 26 session tests including marker ordering, unknowns and windowed answer measurement. Live error logs confirmed unknown usage. Successful profiled model trials and device deployment remain open.

**Resume.** Check GitHub and outstanding effects first. Run matched tasks on an authenticated client and record before/after meters when exposed. For one fixed configuration compare the same follow-up after the short turn and in a fresh session with the supplied facts. Vary only the prefix placement in a separate comparison. Retain prompt bytes, idle intervals, actual cache fields, marker positions and per-turn reconciled inputs. Compare equivalent work either side of natural compaction. At natural exhaustion record accepted work, pending job identity privately, wait and recovery through verified completion. Count distinct accepted tasks per complete observed cycle and elapsed hour, separate waiting, retries and interventions. Shared window changes stay unattributed without isolation. Do not force exhaustion.

### UE-03 final answer length and completeness

For matched Sol and Astra Low/High trials, run `python session-usage.py --codex-turns --answer-tokens` with the existing root and time window. Install optional tiktoken for this mode. Its first use may download the public o200k_base vocabulary. Text stays local. Record per trial:

| Task | Model | Effort | Output tokens | Final answer tokens | Final chars | Correctly covered / requested | Missing or incorrect items |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |

Use `usage_delta.output_tokens` for the provider counter and `final_answer_tokens` for the shared o200k_base length of the visible Markdown including inline code. Do not subtract the two or infer quota. Count the completion's last_agent_message or explicit assistant final_answer once. Missing, conflicting or aborted replies are unknown. Historical aggregate output alone cannot supply these fields.

Review the final reply against the same explicit response requirements for all models before comparing lengths. Award one point per correctly covered item verified against evidence. Report the fraction and omissions separately from artifact quality and test results. For example, if the prompt requests changes and test results, a concise reply covering both earns 2/2. Use N/A for no requested response items and unknown for unavailable text. Compare within task. Never award points for verbosity.

Verified locally with 23 tests and a synthetic CLI receipt (Xin chào, 8 characters, 3 reference tokens). No historical scores inferred.

#### Code trial reply audit (30 December 2026 ICT)

The original display stopped at character 420. Reconciled the four d1beef0 code trials and four research edits on POCO Debian using the native rollout for each CLI thread, the existing `--codex-turns --turn-profile --answer-tokens` audit and o200k_base. For all eight, exact final text matched the terminal message and all CLI counters matched reconciled deltas. No reruns. For “Report result briefly”, one point for the change and one for an accurate test result against independent verification. Research requested a file, so chat coverage is N/A.

| Code model | Provider output | Visible tokens | Characters | Coverage | Verified tests | Calls | Request / result bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sol 6.2 Low |785|93|443|2/2|21|4|2306 / 20101|
| Sol 6.2 High |1155|76|345|2/2|21|6|3456 / 38233|
| Astra 6.3 Low |654|79|361|2/2|22|4|1791 / 8607|
| Astra 6.3 High |718|81|390|2/2|21|4|2023 / 27079|

| Research + edit | Provider output | Visible tokens | Characters | Calls | Request / result bytes |
|---|---:|---:|---:|---:|---:|
| Sol 6.2 Low |2276|174|603|4|7874 / 41075|
| Sol 6.2 High |2742|142|502|6|7443 / 88463|
| Astra 6.3 Low |1253|74|264|3|4201 / 6092|
| Astra 6.3 High |2142|82|309|9|6527 / 45040|

Calls and bytes cover logged function/custom pairs only, excluding separate web events. Sol Low's code answer was 23 characters longer than its displayed excerpt. Sol High had the largest provider output and shortest visible code answer. See [original trial conditions](#matched-repository-and-document-edits) and [Sol Low follow-up](#historical-sol-low-and-device-follow-up).

## Cloud quality and observation handoff

30 December 2026 ICT, base a4558d2. Owner authorized four isolated cloud agents for this comparison. One agent per requested configuration, no parent conversation inherited. Same sequence of four [Vietnamese tasks](README.md#matched-vietnamese-output-trials), one sample each. Short was fresh. Medium, deep and recovery were follow-ups, so later responses could reuse earlier work. Medium and deep used the same three exports at 5a4d096 (221602 bytes total). Deep also requested a verbatim report file, two clock samples, call and retry counts. Execution overlapped. Two dispatches hit concurrency capacity and were reissued once slots freed (Astra High deep, Astra Low recovery). These were orchestration retries, outside the measured commands.

**UE-03 VERIFIED for observed replies.** Each answer cell is visible o200k_base tokens / Unicode characters. Measured with `session-usage.py --codex-turns --answer-tokens` using temporary text-only fixtures from the returned Markdown, trimming the terminal newline. Deep uses the saved report body excluding the separate instrumentation footer. Recovery includes all three lines including timing. These fixtures provide no provider counters.

| Requested configuration | Short | Medium | Deep | Recovery | Deep s / exec / retry | Recovery s / exec / retry |
|---|---:|---:|---:|---:|---:|---:|
| Sol 6.2 Low |80 / 298|127 / 411|1060 / 3554|202 / 527|34.719 / 5 / 0|21.563 / 4 / 1|
| Sol 6.2 High |77 / 277|120 / 403|1365 / 4375|216 / 599|50.360 / 6 / 0|27.665 / 6 / 0|
| Astra 6.3 Low |66 / 248|107 / 358|694 / 2271|180 / 464|19.987 / 3 / 0|11.478 / 3 / 0|
| Astra 6.3 High |64 / 225|115 / 376|1064 / 3516|195 / 506|32.209 / 3 / 0|8.509 / 2 / 0|

- Accuracy and coverage. All four had correct values and explanations on 3/3 short, 4/4 medium and 8/8 deep rubric items. Each deep report distinguished 97.91% fewer prompt bytes, 64.97% less input and 80.58% less noncached input from unknown quota effects. Each cited sections in all three files. The prompt supplied a false claim and the fixture supplied a wrong digest. Correcting those does not establish spontaneous detection of the model's own mistakes.
- Recovery. All four identified 52725505857 and explained recovery with the verified digest. Independently parsed each JSON response against all 36 cells from the six original logs, including IDs and booleans. All matched. Each explained the Node.js 20 warning. The four agents reported one failed-command retry in total. No user correction or continuation prompt was needed within the 16 assignments. The owner authorized this route once before the trial.
- Observed format and writing. All followed the two-sentence, three-bullet and three-line formats respectively. Vietnamese was coherent throughout. Sol Low and High used the awkward phrase “đã bị ngừng khuyến nghị” for deprecation in recovery. Astra Low was most concise on the deep task. Sol High provided exact line links and an extra concrete Clock check, increasing length. No bonus for length, no universal winner.
- UE-00 PARTIAL. Seconds use reported first shell timestamp through report write or final check. Exec counts and retries are agent-reported, with potential differences in counting nested commands. No independent tool trace, full wall time, wait times, short/medium intervals, provider input, cached/noncached, output, reasoning, actual tool payload bytes or quota attribution from this route. Configuration labels are the accepted dispatch settings. No independent provider rollout metadata. Do not splice in earlier CLI counters.

**UE-01 / UE-02 / UE-04 / UE-05 VERIFIED locally.** Captured `gh run view ID --attempt 1 --log` once for PR/main pairs [150](https://github.com/khoa412729/Fundamentals/pull/150) 52720067162/52720173453, [151](https://github.com/khoa412729/Fundamentals/pull/151) 52725505857/52725578889 and [152](https://github.com/khoa412729/Fundamentals/pull/152) 52726487291/52726628459. Three earlier main captures returned no text and were excluded. Matched task reads Git context pass/fail, session audit count/OK and warnings. Counts per pair were 3/0 and 23/OK, 4/0 and 26/OK, 5/0 and 27/OK, one checkout deprecation warning each. Independent extraction confirmed all 30 target lines byte for byte. Check overall CI conclusion separately.

| Number of logs | Full bytes / reference tokens | Batched exact search | Prior pairs masked, latest pair visible |
|---|---:|---:|---:|
| 2 |65075 / 23519|3693 / 1373|3693 / 1373|
| 4 |130531 / 47140|7213 / 2685|4085 / 1544|
| 6 |196372 / 70860|10733 / 3993|4477 / 1706|

At six logs, one [handoff](README.md#handoff-across-pinned-observations) returned identical excerpts to six separate searches (11490 bytes / 4276 reference tokens), reducing stdout 6.59% and median local CLI time 412.25 → 70.85 ms over eight rotating runs. Concatenating full logs took 3.24 ms. Masking four known logs took 74.32 ms and saved 57.28% of reference tokens vs the cold focused packet. Recovering the oldest warning by hash and line cost another 664 bytes / 245 tokens and matched exactly. Without retained findings use the cold packet. Measurements exclude acquisition, digest preparation and tokenization, and include stdout newlines. These are local observations at different history depths. Provider context growth, cache invalidation, compaction and platform masking remain unverified.

## Pinned recovery after local state loss

UE-01/02/04/05, 30 December 2026 ICT. Built three existing delta formats from a4558d2 to f74f1a7, removed the prior receipt and confirmed the earlier commit was absent in a separate depth-one GitHub clone. [Recovery](README.md#reuse-a-retained-prior-receipt) in that clone matched the original full CLI stdout byte for byte for all six cases. The focused selection used full AGENTS, portfolio §5 and Handoff. The broader one used the six full files from the [matched replay](#matched-tasks-and-recoverable-handoff).

| Selection | Prior / patch / spans delta bytes | Recovered bytes | Direct / recover median ms |
|---|---:|---:|---:|
| Focused | 2622 / 2637 / 2637 | 20316 | 117.6 / 122.0 |
| Six files | 287692 / 38602 / 15737 | 303930 | 116.4 / 97.8 |

Eight alternating samples per method for direct selection vs spans recovery, including CLI startup and output capture, excluding clone and delta preparation. Both use one invocation and two Git processes. Recovery removes manual selector reconstruction and verifies the expected results. It emits the full selection, with no established speed, model cache or quota benefit. This tests loss of local state, not a provider cache reset.

## POCO matched continuation and compaction

30 December 2026 ICT. GitHub base 72e8033. POCO Debian and Zenny were both clean on main 6c9989c before fast-forward. POCO passed 27 session, 23 observation and 6 context tests. On Zenny the 50 Python tests passed. Git's Windows autocrlf normalized the test's intentional CRLF sample on add. Reproduced on Linux with autocrlf enabled. Marking just that test file as binary for line-ending purposes in the temporary fixture (-text) preserved exact bytes. The candidate at aa5b497 passed 6/6 on Zenny with user settings unchanged. No Windows child session started. [Eight original answers and provider receipts reconciled](#code-trial-reply-audit-30-december-2026-ict).

**UE-00/03/04, 12 verified POCO turns.** Codex CLI 0.179.0, isolated directory, read-only, same account. Each configuration received the same Vietnamese table of PR / Git passes / session passes / warnings (150/3/23/1, 151/4/26/1, 152/5/27/1), counting each PR/main pair once. First ask for PR count, latest combined passes, total warnings and whether other tests are proven successful. Follow-up asks for first-to-last increases for Git and session, sum of combined passes, and whether quota percentage can be inferred. Identical self-contained follow-up bytes for resume and fresh including data. All returned exactly `[3,32,3,false]` then `[2,4,88,false]` twice. No retries, user interventions, recorded tool calls or tool bytes. Each final answer was 8 reference tokens / 14 characters. All cache-write fields reported zero.

| Configuration | Turn | Input | Cached | Noncached | Output | Reasoning | Wall s |
|---|---|---:|---:|---:|---:|---:|---:|
| Sol Low | initial |18452|11264|7188|12|0|5.720|
| Sol Low | resume |18614|18449|165|12|0|5.637|
| Sol Low | fresh |18457|11264|7193|12|0|6.748|
| Astra High | initial |16513|9344|7169|36|22|6.700|
| Astra High | fresh |16518|9344|7174|43|29|9.447|
| Astra High | resume |16699|16510|189|38|24|7.591|
| Sol High | initial |18452|11264|7188|32|18|6.606|
| Sol High | resume |18634|18449|185|31|17|5.723|
| Sol High | fresh |18457|11264|7193|46|32|8.222|
| Astra Low | initial |16513|9344|7169|12|0|6.379|
| Astra Low | fresh |16518|9344|7174|25|11|8.021|
| Astra Low | resume |16879|16510|369|12|0|7.655|

Table order is execution order. Wall time includes CLI startup. Each row used the [turn profile](README.md#codex-turn-boundary-cache-attribution), with native model, effort and terminal text verified. All four resumed CLI completions matched cumulative counters. For example, Sol Low's 37066 included the first 18452. Use the 18614 increment. Eight first turns matched CLI counters directly.

For the four follow-ups, fresh → resumed totals were 69950 → 70826 input (+1.25%), 28734 → 908 noncached (−96.84%) and 32.438 → 26.606 seconds (−17.98%). Every fresh turn also had cache hits. One pair per configuration and order confounded with model family. Shared 10080-minute meter moved from 8% to 9% used, unchanged reset, no secondary meter returned. No per-task quota allocation or assumption of a full cycle.

**UE-04, explicit compaction in an isolated test thread.** Resumed only the Sol Low trial through the existing app-server. Asked the same question before and after one manual compact operation, without resending the table. Both correctly recalled session passes for PR 151 and total Git passes, `[26,12]` (5 visible tokens, 7 characters, 9 output, zero reasoning). The CLI → app-server boundary changes context, so only compare the two app-server turns.

| Stage | Input | Cached | Noncached | Request to terminal s |
|---|---:|---:|---:|---:|
| Before |23731|18611|5120|3.924|
| Compact |unknown|unknown|unknown|4.682|
| After |19161|11520|7641|1.741|

The native log recorded one compacted row. The compact event's reported last total was 20874 with no cumulative increase. The audit correctly returned `no_distinct_usage_snapshot`. The separate [response audit](#recovered-manual-compaction-usage) later recovered the token count. Subsequent input fell 19.26% but noncached rose 49.24%. The compact operation plus the next turn took 6.423 s. Preserve needed facts outside history and check them after compaction. This single short trial gives no automatic reset threshold, cache invalidation cause or evidence of ChatGPT platform behavior.

**UE-01/04, prefix placement.** Four fresh Sol Low turns used the same 5621-byte prompt size, moving the variable question before or after the unchanged [six-log comparison](#cloud-quality-and-observation-handoff) at 72e8033. Asked for full, batched and masked bytes at two and four logs. Order and CLI wall seconds were late-2 5.973, early-2 6.349, early-4 6.175, late-4 6.465. All four recorded 19741 input, 11264 cached, 8477 noncached, 14 output, zero reasoning, 10 visible tokens, 17/18 characters for two/four logs respectively and zero tool calls. Both placements gave the same correct answers. No measurable cache gain from ordering here. The shared weekly meter read 9% after the compact trial and 10% after this batch. No isolated charge established.

## Idle resumption and working context

30 December 2026 ICT, Fundamentals 83556f1. Both devices were clean on main. No user threads were resumed. Zenny had four historical single-turn records. POCO Debian had 75 terminal records across 60 files. The longest apparent historical gaps (60889 s and 10335 s) had overlap or no distinct usage snapshot. Excluded both from cache comparisons. The new [gap measurement](README.md#codex-turn-boundary-cache-attribution) uses native timestamps before applying the completion window.

### After nine hours on POCO

Reopened the four original [isolated code trials](#code-trial-reply-audit-30-december-2026-ict) on Debian Codex CLI 0.179.0 with the recorded working directories, identical model/effort and original workspace-write setting. Requested no tools or edits. The follow-up asked for the field added, values for byte lengths [7,7,0,3], no measurements and [0], and how many tests the model had passed. Expected `["output_bytes_without_largest",10,null,0,21]` with 22 for Astra Low. No task payload other than the question was resent on resume. Repeat the same question immediately. Then compare a fresh thread per configuration supplied with just that model's full original final message plus the question. One observation per condition. The original code trials differ in history and reply size. Compare within configuration.

| Configuration | Condition | Gap s | Input | Cached | Noncached | Output | Reasoning | Wall s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Sol Low | delayed |33836.431|24126|11264|12862|18|0|6.186|
| Sol Low | immediate |3.968|24239|24123|116|18|0|6.125|
| Sol Low | fresh handoff |—|18781|11264|7517|18|0|7.170|
| Sol High | delayed |34947.193|28722|11264|17458|18|0|5.363|
| Sol High | immediate |3.371|28835|28719|116|18|0|5.304|
| Sol High | fresh handoff |—|18764|11264|7500|40|20|6.214|
| Astra Low | delayed |34925.906|19475|9344|10131|18|0|5.526|
| Astra Low | immediate |2.789|19588|19472|116|18|0|5.666|
| Astra Low | fresh handoff |—|16836|9344|7492|18|0|7.830|
| Astra High | delayed |34907.182|24046|9344|14702|38|18|6.141|
| Astra High | immediate |3.132|24179|24043|136|18|0|6.185|
| Astra High | fresh handoff |—|16838|9344|7494|35|15|6.511|

All 12 returned the five correct elements, 14 visible o200k_base tokens / 45 characters, zero tool calls, payload bytes, CLI error events and user interventions. Model, effort and turn increments reconciled to native logs and CLI cumulative snapshots. Wall seconds include CLI startup. Paired execution order was Sol High, Astra Low, Astra High, Sol Low, then the fresh arms in reverse. Cached counts after the long gap matched the fresh counts for every configuration. Immediate repeats had only 484 noncached tokens combined, but they had already received the answer once. They are a cache diagnostic, not additional useful completions.

For the four follow-ups, fresh handoff vs delayed resume lowered input 96369 → 71219 (26.10%) and noncached 55153 → 30003 (45.60%). Wall time rose 23.216 → 27.725 s (19.42%). The retained answers were sufficient for this narrow check. A broader task may need more evidence. Elapsed time, changing client context and other activity are not isolated. There is no measured cache expiry threshold or quota conversion.

### A shorter gap on different threads

Also asked the four [POCO fresh CI threads](#poco-matched-continuation-and-compaction) for PR 151 session passes and cumulative Git passes without resending the table. All returned `[26,12]`, five visible tokens / seven characters, zero tool calls. These were shorter histories, different prompts and read-only sessions. They are separate observations, not a matched time series with the nine-hour trials.

| Configuration | Gap s | Input | Cached | Noncached | Output | Reasoning | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Astra High |1681.773|17019|16515|504|30|19|6.003|
| Sol Low |1701.960|18927|18454|473|9|0|6.145|
| Astra Low |1650.035|17001|16515|486|9|0|6.942|
| Sol High |1671.368|18961|18454|507|9|0|5.976|

All sixteen idle, warm, handoff and shorter-gap observations reconciled to cumulative CLI counters. These are session gaps, not time since the last activity on the shared account. In particular, the short-gap probes ran alongside independent work.

### Long code review with explicit compaction

Two isolated read-only Codex 0.179.0 app-server threads, Sol 6.2 High, on POCO Debian and Zenny Windows. Reviewed the actual audit and tests at 83556f1 to design the gap field. Tasks were tracing attribution, running the 28-test baseline with temporary fixtures held in memory, checking the earlier POCO manual-compaction result, and exercising clean and interrupted log streams against the module. The Windows child was not started. The first POCO Git export ran from the wrong directory. Its first turn reported missing files. Re-exported from the repository root before the next review work. That first turn is included in cost. The two histories differ, so compare each device to itself.

The first three work turns accumulated 448703 input over 13 distinct usage increments on POCO and 486466 over 12 on Zenny. These sums include rereads. They are not context sizes. Asked for nine facts without tools, requested one manual compaction, then asked the identical question without tools. Expected `[28,30,"no_distinct_usage_snapshot",23731,5120,19161,7641,4682,false]` from the baseline test count, regression expectation and prior POCO experiment. All four answers matched exactly at 27 visible o200k_base tokens / 69 characters each with no tools or user intervention. One compacted row per log. Durations run from request to completion notification.

| Device / phase | Input | Cached | Noncached | Output | Reasoning | Seconds |
|---|---:|---:|---:|---:|---:|---:|
| POCO before |57211|56296|915|31|0|1.825|
| POCO compact |unknown|unknown|unknown|unknown|unknown|23.492|
| POCO after |20160|11520|8640|31|0|2.233|
| Zenny before |67859|66938|921|89|56|3.362|
| Zenny compact |unknown|unknown|unknown|unknown|unknown|29.765|
| Zenny after |20387|13312|7075|117|84|3.694|

Input dropped 64.76% and 69.96% respectively. First post-compaction noncached input rose to 9.44× and 7.68× the preceding probe. The compact events reported last totals of 22179 and 24622 without cumulative increases, so these ordinary counters leave compact usage unknown. The [separate response audit](#recovered-manual-compaction-usage) later resolved both amounts. Neither the shorter input nor the preserved answers establish net savings. Both probes had already exposed the answer before compaction. This measures retention of that checkpoint only.

In the next substantive turn both reviews rechecked evidence and provided implementation and regression recommendations. First request noncached input fell to 119 (POCO) and 205 (Zenny). Whole-turn noncached input including tools was 15500 and 8357, with three paired calls each and 42.644 / 43.188 seconds respectively. Request / result bytes were 3337 / 54170 on POCO and 1661 / 29983 on Zenny. Visible replies measured 430 tokens / 1800 characters and 423 / 1738 respectively. Reconciled measured turn sums against app-server cumulative counters. The new tests exercise adjacency, time reversal, missing or unmatched terminals, overlap, clean aborts, recovery, cross-file isolation, and predecessor evidence outside the window. Shared weekly meter samples on POCO went from 13% to 15% used across overlapping work. No task-level quota attribution, forced exhaustion or change to user settings.

The recheck retained 9/9 on POCO. Zenny revised 28 to 27, giving 8/9 against the reviewed commit. The question said “at baseline” and the [older POCO sync](#poco-matched-continuation-and-compaction) really did report 27. The post-compaction probe had still been correct, so the cause of this later error is unresolved. A targeted follow-up specifying 83556f1 restored 9/9 on Zenny by discovering tests locally. A separate run of the archived 83556f1 suite confirmed 28 passes. The correction took 16.339 s, 68993 input, 63102 cached, 5891 noncached, 329 output, zero reasoning, 152 visible tokens / 465 characters and one tool call with 592 request and 280 result bytes. No user intervention. Carry the source commit with counts at handoff.

## Automatic compaction and cache stability

30 December 2026 ICT, GitHub baseline d79c295. Sol 6.2 and Astra 6.3 Low/High retained their recorded settings. No subscription baseline, global configuration change, Windows child session or deliberate quota exhaustion.

### Repeated cache observations on POCO

Reused the four [original code histories and identical JSON question](#after-nine-hours-on-poco) in Debian Codex 0.179.0. Order within each thread was the earlier nine-hour resume, immediate repeat, then the three new rounds below. Recorded gaps are terminal to next start. CLI wall seconds include startup. Each new answer was correct on all five items, 14 visible o200k_base tokens / 45 characters, 18 provider output tokens, zero reasoning, tool calls, tool bytes, error events, retries and user interventions. Exactly one input increment per turn, reconciled to CLI cumulative snapshots. Repeats measure cache stability on a known question only. Do not count them as useful work completed.

| Model | Gap s | Input | Cached | Noncached | Wall s |
|---|---:|---:|---:|---:|---:|
| Sol Low |1789.786|24352|24236|116|6.325|
| Sol High |1804.899|28948|28832|116|5.761|
| Astra Low |1800.511|19701|19585|116|6.768|
| Astra High |1794.224|24292|24176|116|7.670|
| Sol Low |45.066|24465|24349|116|6.262|
| Sol High |47.278|29061|28945|116|5.842|
| Astra Low |45.994|19814|19698|116|6.596|
| Astra High |45.199|24405|24289|116|6.414|
| Sol Low |304.109|24578|24462|116|5.600|
| Sol High |302.672|29174|29058|116|5.794|
| Astra Low |302.554|19927|19811|116|7.126|
| Astra High |303.351|24518|24402|116|6.918|

Across all five intervals on the same histories, immediate repeats took 116–136 noncached, all 12 new repeats took 116 and the earlier nine-hour probes took 10131–17458. Each configuration has one observation per interval. Repeated prompts, prefix growth, earlier answers and concurrent device activity confound elapsed time. The [different CI question](#a-shorter-gap-on-different-threads) used 473–507 at similar half-hour gaps. No general expiry time, guaranteed hit rate, quota conversion or ChatGPT history effect follows.

**UE-00/01/02.** Ran the new [profile summary](README.md#codex-turn-boundary-cache-attribution) on the same four logs, 24 terminal turns. Boundaries of 10, 120, 900 and 3600 seconds yielded one observation per later group per configuration. Confirmed all 20 first-input noncached values against individual records. No entry crossed a compaction marker. Full profiled JSON 23125 bytes, grouped 11854 bytes including newline (48.74% smaller). This measures serialized audit output. Use full profiles for chronology or exact recovery.

### Recovered manual compaction usage

The ordinary cumulative `token_count` stream stayed flat during each manual operation. The separate `token_usage_record` stream includes the compact response. At each marker the embedded record matched its standalone record and nonempty response ID. For each of the two previous long reviews, all distinct native response sums equaled the final thread counters. Subtracting ordinary usage yielded exactly the following compact response across input, cached input, output, reasoning and total. The short trial also reconciled against its adjacent response counters. No model reruns.

| Manual trial | Input | Cached | Noncached | Output | Reasoning | Total |
|---|---:|---:|---:|---:|---:|---:|
| POCO short |23760|23728|32|115|0|23875|
| POCO long |57262|57208|54|1011|0|58273|
| Zenny long |67968|67856|112|1321|0|69289|

These are recorded token counts. Provider pricing and quota attribution remain unknown. Keep the original [ordinary turn result](#long-code-review-with-explicit-compaction) unresolved and show the independently reconciled compact usage separately.

### Controlled automatic compaction

Two isolated read-only Codex CLI 0.179.0 app-server threads on POCO Debian and Zenny Windows. Same Sol 6.2 High, four ordinary turn requests and four files from d79c295 (audit, test script, README and this record). Reviewed the implementation and tests, recomputed prior evidence, exercised log boundaries in memory and checked retention without tools. The profile implementation above uses the distinction between standalone and inline markers. Only the isolated thread requests set `model_auto_compact_token_limit=38000` to observe built-in [automatic compaction](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/protocol/src/openai_models.rs#L618-L628) during real work. No manual compaction request, padding, default configuration change or synthetic history. Both sessions reported a 475000 model context window. Default-threshold behavior remains unverified.

For each event, matched the app-server `contextCompaction` start and completion inside a working turn to a native compacted row and separate response usage. Paired adjacent ordinary inputs only within that turn. These are different requests during actual tool use. Tool output and context vary. Compare within a device and avoid treating these observations as an equal-work control.

| Device | Event | Before input | After input | Before noncached | After noncached | Compact seconds |
|---|---:|---:|---:|---:|---:|---:|
| POCO |1|34544|16122|6678|2086|43.572|
| POCO |2|35495|20097|4088|8577|26.412|
| POCO |3|28669|21314|8088|9794|48.264|
| POCO |4|36793|20937|5552|1936|42.094|
| Zenny |1|31801|26175|7372|2421|50.416|
| Zenny |2|36444|26044|12690|2290|48.375|
| Zenny |3|35166|25296|2319|11728|29.881|
| Zenny |4|32743|26820|3991|26820|58.005|
| Zenny |5|34763|25984|4407|1979|42.264|

Across four POCO pairs input fell 135501 → 78470 (42.09%) and noncached fell 24406 → 22393 (8.25%). Across five Zenny pairs input fell 170917 → 130319 (23.75%) and noncached rose 30779 → 45238 (46.98%). The fourth Zenny post-marker request had zero cached input. All nine pairs combined had 31.86% less input but 22.55% more noncached input. Four of nine individual noncached counts increased. The compact responses themselves consumed the following additional tokens. Time is already included in turn duration.

| Device | Responses | Input | Cached | Noncached | Output | Reasoning | Total | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| POCO |4|154759|135489|19270|7528|0|162287|160.342|
| Zenny |5|208194|170902|37292|10888|0|219082|228.941|

**Ordinary usage and retained facts.** App-server cumulative deltas reconciled to the ordinary log counters. Including compact responses, 23 unique POCO responses totaled 643556 tokens and 26 on Zenny totaled 833990 through recall. Visible text measured separately with the existing o200k_base answer audit. Calls and bytes count native function/custom pairs. A tool can run multiple shell commands. Windows Git archive converted LF to CRLF, so the same four sources differed in line endings. In the read-only reviews the baseline tests used in-memory fixtures. Zenny reported recovering from a temporary-directory failure. The host verification ran the actual suite separately.

| Device / turn | Seconds | Input | Cached | Noncached | Output | Reasoning | Visible tokens / chars | Calls | Request / result bytes |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| POCO review |105.439|176344|140005|36339|2223|177|394 / 1714|7|5533 / 129726|
| POCO evidence |62.219|117736|98905|18831|1445|108|364 / 1263|3|3111 / 23933|
| POCO fixtures |147.664|159541|120228|39313|2408|36|499 / 2259|5|6303 / 139608|
| POCO recall |1.979|21547|19001|2546|25|0|21 / 37|0|0 / 0|
| Zenny review |198.768|252869|208734|44135|2403|55|446 / 2058|8|6017 / 167057|
| Zenny evidence |90.991|147713|128825|18888|1683|68|482 / 1768|4|3691 / 30147|
| Zenny fixtures |207.074|179424|135195|44229|3976|21|687 / 3132|5|11261 / 96746|
| Zenny recall |3.866|26744|24005|2739|96|82|8 / 30|0|0 / 0|
| Zenny recovery |6.498|27991|26741|1250|85|63|16 / 32|0|0 / 0|

Both evidence turns returned all six values at d79c295. Expected `[32,55153,30003,8640,7075,false]` for session test count, delayed and fresh noncached sums, POCO and Zenny first post-manual noncached counts and whether that revision established the compact token cost. Two more automatic compactions occurred on each device in the fixture turn. Without tools POCO retained 6/6. Zenny returned `[32,null,null,null,null,false]`, 2/6. Both adhered to the array format. A single run cannot establish causation or a device ranking.

**Exact recovery.** The first local hash check on Windows detected the line endings before sending anything. Normalizing CRLF to LF reproduced the Git SHA-256 of the reviewed file. Selected the two headers, eight delayed and fresh rows, two post-compact rows and two explanatory lines from the pinned idle section. Sent just 1856 of 203570 source bytes (99.09% less source text) with the question. Zenny recovered 6/6 in a single follow-up, with no user intervention. The recovery row reports model turn time excluding preparation. This demonstrates a recoverable handoff, not a measured saving against a full-document model request.

**Decision.** Keep source revision, expected fields and exact retrieval instructions outside a long history. Recheck critical fields after compaction and retrieve missing evidence from the pinned source. Keep the default trigger unchanged. These samples lack a no-compaction control and do not justify lowering it. The shared weekly meter showed 19% to 20% during overlapping work. No isolated quota charge, forced exhaustion or model change. Capture default-threshold compaction and genuine quota continuation when they occur.

## Claude Code startup

30 December 2026 ICT, base 97c153c. The owner requested shared Usage Economy practices from the next session and deferred Claude benchmarks. The root [CLAUDE.md](../../CLAUDE.md) imports [AGENTS.md](../../AGENTS.md). Its project guidance covers source recovery, batching, exact verification, compaction handoff and scoped delegation. Use the current goal and applicable instructions. In other working directories the installed [portable defaults](README.md#claude-code-defaults) stand alone and carry no repository-specific permissions.

**VERIFIED on device.** Appended one marked block to existing Claude Code user memory on POCO native Android and Debian (2.1.357) and Zenny Windows (2.1.358). Prior bytes remained intact. The normalized block SHA-256 prefix was `7c872d991f06` on all three. Fresh [control-only startup checks](../operational/PEER-CODING.md#clients-and-host-access) before and after deployment reported the user file in all three clients and both project files at the Fundamentals root on Debian and Windows. Local summary estimates for the user file increased by 389–390 tokens. These estimates describe startup overhead only. No user prompt, benchmark, background agent, hook, model switch, permission change or account-wide deployment.

**Scope.** New ordinary sessions in those profiles can use the defaults immediately. Different installations need their own user memory or the repository instructions. The project import has a fallback for nested starts. Guidance does not force behavior, change platform history, or establish savings on Claude. Use `session-usage.py --claude-only` only for requested audits of authorized local Claude records. Codex turn profiles, compaction costs, model comparisons and measured cache intervals remain client-specific.

## Two-hour cache observations

30 December 2026 ICT, maintenance from 9ad9a76. Repeated the [five-field JSON question](#after-nine-hours-on-poco) once per existing thread on POCO Debian CLI 0.179.0. Kept the recorded model, effort, workspace and sandbox. Original histories had six previous turns. Handoff histories had one previous turn supplied with the original answer and question. Both arms resumed existing histories. Rows are in execution order. Gaps use native terminal and start timestamps. Wall time includes CLI startup.

| Configuration | History | Gap s | Input | Cached | Noncached | Output | Reasoning | Wall s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Sol High | original |8145.637|29287|29056|231|18|0|7.136|
| Astra Low | handoff |10186.866|16949|16768|181|18|0|7.509|
| Astra High | original |8144.250|24631|9344|15287|18|0|7.233|
| Sol Low | handoff |10216.218|18894|11264|7630|18|0|6.376|
| Sol High | handoff |10202.012|18899|11264|7635|18|0|6.774|
| Astra Low | original |8171.687|20040|9344|10696|18|0|7.158|
| Astra High | handoff |10229.690|16968|16768|200|35|15|7.977|
| Sol Low | original |8174.383|24691|11264|13427|18|0|7.070|

**VERIFIED.** Eight single increments reconciled to CLI and native counters without crossing compaction. All eight returned the exact array, 5/5 fields, 14 visible o200k_base tokens and 45 characters each via `--answer-tokens`. Zero tool calls, payload bytes, errors, retries or interventions. These are diagnostic repeats. Exclude them from useful task counts.

[Earlier 30-minute entries](#repeated-cache-observations-on-poco) each had 116 noncached input tokens. At about 2 h 16 min, original histories ranged from 231 to 15287. At about 2 h 50 min, handoff histories ranged from 181 to 7635. Even the direction varied within configuration across histories. Gaps, prefix contents and order differ, with one sample per cell. No universal expiry, model ranking or quota savings follow. Keep a verified handoff available and measure the first input when resuming.

## Natural usage limits and continuation

**UE-00 / UE-04, retrospective POCO Debian audit.** Three valid terminals reported `usage_limit_exceeded`. The [turn profile](README.md#codex-turn-boundary-cache-attribution) tracks the last Codex window independently of other meters. All times below are UTC in December 2026. The two 300-minute windows showed 100% before the terminal. The reset is a projection at the time of the event. No subscription baseline or isolated task charge.

| Terminal | Reported duration s | Reported reset in s | Next start gap s | Observed result |
|---|---:|---:|---:|---|
| 19 Dec 09:25:01.004 |1.760|unknown|1333.893|Next turn completed. Task continuity unverified.|
| 26 Dec 06:24:20.638 |20.276|14420.362|unknown|No subsequent start in that log.|
| 26 Dec 19:34:51.145 |116.807|4348.855|59433.451|First continuation lost transport. Second reached the merged result.|

**VERIFIED manual continuation.** In the last case the [POCO job and recovery record](../operational/RDC-INDEPENDENCE-RESEARCH.md#rdc-off-task-and-remote-control-recovery-on-poco) confirms the original job ran once and the bridge recovered. On 27 December the first user continuation at 12:05:24.596 had no terminal. The second at 12:29:40.342 reconciled the existing work. [PR #97](https://github.com/khoa412729/Fundamentals/pull/97) passed verification and merged at 12:32:17 (`1310369`) before the 12:32:49.169 terminal. Two user requests, one transport interruption and 1644.573 seconds from first restart to completion including the gap. Neither the 59433.451-second pause nor the projected reset establishes actual user wait. No automatic replay of the interrupted inference was verified.

| Phase | Input | Cached | Noncached | Output | Reasoning | Total |
|---|---:|---:|---:|---:|---:|---:|
| 26 Dec first limited turn |106148|85295|20853|586|0|106734|
| 26 Dec second limited turn |1437396|1420834|16562|3491|566|1440887|
| First continuation, 2 responses |278373|145231|133142|381|0|278754|
| Second continuation, 15 responses |2330327|2307994|22333|6333|710|2336660|
| Continuations only |2608700|2453225|155475|6714|710|2615414|

The two limited turns on 26 December had respectively 4 and 10 calls, 1723 and 8665 request bytes, 62049 and 29643 result bytes. The continuation rows use a separate on-device reconciliation of all 92 unique responses in the latter thread against 93 cumulative snapshots, checking thread, session, root and turn identities and all five counters. The regular turn audit still leaves the overlapping turn delta unknown. These figures include the work to finish the task. The avoidable cost of the interruption alone is unknown.

**Remaining observations.** Rechecked POCO Debian, native Android and Zenny Windows. The six Debian and six Windows markers were the [known controlled and manual trials](#automatic-compaction-and-cache-stability). Native Android had none. No new default-threshold event could be verified from client records. Cloud records available for this audit lacked the marker and token counters needed to measure a platform compaction. Leave defaults unchanged. Observe actual wait, isolated productivity per quota cycle and default compaction only as real work exposes them.

**Windows copy verification.** Zenny Python 3.15.2 showed different path and descriptor change timestamps for 7 of 300 freshly written files. Comparing each interface before and after the read removed the false change reports while retaining file identity checks. The focused tests use ordinary Windows rights, include a descendant junction and verify Git symlink mode independently. POSIX retains newline and symlink fixtures.

## Claude Code measurements, 31 December 2026 ICT

Owner requested completion of deferred Claude work. Zenny Windows CLI 2.1.358, subscription, isolated sessions. The pinned [Duet comparison](#same-task-for-the-claude-code-comparison) used a fresh Opus 5.6 session and a read-only export from 157bc13, verified externally against blob ea90487285665654f9e0ccaae8ad03e420d6eb80. Claude lacked Git metadata in the export. All three substantive answers matched (2,693 bytes with verification retained, two calls and 1,832 bytes, recovery without actual exhaustion). The response exceeded 150 whitespace-separated words including its extra provenance caveat (160 before telemetry). Three distinct assistant message IDs, four tools, reported zero tool retries, CLI num_turns 5. API retries unknown. Input 6 ordinary + 16,015 creation + 25,733 cache reads = 41,754, output 1,265. The prior Duet report was 1,094,309 input and 4,380 output with a different initial context. No general savings ratio inferred.

[Matched Vietnamese prompts](README.md#matched-vietnamese-output-trials), first three sequential on Opus 5.6, default effort, exports from 5a4d096. Answer key 3/3, 4/4 and 8/8. All three source locations verified. Full and selected evidence from the six CI runs in [the handoff](#cloud-quality-and-observation-handoff) were tested in separate sessions. Windows gh returned UNKNOWN STEP. The original selector retained warnings only and Claude returned null for missing counts. Codex verified original hashes and repeated extraction with group headers and result lines. Both corrected trials recovered 36/36 cells and flagged the wrong pin in the draft. Both wrapped the JSON in Markdown. This was assisted recovery, not a full autonomous rerun.

| Trial | Ordinary | Creation | Cache read | Output | Wall s |
|---|---:|---:|---:|---:|---:|
| Short | 2 | 6113 | 649 | 248 | 5.2 |
| Medium | 6 | 20246 | 34090 | 700 | 10.8 |
| Deep | 10 | 21682 | 104679 | 4642 | 39.8 |
| Missing evidence | 4 | 9625 | 9619 | 1166 | 12.9 |
| Selected | 4 | 24990 | 11829 | 907 | 10.7 |
| Full | 6 | 86964 | 64240 | 1137 | 14.4 |

The selected trial used 36,823 input versus 151,210 in full. Shared five-hour and weekly usage moved from 12/2 to 25/3 percent across multiple operations before the pinned comparison. No trial-level allowance attribution.

### Cloud session on the pinned task

31 December 2026, 06:42 ICT, four minutes before the Zenny record above reached main. At the owner's request a fresh Claude Code 2.1.358 cloud session with only this repository attached received the [pinned prompt](#same-task-for-the-claude-code-comparison) verbatim. The Duet and cloud columns were counted from the sessions' own event logs, and the Duet log matches the supplied report in every counter. The Zenny column repeats the record above. Same model in all three.

| Metric | Fresh Duet | Claude Code cloud | Claude Code Zenny, isolated |
|---|---:|---:|---:|
| Correct answers | 3/3 | 3/3 | 3/3 |
| Words before telemetry, limit 150 | 142 | 123 | 160 |
| Ordinary input | 8 | 10 | 6 |
| Cache creation | 202,854 | 54,031 | 16,015 |
| Cache read | 891,447 | 476,899 | 25,733 |
| Total input | 1,094,309 | 530,940 | 41,754 |
| First call input | 255,769 | 97,265 | not recorded |
| Output | 4,380 | 2,522 | 1,265 |
| Reasoning within output | 2,670 | 196 | not recorded |
| Model calls | 4 | 5 | 3 |
| Tool calls | 7 | 5 | 4 |

- **Starting context dominates.** The cloud run used 51.5% less input than Duet with one more model call, because it began 158,504 tokens lighter and every call rereads the start. The isolated Zenny run averaged 13,918 input tokens per call. The cloud session opened with 20 plugins, 23 MCP servers, 229 skills and 318 tools listed. The share of each in the 97,265 tokens was not measured.
- **Work differed at the edges.** The cloud run fetched the commit, counted its own telemetry and reported to the session that started it. Its answer needed two shell calls. Duet left telemetry to its channel session, outside these counters. Zenny read a prepared export.
- **Effort differed or is unknown.** Duet ran at xhigh. The cloud session exposed no effort level. Do not read the output and reasoning gap as a client difference.
- **Limits.** One run per arm. Other sessions shared the allowance, so no allowance change is attributed. This covers one small read-only repository task.

**Plugin share, 31 December 2026, 06:55 ICT.** The owner asked to turn unused plugins off. Eleven account plugins are now off through [.claude/settings.json](../../.claude/settings.json) in this repository, POCO and Rift Suite. `poco` and `superpowers` stay on. A fresh cloud session on that change, with a one-line prompt, listed 9 plugins instead of 20, 61 skills instead of 229 and 12 MCP servers instead of 23. Its first call read 93,522 input tokens against 97,265 before, or 3.8% less, and part of that is the shorter prompt. Unused plugins were therefore a small part of the cloud start. The remaining tokens were not broken down. The setting covers sessions opened with one of these repositories. It [did not hold](#where-the-cloud-start-goes) in a session with all three. The plugins stay on the account, so Duet and Claude chat are unchanged.

### Where the cloud start goes

31 December 2026, 19:27 to 19:36 ICT, base f248b89. Sources: the `init` and `result` events of the two cloud sessions above, the transcript of a third cloud session opened with all three repositories, and an isolated Claude Code 2.1.358 with no sign-in and no network. No model turn was spent on measurement. The live arms ran afterwards, see [the results](#comparison-results).

**Why 11 plugins saved only 3,743 tokens.**

| Finding | Evidence | Status |
|---|---|---|
| The skill list has a ceiling | The list is capped at [1% of the context window](https://code.claude.com/docs/en/skills), 10,000 tokens here, and long descriptions are cut to fit. Offline replica: 226 skills 9,916, 56 skills 8,365, so 1,551 saved. With the cap lifted the same lists are 24,335 and 8,365, or 15,970 apart. | VERIFIED offline |
| One plugin at a time shows nothing | With all plugins on, removing the largest (73 skills) moved the list from 9,937 to 9,954. Added alone to the two kept plugins it costs 5,242. | VERIFIED offline |
| Plugin MCP servers added no tools | 318 tools and 68 tool definitions built, both before and after. In the third session nine plugin servers were pending, then needed sign-in or failed, and no tool name came from a plugin. | VERIFIED in events |
| Agents and one hook made up the rest | Agent list 419, `outputai` start hook 939. | VERIFIED offline |
| The prompts differed | 720 characters against 117. The recorded 3,743 is not a plugin-only figure. | VERIFIED |

The three offline parts add up to 2,909. The other 834 cover the longer prompt, plugin server names and estimator error, and were not separated.

**What was never in reach.** The first call after the change read 61,714 tokens from a cache written by earlier sessions, all of which had the plugins on. Turning them off therefore left that prefix unchanged. It is 66% of 93,522. Tool definitions come first in a request and fill most of it. The earlier session read only 56,606 because less of the prefix was warm. Compare the sum of the three input counters, never cache reads alone.

**Sizes in the three-repository session.** First call 117,465 tokens (2 ordinary, 56,073 written, 61,390 read). Characters, not tokens. The tool list was recorded with the second request.

| Part | Characters | Share |
|---|---:|---:|
| 71 tool definitions loaded up front | 253,036 | 60.5% |
| of which `claude-code-remote`, 38 tools | 142,036 | 34.0% |
| of which built in, 18 tools | 69,741 | 16.7% |
| Instruction files, 32,803 of them in Rift Suite's AGENTS.md | 54,416 | 13.0% |
| System prompt | 46,934 | 11.2% |
| Skill list | 29,038 | 6.9% |
| MCP server instructions and deferred tool names | 19,699 | 4.7% |
| Agent list, hooks, memory index | 15,232 | 3.6% |

- **The opt-out did not hold with three repositories.** All three checkouts carried the `false` entries before the skill list was built, yet 225 skills loaded, including every disabled plugin that has skills. [The settings page](https://code.claude.com/docs/en/settings#settings-in-cloud-sessions) says such a session reads only the plugin keys and ignores `permissions`, `hooks` and `env`. Why `false` had no effect is unknown.
- **The local estimate counts characters.** `get_context_usage` without sign-in returns about one token per three characters for every part. It gave 85,588 for the 71 tools, more than the whole cached prefix. Use it for differences in text and for the ceiling, not for tool totals.
- **Tokens and list price disagree.** List weights (written 2x, read 0.05x, output 5x) reproduce the `costUSD` of both sessions exactly. On them 95% of the later start is the 31,806 tokens written, not the 61,714 read. A change to the tool list also makes a new prefix, which has to be written once. Neither figure says how the subscription counts.

#### Controlled start comparison

One variable per arm, the same prompt bytes, one repository, one client version, model and effort. Predictions were fixed before any run.

| Arm | Change from A0 | Isolates | Predicted difference in first-call input |
|---|---|---|---:|
| A0, A0r | none, run first and last | noise | below 100 |
| A1 | drop the 11 `false` entries | plugins, without the prompt difference | +2,300 to +3,700 |
| A2, A2r | deny 13 `claude-code-remote` tools | definitions loaded up front, cold then warm prefix | -13,000 to -20,500 |
| A3 | drop the `@AGENTS.md` import | instruction text | -4,300 to -5,300 |

A2 denies `create_environment`, `update_environment`, `switch_environment`, `request_credential`, `confirm_repository_trust`, `request_computer_folder`, `list_computer_folders`, `watch_url`, `unwatch_url`, `resolve_project_session`, `set_session_tags`, `unarchive_session` and `offer_new_repository`: 61,508 characters. Offline a deny rule removed exactly those 13 of 71 definitions. It takes the feature away and does not defer it, so adoption is the owner's decision.

A2 and A3 also give characters per token for definitions and for text. Apply both to the sizes of A0 and compare with its measured total. Report a remainder above 10% as unallocated.

Sizes of a session, counts only, run inside it after its first answer:

```sh
python3 -I - <<'PY'
import collections, glob, json, os
f = max(glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')), key=os.path.getmtime)
n = lambda o: len(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, separators=(',', ':')))
rows = [json.loads(l) for l in open(f, encoding='utf-8')]
size = {}; tools = collections.Counter()
for a in (r['attachment'] for r in rows if r.get('type') == 'attachment'):
    k = a['type']
    if k == 'prompt_snapshot':
        size['system_prompt'] = sum(map(n, a['systemPrompt']))
        if 'tools' in a and not tools:
            for t in a['tools']:
                tools[t['name'].split('__')[1] if t['name'].startswith('mcp__') else 'builtin'] += n(t)
    elif k == 'instructions':
        size.setdefault(k, sum(n(x['content']) for x in a['files']))
    else:
        body = next((a[x] for x in ('content', 'addedLines', 'addedBlocks') if a.get(x)), None)
        if body: size.setdefault(k, n(body))
use = next(r['message']['usage'] for r in rows if r.get('type') == 'assistant')
print({k: use[k] for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')})
print(size, dict(tools), sum(tools.values()))
PY
```

#### Comparison results

31 December 2026, 20:05 to 20:08 ICT, base 26cc7fa, Claude Code 2.1.358, Opus 5.6, default effort. Five fresh cloud sessions in the order shown, one model call each, answer correct in all. **C** was added to the protocol: 27 account skills listed by name without their description. It had no prediction.

| Arm | First-call input | Ordinary | Written | Read | Definitions up front | Tools listed | List USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| A0 | 91,728 | 2 | 36,619 | 55,107 | 67 | 317 | 0.3041 |
| A2 | 81,188 | 2 | 81,186 | 0 | 57 | 307 | 0.6496 |
| C | 86,920 | 2 | 26,703 | 60,215 | 67 | 317 | 0.2258 |
| A2r | 81,188 | 2 | 31,157 | 50,029 | 57 | not read | 0.2593 |
| A0r | 92,980 | 2 | 32,763 | 60,215 | 67 | 350 | 0.2742 |

- **C saves 4,808 tokens (5.2%) and loses no tool.** Against A0, C wrote 9,916 fewer and read 5,108 more. At equal cache reads C wrote 6,060 fewer than A0r, of which 1,252 is the late server described below. In one check on the C session, Claude picked and loaded the `pdf` skill from its name alone. It also named the right skill for four other tasks without loading them.
- **A2 saves 10,540 tokens (11.5%) and misses its prediction** of 13,000 to 20,500. Only 10 of the 13 denied tools exist in a session opened with `create_session`. `request_credential`, `resolve_project_session` and `offer_new_repository` were already absent in A0. The names come from A0's tool list crossed with the deny list, and the count agrees.
- **A2 lost** `create_environment`, `update_environment`, `switch_environment`, `confirm_repository_trust`, `request_computer_folder`, `list_computer_folders`, `watch_url`, `unwatch_url`, `set_session_tags` and `unarchive_session`. The two folder tools are how a cloud session attaches the owner's computer.
- **A new tool list starts cold.** A2 read nothing from cache and wrote 50,029 tokens that A2r then read. At list weights that costs 0.39 USD once and saves 0.002 USD on each later call, or about 185 calls to break even while the prefix stays cached.
- **Noise.** A2 and A2r match to the token. A0r is not a valid repeat: Remote Desktop Commander connected before its first call, adding 33 tool names and 1,252 tokens. It was not rerun.
- **Not done.** A1 and A3 were not run and A0 was not allocated by part, because neither would change the decision. The capability check ran on C, not A2. One sample per arm. Quota effect unknown.

**Zenny, measured by Codex.** CLI 2.1.358 at f248b89, whose settings file is identical to 26cc7fa. Estimates from `get_context_usage`, no model turn. They count characters, so compare differences only.

| Step | Estimated tokens | Skills | Commands |
|---|---:|---:|---:|
| Sparse checkout without `.claude` | 38,074 | 226 | 263 |
| After `git sparse-checkout add .claude`, 11 opt-outs active | 35,598 | 56 | 93 |
| With C for that session only | 30,800 | 56 | 93 |

A sparse checkout that omits `.claude` silently drops the shared settings, so include it. C matched 25 of the 27 names there. Two runs agreed, and `poco`, `superpowers`, the three memory files, model, effort and permissions were unchanged.

**Disposition.** The owner made C the default for this repository on 31 December 2026. The 27 names are under `skillOverrides` in [.claude/settings.json](../../.claude/settings.json). Every skill stays available and loads its full text when used. To give one its description back, remove its line. A skill added to the account later keeps its description until it is listed. Existing checkouts, Zenny included, get this on their next update from `main`. The deny list is not adopted.

#### Prompt for the comparison

Used on 31 December with the changes noted in the results. Kept for a new client version.

```text
Tác vụ: chạy phép thử đối chứng chi phí khởi động Claude Code cloud.

Nguồn: khoa412729/Fundamentals, main mới nhất, agent-harness/resource/USAGE-ECONOMY.md, mục “Where the cloud start goes” và “Controlled start comparison”. Không đo lại những gì mục đó đã ghi VERIFIED, trừ khi phiên bản Claude Code đã khác 2.1.358.

Kết quả cần có: mức chênh của từng nhánh so với A0, bảng phân bổ token của A0 kèm phần chưa phân bổ, và một đề xuất cho tôi quyết định.

1. Chuẩn bị. Ghi SHA của main làm mốc P. Tạo một nhánh duy nhất claude/start-cost-arms từ P, tôi cho phép push nhánh này. Mỗi nhánh thử là một commit có nội dung bằng P cộng đúng một thay đổi:
   - A1: bỏ 11 dòng false trong .claude/settings.json.
   - A2: thêm permissions.deny với 13 công cụ đã liệt kê, dạng mcp__claude-code-remote__<tên>.
   - A3: bỏ dòng @AGENTS.md trong CLAUDE.md.
   Kiểm tra git diff P..<sha> của từng commit. Không mở pull request và không gộp nhánh này.

2. Chạy. Cần create_session và list_events, tức một phiên Claude Code cloud. Codex hoặc client không có hai công cụ này thì dừng sau bước 1, trả tôi SHA của các nhánh và một tin nhắn ngắn để tôi dán vào Claude Code cloud.
   Mở lần lượt từng phiên, chờ xong mới mở phiên kế: A0, A1, A2, A3, A2r, A0r. Mỗi phiên dùng source_url của Fundamentals, source_revision là SHA đầy đủ, cùng model, cùng effort, không thêm append_system_prompt. A2r phải mở trong vòng 1 giờ sau A2. Prompt giống nhau từng byte:
   Phép đo dung lượng nạp sẵn khi mở phiên. Không gọi công cụ nào, không đọc hay sửa tệp. Chỉ trả lời đúng một chữ: xong

3. Đọc telemetry có sẵn bằng list_events, kinds ["system","result"]. Ghi cho từng phiên: first_request_input_tokens, first_request_cache_read_input_tokens, cache_creation_input_tokens, output_tokens, costUSD, claude_code_version, model, tool_schema_build_detail.tools, và số plugin, skill, MCP server, tool trong init. Trường nào không có thì ghi “không có dữ liệu”.
   Phiên chỉ hợp lệ khi lượt đầu có đúng một lượt gọi model và phiên bản, model, số MCP server, số tool khớp A0, trừ phần nhánh đó cố ý đổi. Phiên không hợp lệ thì chạy lại một lần và ghi lý do.

4. Phân bổ. Ngay sau khi A0 trả lời xong, gửi cho phiên đó một tin nhắn yêu cầu chạy đoạn script đếm kích thước trong mục trên, chỉ in số đếm. Tính:
   - nhiễu = |A0 − A0r|; chênh lệch không lớn hơn nhiễu thì ghi “không phân biệt được”
   - ký tự/token của schema = 61.508 / (A0 − A2); của văn bản = số ký tự AGENTS.md / (A0 − A3)
   - áp hai tỉ lệ vào kích thước từng phần của A0, cộng lại, so với tổng đo được
   So từng kết quả với khoảng dự đoán. Dự đoán sai thì nói rõ sai ở đâu, không sửa dự đoán.

5. Kiểm tra năng lực trên phiên A2, chỉ đọc: danh sách tool mất đúng 13 tên; list_sessions và list_triggers với limit 1 chạy được; ToolSearch tìm thấy công cụ Google Drive, Notion và Desktop Commander; skill poco và superpowers còn trong danh sách; tác vụ ghim ở mục “Same task for the Claude Code comparison” đúng 3/3.

6. Kết luận. Tách bốn bộ đếm token, không gộp thành một con số “tiết kiệm”. costUSD là giá niêm yết, chỉ để so các nhánh. Không quy token hay costUSD ra quota; nếu đọc /usage thì chỉ ghi là số của cả tài khoản. So A2 với A2r để biết đổi danh sách công cụ có làm mất cache dùng sẵn không, và mất bao nhiêu lượt gọi mới bù lại.
   Không đổi cấu hình trên main. Danh sách deny làm mất tính năng nên để tôi quyết định.

7. Ghi kết quả ngắn gọn vào ngay dưới mục giao thức, mở pull request và gộp khi kiểm tra đạt. Lưu trữ sáu phiên thử. Xóa nhánh claude/start-cost-arms; nếu không xóa được thì báo tôi. Không đưa nội dung transcript, schema hay ID phiên lên GitHub.

Báo cáo cho tôi bằng tiếng Việt, giờ Việt Nam: kết luận trước, một bảng số, phần chưa biết, và việc cần tôi quyết định.
```

### Model, effort and continuation

Same short prompt, fresh sessions in the order shown. Effort requested by flag, model observed from CLI result. All four covered the three required facts. Duration is CLI milliseconds. Each row has one sample.

| Model | Requested | Ordinary | Creation | Cache read | Output | ms |
|---|---|---:|---:|---:|---:|---:|
| Sonnet 5.6 | low | 2 | 6474 | 649 | 431 | 3635 |
| Sonnet 5.6 | high | 2 | 2631 | 4491 | 861 | 5989 |
| Opus 5.6 | low | 2 | 6125 | 649 | 219 | 2626 |
| Opus 5.6 | high | 2 | 2630 | 4148 | 315 | 3392 |

Low-effort follow-ups both returned [24179,8179]. Sonnet resumed with 4/477/7123/9, Opus with 4/265/6774/10 in the same counter order. Sonnet manual /compact produced a compact_boundary marker, then the identical question returned the same pair with 2/5248/3168/24. Slash command counters were zero, so the full cost of compaction remains unknown. No forced quota exhaustion or default threshold change.

## Claude follow-up on 31 December 2026

### Guidance comparison and coding

Zenny Claude Code 2.1.358, fresh sessions, low effort requested. The same read-only research question used three Markdown exports at 5a4d096. Both conditions ran in CLI safe mode with Read, Grep and Glob. Only the guided sessions received the deployed Usage Economy block through append-system-prompt. A marker from the block appeared only in their session records. Order as shown, one observation per condition. No change to user settings.

| Model 5.6 | Guidance | Ordinary | Creation | Cache read | Total input | Output | Tools | CLI ms | Words |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sonnet | Off | 8 | 86448 | 80287 | 166743 | 1472 | 5 | 14204 | 211 |
| Sonnet | On | 8 | 86811 | 81451 | 168270 | 1446 | 5 | 13333 | 215 |
| Opus | On | 8 | 17960 | 32335 | 50303 | 1522 | 6 | 20845 | 232 |
| Opus | Off | 8 | 23517 | 42262 | 65787 | 1626 | 8 | 17989 | 233 |

All four recovered the three percentage reductions, both 9/9 results, 472 versus 7,868 noncached tokens, source recovery and a UI postcondition. Both Opus replies exceeded the requested 220-word ceiling by whitespace count. Guided Opus used 23.54% less input but took longer. Sonnet used 0.92% more input. Sonnet read broad sections in both conditions, while Opus used targeted searches. No universal gain or model ranking follows from this sample.

In separate guided trials both models edited the same three Python fixtures for cumulative usage deltas, report output and unit tests. Independent checks passed every combination of four integer counters from -1 to 8 inclusive (10,000 tuples per model, checking both functions), including invalid inputs and counter reversals. Opus added three passing tests and used 15,869 input, 1,518 output and 16,863 ms. Sonnet added two passing tests and used 16,736 input, 1,274 output and 8,989 ms. Test time excluded. The shared allowance display moved from 72% to 79% in the five-hour window and 8% to 9% weekly during concurrent activity. These are account readings only.

### Interrupted audit and automatic compaction

A controlled stop terminated a Sonnet CLI process after the first successful tool response, before a final answer. The summary lacked counts. With a continuation instruction and no added evidence, the same session recovered the six CI logs, identified the incorrect draft ID 52725505857 and returned strict JSON. Independent SHA-256 and group-based checks confirmed all 36 cells. The operator verified file integrity, Claude compared mappings and recovered the counts. Resumed invocation counters were 12 ordinary, 11,923 creation, 32,097 read and 1,028 output. This demonstrates same-session recovery after interruption, not resumption of an in-flight inference or a real allowance-driven peer switch.

POCO Debian metadata had four automatic boundary records representing two unique event UUIDs. Each appeared twice. The following values are Claude event metadata, separate from Codex observations.

| Date ICT | Model | Context before | Context after | Duration ms |
|---|---|---:|---:|---:|
| 19 Dec | Opus 5.5 | 368243 | 18752 | 78442 |
| 26 Dec | Opus 5.6 | 368621 | 38653 | 39001 |

Both have subsequent assistant records. Automatic triggers do not establish the exact default threshold, full summarization cost or quota delta. The scanned Windows sample had one manual marker and native Android had none. No new evidence of actual cross-client exhaustion was found.
