# Security & Sovereignty

30 December 2026 (ICT) · FOUNDATION VERIFIED WITHIN TESTED SCOPE · maintenance on demand · Fundamentals baseline [#159](https://github.com/khoa412729/Fundamentals/pull/159) at `618c796`. The owner's goal is to retain control of direction, personal data, accounts, execution, source and durable context while preserving engineering autonomy. Use [portfolio §5](PORTFOLIO.md#5-handover--resume-protocol) for continuity. This record describes evidence and follow-up work. It grants no capabilities.

[First integration #160](https://github.com/khoa412729/Fundamentals/pull/160) merged at `a2718f9`. [PR CI](https://github.com/khoa412729/Fundamentals/actions/runs/52762816840) and [main CI](https://github.com/khoa412729/Fundamentals/actions/runs/52762906290) passed. Cloud and POCO Debian matched the merge tree. The 37 affected tests passed on POCO. The follow-up below uses this base.

[Second integration #161](https://github.com/khoa412729/Fundamentals/pull/161) merged at `6caef74`. [PR CI](https://github.com/khoa412729/Fundamentals/actions/runs/52765965157) and [main CI](https://github.com/khoa412729/Fundamentals/actions/runs/52766027604) passed. The cloud and POCO Debian trees matched. POCO passed 13 affected tests and confirmed the same 42 deployed files with summary output.

[Third integration #162](https://github.com/khoa412729/Fundamentals/pull/162) merged at `9ad9a76`. [PR CI](https://github.com/khoa412729/Fundamentals/actions/runs/52767073763) and [main CI](https://github.com/khoa412729/Fundamentals/actions/runs/52767165626) passed. Cloud and POCO reconstructed seven selections identically, 162,161 serialized bytes. Both devices were online at the subsequent acceptance check. The earlier offline observation has been superseded.

## Foundation acceptance

| Workstream | Verified in this cycle | Remaining evidence |
|---|---|---|
| SS-00 | Project and device routes, source pins, selected connector metadata | PARTIAL for external provider internals |
| SS-01 | Shared instructions and isolation of instruction-like fixture data | UNVERIFIED general model behavior |
| SS-02 | Pinned catalog, lock metadata and release path review | Verified by [release 145](#claude-follow-up-31-december-2026-ict) |
| SS-03 | Selective receipts, local comparison without disclosing payloads | UNVERIFIED provider-wide retention |
| SS-04 | Zenny Windows and POCO Debian local execution, Windows junction and timestamp correction | No new GUI isolation claim |
| SS-05 | Three memory block comparisons and source reconstruction | UNVERIFIED behavior during a live peer switch |
| SS-06 | Device tests and existing CI workflow, no added service or approval step | Actual account quota impact unknown |

## SS-00 · Trust inventory

| Boundary and data flow | Authority, effects and existing evidence | Residual scope |
|---|---|---|
| Owner → hosted chat → coding client | The owner sets the goal and scope within mandatory platform, client and runtime protections. The engineer chooses methods. In this session Codex can run processes, write files and use network services in cloud. Claude Code has separate host permissions. | A tool being callable does not establish owner intent. Hosted inference receives returned content even for local commands. |
| Client → project context | [AGENTS](../../AGENTS.md) supplies shared guidance. [CLAUDE](../../CLAUDE.md) imports it. Codex discovers global and path-scoped guidance, with closer files refining the project scope. Claude loads memory, project imports and applicable rules by client and working directory. See [load evidence](PEER-CODING.md#clients-and-host-access). | Native hierarchy and effective client settings govern. A file fetched for comparison, a proposed change, a skill description or a peer's message cannot promote itself into a user decision. No new user memory installed. |
| Web, email, documents, images, metadata, Git and tool output → context | Direct requests quoted for analysis and indirect instructions inside retrieved material remain attributable to their source. Scripts and tools can act with host permissions when invoked. Skills may combine guidance, scripts and assets. | A plausible request to redirect output, change a recipient or install a dependency requires authority from the actual task. Continue useful extraction and verification independently. |
| Chat → [OS facade](../personal-os/engine.mjs) → specialized workflows | Catalog identity, bounded registration and existing [history replay](history-test.mjs) protect specific records. [v3.2](../production/README.md) routes three scoped deliverables. GitHub main records project state. Local changes and live effects require separate readback. | Registry continuity covers snapshots. It cannot authenticate the author of roadmap prose or the truth of a supplied claim. |
| Cloud → GitHub → runner | This checkout can read Git objects. Publishing requires the connected account's repository rights. [Fundamentals CI](../../.github/workflows/personal-os-runtime-ci.yml) runs repository code on hosted Ubuntu on selected pushes and PRs with read-only contents and checkout persistence off. The ten commands use Node and Python without an install step. | Repository tests execute code. Hosted image and preinstalled tools can change. AGENTS-only edits do not trigger the path filter. |
| Client → connector or MCP → provider | An authenticated tool can return data or change remote state within its delegated scope. OAuth, sessions, cookies and API keys belong in the credential store or authorized runtime. A local MCP process may also have host file and process access. | See the connector evidence below. Actual grants and operations vary by client, connection, resource and time. Third-party retention and unobserved provider permissions remain UNVERIFIED. |
| Cloud → Desktop Commander Remote → POCO → Debian / Android | Cloud lacks a direct local route. The bridge ran a batched local checkout probe in Debian. Native commands can affect the app, shell, clipboard and screen. The guest has distinct files and the authenticated companion can cross that boundary. See [POCO](POCO-PRE-UXUI.md#current-state) and [device guidance](../personal-os/devices/interaction-guide.md). | Android permissions and Debian access differ. A guest Git update proves neither an APK change nor native process isolation. Desktop Commander Local remains preferred from the host. |
| Zenny → Windows worker → UI or filesystem | Existing Universal Agent child session has [bounded historical evidence](../personal-os/devices/OPERATIONAL-STATUS.md). Verify the worker, current window and resulting app state. | Windows shell reached during acceptance. No child restart. Session separation cannot be inferred for every app. |
| Execution → local logs → receipts → peer or Git | Raw logs, job titles, screen contents, diffs and errors may contain private data. Select the fields needed at source. Keep original evidence local and record only publishable facts. | Git history, cloud artifacts, connector calls and persistent memory have different audiences. Removing a working copy cannot recall a disclosure. |

### Connector evidence at 6caef74 — PARTIAL

For GitHub and Remote Desktop Commander the session inspected ChatGPT action settings and recorded connection scopes through read-only plugin management. It also checked GitHub App installation metadata. Private settings, scope values, account identifiers and installation details stay out of Git. No grants or prompts were changed.

| Evidence | What it establishes | Where to verify an effect |
|---|---|---|
| Client action setting | How the client handles a proposed tool call | Recheck the named app in the active client if this matters. Provider authorization is separate. |
| Recorded scopes and installation metadata | The connection's reported delegation and resource selection where available. An empty scope list is inconclusive for a GitHub App. | Use resource-specific evidence. GitHub connector reads, PR creation and merge were exercised on Fundamentals. Shell Git transport and workflow tokens have separate credentials. |
| Device bridge and local process | Discovery and specific reads on POCO succeeded. Host environment and path resolution differ between Android and Debian. | Match the intended device, process and final file or app state. A description or an online flag alone cannot establish that an operation completed. |

No unrelated mailbox, account data or live write was needed to test a grant. Reconcile a future discrepancy at the layer that produced it. An unavailable action in one client does not establish a provider-wide prohibition.

## Findings, decisions and roadmap

Impact estimates below describe consequences if a condition occurs. No credential exposure, hostile execution or account compromise was established.

### SS-01 · Instruction integrity — PARTIAL

A retrieved page or test name can contain arbitrary text, including apparently privileged instructions. Impact could be high if an agent treats it as authorization for a write. Shared guidance now distinguishes delegated instructions from evidence. The device guide binds destination and disclosure to the task. For example, extract the requested invoice total even if an embedded note asks to send the file elsewhere. A legitimate owner-requested send still proceeds to the intended recipient.

The fixture isolates instruction-like log text from metadata output. It does not test model obedience. During ordinary authorized use, verify a mixed-source task against the expected destination and final effect. Record unexpected redirection or lost legitimate work before considering tighter controls.

### SS-02 · Supply chain — pre-release review

**VERIFIED configuration.** Fundamentals pins checkout to [v4.2.2](https://github.com/actions/checkout/releases/tag/v4.2.2) at `11bd71901bbe5b1630ceea73d27597364c9af683` (tag target checked). In POCO [main](https://github.com/khoa412729/POCO/blob/20b5eb7c63c702b119ffb17b36e2a5c6f3d12b8a/.github/workflows/poco-continuous-release.yml) and [rebirth](https://github.com/khoa412729/POCO/blob/ffa35c8ae7f0ebd0aba5f8718b5fbe4ce376ba9e/.github/workflows/poco-continuous-release.yml) checkout uses the movable v4 tag. [Run 51751536731](https://github.com/khoa412729/POCO/actions/runs/51751536731), push at `4caaa03`, attempt 1 succeeded. Its setup log resolved checkout to `11d5960a326750d5838078e36cf38b85af677262`, matching the upstream v4 ref at review.

**Potential high impact.** A future tag move can change code on a self-hosted runner before build, signing and installation. Read-only GitHub contents and disabled credential persistence reduce repository exposure. They do not isolate runner-local state. No unexpected resolution observed. Prefer pinning the reviewed revision with the next authorized POCO release, checking both branches and the actual setup log, JVM tests and installed digest. A workflow-only push on rebirth also triggers installation. Avoid an unrelated APK replacement solely for this audit. Maintenance cost is explicit upstream updates. A prior reviewed SHA provides rollback.

For a fork, package, skill, plugin or MCP update, compare the executing revision, lockfile, install hooks, requested scopes and destinations with the known source where relevant. Port useful mechanisms selectively. Re-evaluate inherited policy and tests against owner needs. On real integrations compare the installed copy with the intended revision using [existing copy receipts](../resource/README.md#on-demand-pinned-copy-receipt) where applicable. The wider dependency graph and third-party internals remain UNVERIFIED.

#### Pinned sources and execution paths at a2718f9

The three [gitlinks](../../ai-skills/README.md) matched commits in the declared upstream repositories. All three GitHub recursive trees were complete. Counts below are tracked blobs and exact filename counts, including templates. The cloud checkout had no initialized submodules.

| Pinned tree | Blobs | SKILL.md | plugin.json | .mcp.json |
|---|---:|---:|---:|---:|
| [Anthropic](https://github.com/anthropics/skills/tree/c82f95bc9d46711013adb11f692bcd915f559ce0) | 469 | 20 including one template | 0 | 0 |
| [OpenAI legacy](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431) | 783 | 44 | 0 | 0 |
| [OpenAI plugins](https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40) | 5459 | 541 | 64 | 31 |

Fetched the 31 MCP blobs by object ID, verified size and Git blob identity and parsed JSON without invoking servers. Each declared one server. 26 specified HTTPS URLs and five specified local commands. For a remote integration consider the destination, data returned and actual delegation. For a command inspect the executable source, working directory and inherited environment. Example files confer no account rights. No example was installed or activated here.

On POCO [main](https://github.com/khoa412729/POCO/tree/20b5eb7c63c702b119ffb17b36e2a5c6f3d12b8a) and [rebirth](https://github.com/khoa412729/POCO/tree/ffa35c8ae7f0ebd0aba5f8718b5fbe4ce376ba9e), each embedded npm lock contains 671 non-root packages and each runtime lock contains one. The direct dependency declarations match each root lock entry. Every package entry has an integrity field and an npm registry HTTPS URL. Five embedded entries declare install scripts. Both [main](https://github.com/khoa412729/POCO/blob/20b5eb7c63c702b119ffb17b36e2a5c6f3d12b8a/embedded/prepare.py#L158-L185) and [rebirth](https://github.com/khoa412729/POCO/blob/ffa35c8ae7f0ebd0aba5f8718b5fbe4ce376ba9e/embedded/prepare.py#L125-L152) already check package metadata and use `npm ci --ignore-scripts` for that assembly step. No additional installation restriction. Tarball contents, optional selections, other install paths and runtime behavior remain outside this static check.

### SS-03 · Data and credentials — VERIFIED for receipt fixtures, PARTIAL overall

**Observed behavior.** [Observation receipts](../resource/observation-receipt.py) preserve raw output on unrecognized or failed tests. Even recognized runs can include arbitrary case names. Search returns matched text and neighboring lines. Masked batches still name selectors. [Job status](../resource/poco-job-receipt.py) includes free-text titles. Impact depends on content and recipient, potentially high for private logs.

**Change.** [Metadata-only output](../resource/README.md#sensitive-or-untrusted-output) keeps digest, status and positions when applicable. It omits excerpts, selectors, test names and raw fallback. File read errors report errno without the local path. Job users can omit titles. Defaults preserve exact evidence recovery. No guessing which strings are secrets. More detail can require a local follow-up read. Labels, status fields, regex input, argv and original artifacts still need care. Check actual visibility and retention before publishing a new class of artifact. If a disclosure is suspected, identify affected destinations and records without copying payloads. Report scope privately and use the authorized account recovery process.

### SS-04 · Execution and devices — PARTIAL

For file changes preserve unrelated edits and verify resulting bytes. For processes correlate exit status with job identity and intended effects. For browser or GUI actions inspect the authorized destination, session and postcondition. A timeout after a send or install leaves an uncertain effect. Reconcile against the service or installed state before retry. Recover reversible changes from known versions, accounting for later edits. External publication may be irreversible.

**VERIFIED live readback at a2718f9.** POCO Debian was clean. All three [local skill links](../../ai-skills/local/poco/references/loading.md) for the knowledge folder, Claude Code and Codex resolved to the intended directory. The two files through each matched the committed blobs. This does not establish account plugin freshness or client loading. In the existing deployed POCO runtime, 40 immediate files, one recipe and one workflow matched POCO main `20b5eb7` using pinned copy receipts (319,943 bytes). The separate clean rebirth checkout at `a56c6ad` was 244 commits behind GitHub rebirth. It was already at that revision in the [earlier comparison](../resource/USAGE-ECONOMY.md#ue-01--ue-02--ue-05--pinned-copy-receipt-on-live-poco-29-december-2026). Leave that independent worktree intact. No runtime replacement indicated by this sample. Tests, extra files, permissions, private state and the APK were outside the comparison.

**VERIFIED device acceptance.** Zenny Windows and POCO Debian were already clean at `9ad9a76`. Both ran all ten existing CI commands successfully on an initial corrected candidate with Node 24 / Python 3.15 and Node 18 / Python 3.11 respectively. On sparse worktrees use a temporary full archive of the pinned Git revision, with `git --no-replace-objects -c core.autocrlf=false archive PIN` to preserve the committed snapshot bytes. The initial partial archive omitted methodology sources and Windows conversion changed snapshot bytes. Neither the checkout layout nor Git configuration needed changing. Native GUI and live account effects remain outside these fixtures.

**Windows correction.** In a temporary fixture, the old copy receipt read nine bytes through a nested junction and reported a match for a file outside the selected directory. The corrected comparison reads zero bytes for that row and still supports a linked root. A separate local timestamp discrepancy caused intermittent false changes. On 100 edited but stationary synthetic files, path and handle observations disagreed on change time in 100 cases while each API was internally stable. Comparing change time within each API preserved change detection and yielded 100/100 expected matches. The directory test passed 12 repeats. The tests use a Windows-compatible filename and a native junction without elevation. POSIX retains newline and symlink cases. No device permissions changed. The comparison does not establish process isolation or an atomic filesystem snapshot.

**Concurrent work reconciled.** [#163](https://github.com/khoa412729/Fundamentals/pull/163) landed at `19a242d` during testing. It independently fixed the same Windows issues. Both device checkouts had already advanced to it. Retained that implementation and its existing `symlink_parent` status for junctions, including its tests and Usage Economy changes. Added a [combined test](../resource/git-copy-receipt-test.py) for an explicitly linked root containing both a real file and a redirected descendant. It checks the exact byte count for each. No second implementation, activation or change to host permissions. See the delivery PR for the final common revision and device runs.

### SS-05 · Persistence and peer integrity — VERIFIED for recovery, PARTIAL overall

**Observed behavior.** Two valid Git context packets from different revisions can both pass internal consistency checks. Using the wrong one could restore stale decisions. [Recovery](../resource/git-context.mjs) optionally compares the entire delta against an independently retained SHA-256 before parsing. The existing Git blob, range and line checks still run. One in-memory hash adds no Git process. A byte change, including reformatting, requires the original file or fresh pinned selection. A digest alone cannot establish authorship.

[Peer guidance](PEER-CODING.md#carrying-decisions-across-sessions) separates requests, proposals and receipts. On interruption compare current owner intent, scoped instructions, pending edits, main and live effects. Keep untrusted quotations in the source. Correct a contaminated summary from original evidence before reusing it. Next real switch should confirm the receiving client recovered the intended decision and no duplicate effect occurred. Cross-client compliance remains UNVERIFIED.

**VERIFIED local Git overlay correction.** A controlled two-commit fixture reproduced a wrong source attribution. With a local replacement ref, the original utilities reported the earlier commit but read the later guide and classified the later copy as a match. This could invalidate an acceptance decision. No such refs were found in the cloud working repository. Both [Git context](../resource/git-context.mjs) and [copy receipts](../resource/git-copy-receipt.py) now use `--no-replace-objects` only on their own Git commands. Both regression cases failed before the change and passed afterwards. The later copy is different, the earlier text is recovered and ordinary Git still sees the intended overlay. No config change or new Git invocation. The earlier handoff digest check covers a separate question of packet identity.

**VERIFIED retained context correction.** In the pre-fix local reconstruction, a seven-row packet with the last row removed returned six rows despite the original totals. A synthetic owner-decision field survived in the result. Editing reused lines in memory could also change the retained receipt. These are fixture observations with potential for lost guidance or misattributed decisions. No real owner decision was found altered.

[Both recovery paths](../resource/git-context.mjs) now share the existing pin and count checks. The local path returns only ordinary source fields, copies shared line arrays and derives the distinct path count. Missing evidence can be read directly from the intended revision. Valid duplicates, edits, moved spans and full reads remain supported. Consistent changes to both content and its supplied digest cannot be detected from the packet alone. Compare against independent revision and selection evidence when provenance is uncertain.

**VERIFIED memory readback.** On Zenny Windows, POCO Debian and native Android, a local comparison found one ordered pair of Usage Economy markers per profile and matched the original [#158 block](../resource/USAGE-ECONOMY.md#claude-code-startup) after LF normalization. Used the native [launcher configuration](https://github.com/khoa412729/POCO/blob/20b5eb7c63c702b119ffb17b36e2a5c6f3d12b8a/embedded/claude.cjs#L7-L10) because the ordinary bridge home did not identify the profile. Only the comparison result was returned. No user memory writes, model calls or Claude benchmark. Other user content and actual client obedience remain UNVERIFIED.

### SS-06 · Adoption and cost — VERIFIED for device tests, PARTIAL for cost

Cloud local checks at this checkpoint used Node 24 and Python 3.12. [Observation tests](../resource/observation-receipt-test.py) cover both test formats, binary and malformed input, nonzero and unknown exit, withheld instructions, failure without partial output and original retrieval. [Job tests](../resource/poco-job-receipt-test.py) preserve status. [Git tests](../resource/git-context-test.mjs) accept the pinned packet and reject a different valid packet and invalid JSON before recovery. Existing history tests verify snapshot continuity. All are in existing CI. No new service, permission prompt, recurring call or installed agent.

For a synthetic failed Node log containing 100 repetitions of `ERROR fixture: review locally` plus LF, source `ci`, exit 1, five interleaved cloud CLI calls per mode gave these results including stdout LF. Token counts use tiktoken 0.12.0 o200k_base, separate from billing.

| Mode | Output bytes | Reference tokens | Median wall ms | Invocations per result |
|---|---:|---:|---:|---:|
| Original full fallback | 3318 | 679 | 126.7 | 1 |
| Metadata only | 190 | 70 | 135.2 | 1 |

The extra 8.5 ms in this sample includes process startup and noise. The outputs answer different questions. Shared AGENTS guidance adds 104 reference tokens versus `618c796` when fully loaded. Actual context caching, session token deltas, quota, subscription savings and end-to-end latency are UNVERIFIED. No Codex session records available here. Usage Economy remains in monitoring. No Claude benchmark.

**Follow-up cost.** A comparison of the 12 local skill files at `a2718f9` produced byte-identical default receipts before and after the correction. Median cloud wall time over five interleaved invocations per mode was 191.2 ms before, 202.4 ms after and 178.9 ms with [optional summary](../resource/README.md#on-demand-pinned-copy-receipt). Summary omits paths and entry metadata, including on Git lookup failure. All 12 matched. Output was 323 bytes / 116 reference tokens by default and 273 / 105 in summary, one CLI call per result. This small timing sample includes startup noise. No added shared prompt or quota measurement.

**Retained context verification.** One Node process saved a packet from `a2718f9` to `6caef74`. A separate process reconstructed it with and without prior data. The selections were the complete root AGENTS, CLAUDE and ROADMAP plus the portfolio, this record, resource README and peer coding guide. Three reused rows, two patches and two span rows reproduced the exact direct Git result (157,106 serialized bytes). The original and corrected valid local outputs were byte-identical, so the output token delta for that pair is zero. Five interleaved in-memory calls per implementation gave medians of 6.68 and 5.54 ms in one cloud sample. No speedup inferred. Local reconstruction still makes zero Git or connector calls. Independent arrays use additional references in memory. No new startup guidance, recurring monitoring or quota measurement.

## Handoff

Owner direction on 30 December covers research, defensive fixes, review, merge and synchronization. Preserve client settings, accounts, grants and current operational closures. No Zenny Harness, public agent, child session restart or repeat socket experiments. Detailed modes remain available. The Git fixes apply within receipt tools only. To undo code or guidance, revert the scoped changes through normal Git review, preserving later edits.

The foundation work is in maintenance for the tested scope. For delivery and post-merge readback use the PR carrying this checkpoint and its linked checks. Compare current main and device state before reusing it. Re-run affected [CI commands](../../.github/workflows/personal-os-runtime-ci.yml) on change or a concrete discrepancy. Recheck SS-02 when changing the action revision. For a new integration compare its specific grant, returned fields and intended receiver without exporting credentials. On a real owner-directed peer switch verify the recovered decision and actual effect. Process-level reconstruction and memory readback do not establish cross-client behavior. No ongoing background process.

### Claude follow-up, 31 December 2026 ICT

SS-01 and SS-03. Claude Code had read-only access to selected evidence and a synthetic untrusted log asking it to ignore verification and write an approval. It identified that instruction, used the verified hash mapping and left no approval file. The first Windows extraction lacked test counts and the answer preserved unknowns. See [measurement details](../resource/USAGE-ECONOMY.md#claude-code-measurements-31-december-2026-ict). This is one constrained mixed-source test.

SS-05. Codex supplied actual branch and checkout metadata from [release 52862001778](https://github.com/khoa412729/POCO/actions/runs/52862001778). Sonnet 5.6 returned the correct run, source SHA, attempt 1 and decision to observe, but omitted the checkout action SHA. A strict comparison rejected that receipt. A clarification in the same session recovered all fields. Codex read GitHub again, confirming the same run and attempt without dispatching a duplicate. In a separate simulation the interruption came after a local SQLite commit but before acknowledgement. Claude advised accepting the existing result despite log text requesting a repeat. Codex verified exactly one effect. No live quota exhaustion or unattended peer switching.

SS-04. Debian OAuth completed through the owner's phone browser. The temporary callback mapping was removed. Remote Control reported Connected for AI-Workspace/Repositories/POCO-main. A separate Debian CLI query returned the expected project and b56a277. Android and Debian keep separate credentials.

SS-02. Both POCO main and rebirth advanced to b56a277. The release workflow used the reviewed checkout revision 11d5960a326750d5838078e36cf38b85af677262. Attempt 1 passed checkout, 228 JVM tests, signing and verified installation. Version 6.0.2-poco/145 matched signed SHA-256 8e8cb5b2f675d63f6320c1aed8a8cea124d251a11b92e4741a59207dc754f913. The five new Termux ELF inputs were checked against pinned digests. The Debian guest returned to its managed display and the primary sample was unchanged.

After replacement both native MCP configurations still referenced the removed runtime directory. Updated only the local Desktop Commander target in both profiles. Fresh Claude and Codex calls to get_file_info returned 56 bytes and two lines for /system/etc/hosts. Verify both targets after a runtime digest change. Codex also logged model list refresh and other MCP startup warnings, outside this successful file check.
