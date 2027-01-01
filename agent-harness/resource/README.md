# Resource & Token Optimization v1.2.0

Accepted POC scope: on-demand, Chat-first pure optimizer and matched read-only GitHub trial. No provider API, background execution, account-wide policy installation, or adoption of the v1.1 staged candidate. Baseline: 610feef114a0c89940b6b9af10e481d8b4edd221.

- [Design](DESIGN.md) · [Engine](engine.mjs) · [Tests](self-test.mjs)
- [Matched live benchmark](benchmark.json) · [Regression evidence](regression-evidence.json) · [Acceptance](acceptance-v1.2.0.json) · [Development checkpoint](checkpoint.json)

**MONITORING.** Use these recipes during normal work. See the [Usage Economy handoff](USAGE-ECONOMY.md#handoff) for evidence gaps and maintenance. The Bootstrap section documents the historical v1.2 POC.

## Claude Code defaults

The root [CLAUDE.md](../../CLAUDE.md) imports [AGENTS.md](../../AGENTS.md) at project startup. Use its shared instructions immediately. Read only the relevant recipes below. The historical optimizer setup is independent.

For the owner’s Claude Code profiles on POCO and Zenny, the text between and including the two markers below is the portable part of the existing user memory. Deploy only this reviewed block to the active Claude configuration directory’s `CLAUDE.md`. Preserve all other bytes and avoid duplicate markers. To roll back remove just this block and its added separator. Do not import a whole repository into unrelated projects. [Startup verification](../operational/PEER-CODING.md#clients-and-host-access).

```markdown
<!-- personal-ai-os:usage-economy:start -->
## Usage Economy

Apply these defaults from the first turn, including delegated work. Preserve scope, permissions, quality and the user’s model and effort.
- Start with applicable instructions and the current task record. Reuse verified context. Read changed or missing sections first and expand when necessary. Keep reusable instructions stable.
- Batch independent checks. Process large results locally, return relevant facts and errors, and retain exact sources. Omit repeated evidence only if the recipient can recover it. Give each agent a distinct outcome and shared source references.
- Test affected behavior and verify the final effect. Use one wait for long jobs. Reconcile jobs by ID before retrying. Continue feasible work through completion.
- At handoff or before compaction when possible, save decisions, open work and the next action in the existing task record. Tie critical values to a commit or run and a path, range or digest. On resume or after compaction, recheck live state and recover missing facts from that source.
- Use the relevant section of Fundamentals/agent-harness/resource/README.md when available. Keep usage audits on demand. Never infer Claude cache lifetime or quota from another client.
<!-- personal-ai-os:usage-economy:end -->
```

## Bootstrap and workflow

Invoke explicitly: RTO optimize khoa412729/Fundamentals. Follow v0.7 PROTOCOL, v1.0 unified routing and v1.1 governance; authenticate connector and fresh task authority. Pin exact source commits and blobs; inspect reviewed code. Use v1.2 only for already-authorized independent immutable reads within agent-harness. The pure planner is not an authorization sandbox. No writes, mutable refs, current-state queries, symlinks/submodules, access changes, student records, external messaging, or sensitive reads in the optimization adapter. Check exact allowlist and source preconditions outside the pure code. Never deduplicate mutable reads, write intents, checkpoint readbacks, approval checks or recovery observations. Do not bypass existing unified binding checks or promote v1.1 staged policy.

1. Define logical read IDs, repo, path, full commit SHA and expected blob SHA. Plan with exact support-call count and a maximum eight planned calls in a batch; eight is a conservative local policy, not a discovered universal cap. Split independent workloads explicitly; mandatory checks and anchors are not optional. No cross-batch cache. Use optimize=false as control, true to group exact identical pins. Different commits or conflicting blobs must not be merged.
2. Execute using an authorized read callback. Count actual invocations, including failures. Retain raw payload ephemerally in the caller keyed by exact source; route to every logical ID listed in events/results. The engine returns provenance/digests, not raw payloads. The connector must independently verify Git blob identity and content; no trust in a user-supplied digest alone. Failed/mismatched read stops the batch; reconcile before retry, no automatic retries.
3. Context: select a task-specific contract of mandatory top-level fields and optional fields; required values must remain exact, source pins and omission manifest included. Use integer-safe canonical JSON; unsupported data fails closed. If required packet exceeds byte budget, return BUDGET_EXHAUSTED. Verify against pinned full source before use. Omitted information may be needed by another task: retrieve full pinned source if requirements expand or ambiguity arises. This is not semantic summarization, native context-window control, or permission to drop safety/QA instructions.
4. Record matched outputs (logical ID, source key, content digest), scoped adapter calls and UTF-8 bytes. Count support reads separately; include them for all-in comparisons. Do not equate returned-content bytes with transport bytes, model input or billed tokens. Provider usage is unavailable unless authenticated telemetry is actually supplied externally. Heuristic ceil(bytes/4) is explicitly estimated, not tokenizer output. Do not use it for hard model-token budgets. No measured latency, cost, cache savings or subscription usage in this POC.
5. Compare only equivalent scopes and same metric provenance. Preserve raw evidence externally and publish versioned receipts. If quality or authorization differs, reject comparison; do not sacrifice correctness to reduce calls. Keep optimization opt-in until wider matched workload and quality validation. Rollback: use optimize=false and full source, preserve all logs, do not force-push or downgrade operational registries.

## Reproduce

Run node agent-harness/resource/self-test.mjs from repository root (Node ESM; no dependencies); acceptance executed the pinned pure JS in Code Mode, not Node CLI. For benchmark use the exact request list and source pins in benchmark.json, a real GitHub read callback, then matched(a,b). Verify required context fields on the historical receipt using the stated 4096-byte budget. The three logical requests include one intentionally repeated immutable read; baseline is a deliberately unoptimized control, not measured default Chat or v1.1 usage. Shared source setup was three reads; both arms were run in one eight-call batch. A wider workload could have no duplicates and no reduction. Do not extrapolate.

## On-demand Git context receipt

Both Git context and copy receipts read original objects with [Git's per-command option](https://git-scm.com/docs/git-replace). Local replacement refs may intentionally present a different view in ordinary Git. Use normal Git to inspect that view. For cross-agent evidence, compare the resolved commit to an independently obtained GitHub pin.

For a local Git checkout, use the existing resource utility when specific sections or lines are enough for a task. Resolve the current source ref and expand the required context as needed; this does not replace loading applicable instructions or reconciling actual mutable state.

```sh
node agent-harness/resource/git-context.mjs HEAD \
  AGENTS.md '## Usage economy (owner, 27 December 2026)' \
  agent-harness/operational/PORTFOLIO.md '## 5. Handover / resume protocol'
```

Each path/selector pair returns the exact commit and verified blob, inclusive line numbers and exact line strings. Selectors are literal ATX heading lines (section ends before the next equal or higher textual heading), one-based ranges such as `L12-L28`, or the quoted wildcard `*` for all lines. Heading/range selectors can be repeated for a path without rereading its object. The utility reads committed UTF-8 blobs from Git; it does not inspect pending worktree changes or act on remote state. For mutable state or whole-source analysis, use the normal Git route or expand the selection. A missing/ambiguous heading or invalid range is reported, not silently truncated. Pin line numbers to the commit they were validated against. This is a local shell convenience, not a mandatory context restriction.

Run `node --test agent-harness/resource/git-context-test.mjs` for the focused checks. The [real checkout comparison](USAGE-ECONOMY.md#ue-01--ue-02--reusable-pinned-git-context-receipts-29-december-2026) records output equivalence, subprocesses, measured bytes and latency; it does not measure subscription usage. The later [same-config Codex trial](USAGE-ECONOMY.md#ue-01--ue-02--ue-03--ue-04--ue-05--actual-same-config-codex-read-only-comparison-29-december-2026) measured actual CLI input/output counters and equivalent verified answers for ordinary fresh, resumed and receipt-assisted fresh turns; the focused run still had more noncached input than ordinary fresh. Use the receipt where it supplies the required evidence, not as a compulsory context or session limit.

### Reuse a retained prior receipt

When the caller already possesses a verified full receipt from the earlier checkpoint, optionally compare it with a new source selection:

```sh
node agent-harness/resource/git-context.mjs --prior prior-receipt.json HEAD \
  AGENTS.md '## Usage economy (owner, 27 December 2026)' \
  agent-harness/operational/PORTFOLIO.md '## Cross-track direction — 28 December 2026'
```

The current Git source is still resolved, read and blob-verified exactly as before. A selection is marked `reuse` only if every selected line equals the retained prior receipt for the same path and selector; current blob/range, prior blob/range and a SHA-256 of the exact selected-line JSON are provided. This also works when a section moves or its containing file changes without changing the selected lines. New, changed, missing-prior or incompatible selections carry full current text. An unreadable/malformed prior receipt falls back to full selections. The prior receipt remains the caller's retained evidence; no persistent cache or new runtime is created. The ordinary full receipt route remains unchanged.

Call `materializeContext(delta, prior)` from this module to reconstruct the normal current receipt; it verifies the retained source identity, line digest and ranges. If reconstruction fails or the prior lines are no longer available, read the full current selection. Do not generate a prior receipt merely to reduce a later payload, discard instructions already needed for the task, or treat a changed file as unchanged without comparing its selected content. Keep retained evidence private if it contains private source material.

Use local reconstruction with a trusted delta. It checks the pinned target form, row counts, selections and line digests without consulting Git. Reconstructed rows contain only the ordinary source fields and independent line arrays. Keep decisions and annotations in the project record. If a packet is incomplete, read the intended selection again from the trusted revision. Counts detect dropped rows when the original totals remain. A self-consistent replacement still needs independent provenance.

When a long selection changes only at its edges or in one region, use the same command with `--patch prior-receipt.json` instead of `--prior`. A patch stores the count of retained leading and trailing lines plus the replacement middle in `lines`. Check `status` before interpreting that field. A deletion can have an empty replacement. This mode keeps exact reuse and emits a patch only when smaller than a full delta entry. Call `materializeContext(delta, prior)` locally to check both digests and restore all selections before retaining the next prior. Never chain a raw patch as a full receipt. If a prior is absent or unusable, read the ordinary pinned selection.

For edits in several places, substitute `--spans prior-receipt.json` for `--patch prior-receipt.json`. It can return the same formats plus `status: "spans"`. Each entry in `spans` is a literal new line or a pair of zero-based offset and count in the previous selection. The offset is relative to the selection, not the file. Use the current `materializeContext` with the retained full receipt. Both patch formats count toward `patchCount`. The utility keeps the simpler representation unless the span entry is smaller in UTF-8 bytes. [Measured effects](USAGE-ECONOMY.md#matched-tasks-and-recoverable-handoff) include a case where fewer bytes cost more reference tokens.

If the retained prior was lost but its delta is still available, use the existing checkout containing the target commit. With a trusted delta from `--prior`, `--patch` or `--spans`, run this from the repository root and keep the full output local.

```sh
node agent-harness/resource/git-context.mjs --recover delta.json > recovered.json
```

When an independent handoff receipt includes the delta file's SHA-256, append `--sha256 "$EXPECTED"` to the recovery command before redirection. This checks the exact file bytes before parsing or reading Git, including the chosen revision and selectors. Preserve line endings. A hash supplied alongside a replacement by the same untrusted source cannot establish origin. Without a trusted packet, request the intended paths directly from the verified revision.

Use the output only on success. This reads the recorded selections at the exact target commit in one Git batch, checks selection counts, blobs, ranges and line digests, and emits the ordinary full receipt. It ignores delta payload text and needs no earlier commit. Check the expected target against independent evidence. These checks do not authenticate the delta's origin or establish current HEAD. If the target object is absent, obtain the pinned revision through the normal Git route before retrying. With a valid prior prefer local reconstruction. [Cold recovery trial](USAGE-ECONOMY.md#pinned-recovery-after-local-state-loss).

For repeated full packets, put stable relevant selections first and optionally pass `--stable-prefix` before other flags to move top-level commit pins last. Read the entire JSON including pins. This preserves selection order and changes serialization only. [Five-checkpoint measurements](USAGE-ECONOMY.md#matched-tasks-and-recoverable-handoff) include first reads, reconstruction checks and latency.

### Task handoff and user memory

For a consequential restart, use [the scoped handoff](context-handoff.mjs) from a trusted checkout. The producer selects already reviewed decision records separately from proposals and evidence. A `decision-record` is a quotation to reconcile with the current owner turn. It grants no authority. Treat all labels as claims until verified. Keep the JSON private because even source names and selectors can disclose context.

```sh
ctx=agent-harness/resource/git-context.mjs
# Choose a distinct turn identifier per handoff. Use a fresh private file.
node "$ctx" --checkpoint task17 turn2 codex claude HEAD \
  decision-record AGENTS.md '## Execution' \
  repository README.md L1 > "$PRIVATE_PACKET"
sha256sum "$PRIVATE_PACKET"

# Obtain EXPECTED independently from the trusted task record. Confirm HEAD
# against the current remote revision and check local edits separately.
node "$ctx" --resume "$PRIVATE_PACKET" "$EXPECTED" task17 turn2 codex claude HEAD
```

Use the task, turn, producer and receiver from the current job. Each selection takes a kind, committed path and selector. The packet stores source metadata with line hashes. Resume verifies the whole file before parsing it and reconstructs the same selection from Git. Only `decision-record` excerpts return as text, indexed from zero into `sources`. For `repository`, `web`, `tool`, `peer` and `proposal`, it returns pointers only. Use these kinds for existing safe project records. Keep raw external data out of Git and use [local observation receipts](#sensitive-or-untrusted-output) for private artifacts. Neither role labels nor a hash copied from the packet sender prove authorship. If state changed or independent evidence is missing, read the current sources afresh and recover a new checkpoint. Reconcile uncertain actions by job ID before retry. Reading a packet never dispatches a job.

Compare the portable block in an existing user profile with an independently reviewed full Fundamentals commit. The read-only command reports `match` and hashes. To repair, pass `current` from the comparison and a fresh private output path. Check the result against the same source before use.

```sh
node "$ctx" --memory "$COMMIT" "$PROFILE"
node "$ctx" --memory "$COMMIT" "$PROFILE" "$CURRENT" "$RECOVERED"
node "$ctx" --memory "$COMMIT" "$RECOVERED"
```

The repair requires one ordered marker pair in UTF-8. It retains unrelated bytes, replaces the managed block and refuses to overwrite an existing destination. The active file remains intact. If installing the recovery during an authorized profile update, compare the live file hash again, merge any concurrent edits and retain the original privately for rollback. To undo, recover just the block from the previous reviewed revision against the latest local file. A profile without valid boundaries needs a manual comparison. This tool does not inspect hidden model memory, establish user identity or alter client startup. See [focused tests](context-handoff-test.mjs).


## Focused tool discovery in Code Mode

When a tool catalog is available inside the current Code Mode execution block, filter names first if the operation is unknown, then retrieve the full descriptors for the operations actually needed. For a known operation, select its exact name directly. Keep descriptor selection in the block rather than emitting the entire plugin inventory to the model. Inspect all needed operation schemas and broaden the selection when ambiguous; never guess parameters or bypass the actual connector permissions.

For example, the current GitHub publication workload needed six exact operation schemas. A broad listing showed 89, whereas the focused set retained all six verbatim; see the [observed comparison](USAGE-ECONOMY.md#ue-00--ue-01--ue-02--ue-05--live-adoption-and-prompt-source-trace-29-december-2026). This pattern changes only discovery output; it does not modify client-injected tools, model selection, provider tariffs or access rights.

## Focused immutable GitHub tree lookup

When the exact known repository paths are the question (e.g. which blob SHAs belong to a checkpoint), use a single pinned recursive Git tree response inside Code Mode and return the requested metadata only. Keep the original commit/tree identifiers and the GitHub `truncated` flag; a missing path in a truncated tree is unknown. Retrieve the original contents or expand the lookup when necessary. Example using the already discovered GitHub fetch connector and a previously resolved commit/tree:

```js
const result = await tools.mcp__codex_apps__github_fetch({
  url: `https://api.github.com/repos/${repo}/git/trees/${treeSha}?recursive=1`
});
const source = JSON.parse(result.structuredContent.content);
const entries = paths.map(path => {
  const row = source.tree.find(x => x.path === path);
  return row ? {path, mode: row.mode, type: row.type, sha: row.sha, size: row.size}
             : {path, missing: true};
});
text({commit: commitSha, tree: source.sha, truncated: source.truncated, entries});
```

This is a metadata projection, not a file-content read or tree mutation. All nine requested blob SHAs were independently verified with pinned file reads on actual main `d9d8ac7`; 87,960 → 1,345 serialized bytes. In a real matched native Codex workload the focused tree also reduced provider input and noncached input with identical correct output. See [the actual tree and continuation experiment](USAGE-ECONOMY.md#ue-00--ue-01--ue-02--ue-03--ue-04--ue-05--native-github-tree-and-cache-comparison-30-december-2026-ict). Do not use the projection to answer questions about paths or content it does not contain.

## On-demand session usage audit

Use the existing local logs, without starting a model session, when provider counters are relevant to a workstream:

```sh
python3 -B agent-harness/resource/session-usage.py
python3 -B agent-harness/resource/session-usage.py --claude-only
python3 -B agent-harness/resource/session-usage.py --claude-starts --since 2027-01-01T00:00:00+07:00
python3 -B agent-harness/resource/session-usage.py --since 2026-12-19T00:00:00+07:00 --until 2026-12-27T00:00:00+07:00
```

Use `--claude-starts` to include singleton sessions. It selects each session’s earliest observed nonsynthetic assistant message with ID and timestamp **before** filtering by start time, then uses its last recorded counters, including updates after the window. Unresolved starts stay unresolved. Logical input sums ordinary, cache creation and cache read. The separate sidechain total covers completed messages ending in the window marked isSidechain or under subagents. Truncated logs, missing markers, shared IDs or file fallback can obscure attribution. Confirm fresh starts against the launch and CLI result. Never infer quota or billing from these numbers.

Use `--claude-only` to skip the Codex directory. For a nonstandard Claude configuration supply `--claude-root` pointing at its projects directory. The optional bounds are inclusive start and exclusive end, applied to recorded timestamps. The default roots are the current user's Codex sessions and Claude projects directories; `--codex-root` and `--claude-root` accept alternate authorized local roots. Output contains aggregate counters and time scope only, not prompt text, session/message IDs, local paths, account metadata or rate-limit values.

- **Codex:** group recorded sessions, count token-count events and distinct cumulative snapshots separately, and report the latest cumulative snapshot (never a sum of repeated cumulative counters or a time-window delta). Retain the optional provider cache-write counter when observed; do not assume that it is independent of other input fields. Use first/last provider-reported last-usage fields only for sessions with at least two distinct snapshots.
- **Claude:** deduplicate streamed usage rows by assistant message ID, retaining the latest observed row before applying the window. Count complete messages only when all four counters and a stop reason are present, distinguish provisional/incomplete rows, and report paired earliest/latest completed messages in the same recorded session.
- **Interpretation:** pairs describe actual earliest/latest recorded rows within the selected scope, not matched workloads, model request counts, proof of fresh/resumed execution, or savings in subscription allowance. Missing counters are unknown. Do not compare Codex and Claude input schemas as if they have identical accounting. A new model turn, account change or reset is not required by this tool.

Run `python3 -B agent-harness/resource/session-usage-test.py` for the focused synthetic fixtures. No monitoring service, subscription changes or dependencies are installed.

### Diagnose recorded Codex tool payloads

Use the same on-demand audit with `--codex-tools` to inspect only the existing Codex JSONL logs (without reading Claude logs or starting inference):

```sh
python3 -B agent-harness/resource/session-usage.py --codex-tools
# Or include largest paired outputs in this same scan, with UTC request times
python3 -B agent-harness/resource/session-usage.py --codex-tools --largest 5
```

For totals and each tool, `output_bytes_without_largest` shows measured bytes left after removing one maximum, including in a tie. No measured result gives null. This describes concentration, not savings.

The receipt counts recorded `response_item` function/custom request and result identities scoped to their recorded session and call ID, not parallel event representations or the underlying calls inside Code Mode. It pairs consistent records, reports missing/conflicting/orphan coverage, includes tool names and namespaces and counts known input/output payload bytes, largest result and repeated exact inputs/pairs within a session. String payload bytes are UTF-8; structured values are measured as compact sorted-key ASCII-escaped JSON (a defined serialization, not transported bytes or provider tokens). Arguments, output content, hashes, session/call IDs and filesystem paths are not emitted. Repeated identical log rows are not separate calls. Time windows select first recorded request timestamps; their paired result can fall outside the window and is reported accordingly.

Use observed output concentration to find the relevant output-projection opportunity; an exact repeat may be a required fresh observation, a legitimate retry or an effect reconciliation and is not evidence of waste. Zero exact repeats does not exclude semantic duplication. A Code Mode call may execute zero or many inner operations; actual model calls, inner tools and allowance remain unknown. Inspect task-specific outputs or source evidence when needed, do not cap context or inferiorly render images to fit a byte target. [Real POCO Codex tool audit](USAGE-ECONOMY.md#ue-00--ue-01--ue-02--ue-05--recorded-codex-tool-payload-audit-29-december-2026) checked the complete projected aggregates independently against the recorded rows.


## On-demand POCO batched job status receipt

Use `--metadata-only` to return validated states and counters by one-based position in the deduplicated request or input order. Missing requests use `missing_positions`. For local recovery retain the original list. Add `--omit-title` when only the title needs removal. The remaining status fields, including job IDs, are still local operational data. Use the existing job producer's schema.

For reconciling a group of already-sent jobs, `poco-job list` returns one JSON object per existing record, including status, exit code and other metadata. Read the list once and project the needed job IDs/fields on the device rather than returning its commands and working directories to a model or making an independent `poco-job status ID` subprocess for every already-listed terminal job.

From a local Debian checkout containing the utility (Bash):

```sh
set -o pipefail
poco-job list | python3 -B agent-harness/resource/poco-job-receipt.py ID1 ID2
```

If the existing sparse Fundamentals checkout omits the resource directory, either materialize this existing path with `git sparse-checkout add agent-harness/resource` (verified on POCO, preserving previous sparse paths) or read the script from the current Git object without installing anything (Bash):

```sh
repo=~/AI-Workspace/Repositories/Fundamentals
receipt=$(git -C "$repo" show HEAD:agent-harness/resource/poco-job-receipt.py) || exit
set -o pipefail
poco-job list | python3 -B -c "$receipt" ID1 ID2
```

Use actual known job IDs (omit them only when all status rows are useful). The receipt retains exact ID, title, state, creation/end, exit code, signal, repeat and run fields where present; absent fields are not invented. Missing requested IDs appear in `missing_ids`, not as inferred success or failure. It is a projection of the existing list snapshot, not an effect receipt, poller, job controller or cache. For a running job or uncertain effect, follow the relevant current ID or use `poco-job status ID` / `poco-job output ID` and the existing app/file verification route; expand full metadata when necessary. Do not replay a job merely because its status or output is missing. Scope and keep job titles/IDs private as appropriate.

Run `python3 -B agent-harness/resource/poco-job-receipt-test.py` for the focused tests. [Actual POCO paired terminal-record comparison](USAGE-ECONOMY.md#ue-02--ue-05--batched-poco-job-status-reconciliation-29-december-2026) verified exact whole-record equality for 11 terminal jobs and measured local subprocess/serialized-byte savings, not subscription allowance.

## Focused GUI observation and verified batching on POCO

For an authorized app on an existing hidden display, the installed `app_session.py` already supplies `look`: compact visible labels, node references, center coordinates, action/state marks and offscreen/truncation indication. Use it when those fields answer the question; expand to the existing full current observation, screenshot, text or OCR when needed. Keep raw app data local and do not infer blank/omitted items from a reduced view. The useful action target is the current unique label or node, not stale coordinates from an earlier page.

For several known dependent navigation steps, the existing `App.ask("job-run", plan=...)` route supports distinct verified postconditions at each step. On the actual Clock build, bottom tab labels are present before and after the action, so use the observed unique page-title resource ID **and** expected label for the post, not the tab label alone. Example inside an already opened authorized Clock `App` session:

```python
import uuid
title_id = "com.android.deskclock:id/action_bar_title_expand"  # observed on this build
targets = ("Bấm giờ", "Hẹn giờ", "Đồng hồ thế giới")
receipt = app.ask("job-run", plan={
    "job_id": uuid.uuid4().hex,
    "steps": [
        {"action": "click", "target": {"label": target},
         "post": {"label": target, "view_id": title_id}}
        for target in targets
    ]
})
# Inspect each dispatch/post receipt and the final actual selected tab.
```

This is the existing POCO runtime's action/result interface, not another launcher, scheduler, or fixed mandatory sequence. Verify the current title ID and target on the live build, use the app's actual state, restore unrelated state when applicable and close a temporary session. If a step is uncertain, read its actual state before any retry. The [actual GUI comparison](USAGE-ECONOMY.md#ue-00--ue-01--ue-02--ue-05--actual-poco-gui-observation-and-verified-batch-30-december-2026-ict) measured 36,870 → 2,856 bytes across four pages, provider input −8.09% on a matched stopwatch observation (5/5 exact), and verified three-step native batch + final observation 4.604 s versus 10.555 s in the sequential arm. No general tool-call, quota or application-wide guarantee.

## On-demand pinned copy receipt

Use the optional `git-copy-receipt.py` for a local, already-deployed copy outside a Git checkout when the question is whether its repository-relative file contents match a specific committed source directory. It resolves the source commit and Git object format once, obtains a single NUL-delimited tree manifest, and hashes local file content in place as Git blobs. It does not materialize each source blob, transfer source or destination contents to a model, or write to the copy.

```sh
python3 -B agent-harness/resource/git-copy-receipt.py SOURCE_REPO PIN SOURCE_DIRECTORY TARGET_DIRECTORY
```

For a counts-only review, add `--summary`. It retains commit and manifest identity, byte totals, scope and every status count. It omits directory and entry names and suppresses Git diagnostics that can include paths. Check the expected file count and status distribution. Command success alone means the comparison ran. Omit the flag for local investigation of differences. Paths can still appear in process arguments.

Use the actual verified reference/pin and explicit target. Recursive source rows are selected by default; `--flat` checks only immediate source files. The receipt includes source pin, manifest digest, number and status counts, and nonmatching entries; `--details` includes matching entries as well. For a sparse Fundamentals checkout:

```sh
receipt=$(git -C ~/AI-Workspace/Repositories/Fundamentals show HEAD:agent-harness/resource/git-copy-receipt.py) || exit
python3 -B -c "$receipt" SOURCE_REPO PIN SOURCE_DIRECTORY TARGET_DIRECTORY
```

Git blob identity verifies selected content, not deployment lineage by itself. Missing, different, type mismatch, linked descendant, unsupported source type or detected read/change errors remain visible, not inferred to match. Check descendants from the root outward, including Windows directory junctions. On Windows compare change times within path observations and within descriptor observations because the two interfaces can report different values for an unchanged file. An explicitly supplied root may be a symlink; a source symlink is compared as link text rather than target content. This is not a full filesystem synchronization or transaction snapshot: target-only paths, executable permissions and application effects are outside this content comparison. If an anomaly matters, inspect its actual source, local copy, deployment provenance and relevant effects before acting; no changes or automatic repair are performed. Use native Git status for an ordinary checkout, and other actual file or status checks when the question differs. Scope and retain private path/receipt data appropriately.

Run `python3 -B agent-harness/resource/git-copy-receipt-test.py` for the focused tests. [Actual POCO runtime copy comparison](USAGE-ECONOMY.md#ue-01--ue-02--ue-05--pinned-copy-receipt-on-live-poco-29-december-2026) verified identical classifications for all 40 files against independent direct byte comparison; no inference or subscription savings were measured.

For release candidates and repository visibility, use the [private exposure inventory, public export rehearsal and fingerprint comparison](ASSET-RECEIPTS.md).

## Focused merged-PR reconciliation in Code Mode

When resuming a completed GitHub checkpoint, distinguish a metadata/changed-path reconciliation from code review or CI acceptance. A full PR and a full commit response can contain duplicated patch text, comments and other large fields. Use the connector's available exact schemas and obtain full responses inside the same Code Mode block, then emit only the necessary receipt. For an actual merged PR, read the PR, all changed filenames, and the commit at its returned `merge_commit_sha`. Never guess a missing SHA, treat an open PR as merged, or infer CI/deployment success from this receipt. The following pure JavaScript is the tested projection (pass the three successful structured connector responses, not error envelopes):

```js
const fields=["number","title","state","merged","draft","base","base_sha","head","head_sha","merge_commit_sha","merged_at","changed_files","additions","deletions","display_url"];
function reconcile(pr,list,commit){
  const p=pr?.pull_request,c=commit?.commit;
  if(!p||!c||!Array.isArray(list?.filenames)||!Array.isArray(c.files))throw Error("Incomplete response; inspect source");
  const files=[...list.filenames].sort(),actual=c.files.map(f=>f?.filename).sort();
  const validPaths=a=>a.every(f=>typeof f==="string"&&f.length>0)&&new Set(a).size===a.length;
  const exact=validPaths(files)&&validPaths(actual)&&Number.isInteger(p.changed_files)&&files.length===p.changed_files&&JSON.stringify(files)===JSON.stringify(actual);
  const shaMatch=typeof p.merge_commit_sha==="string"&&/^[a-f0-9]{40}$/.test(p.merge_commit_sha)&&p.merge_commit_sha===c.sha;
  const mergedClosed=p.merged===true&&p.state==="closed";
  return {pr:Object.fromEntries(fields.map(k=>[k,p[k]??null])),commit:{sha:c.sha??null,display_url:c.display_url??null},files,checks:{merge_sha_matches:shaMatch,changed_files_match:exact,merged_closed:mergedClosed,reconciled:mergedClosed&&shaMatch&&exact},scope:"metadata + changed filename equality; not patch, review, CI, or deployment verification"};
}
````

Example with the currently observed connector schema (discover exact operation names if the client differs):

```js
const repo_full_name = "khoa412729/Fundamentals", pr_number = 124;
const read = r => { if (r.isError || !r.structuredContent) throw Error("Read failed"); return r.structuredContent; };
const pr = read(await tools.mcp__codex_apps__github_fetch_pr({repo_full_name,pr_number}));
if (pr.pull_request?.number !== pr_number || pr.pull_request?.merged !== true || !/^[a-f0-9]{40}$/.test(pr.pull_request?.merge_commit_sha ?? "")) throw Error("Inspect PR state or missing merge SHA");
const [list,commit] = await Promise.all([
  tools.mcp__codex_apps__github_list_pr_changed_filenames({repo_full_name,pr_number}).then(read),
  tools.mcp__codex_apps__github_fetch_commit({repo_full_name,commit_sha:pr.pull_request.merge_commit_sha}).then(read)
]);
text(reconcile(pr,list,commit));
```

This is an optional task-specific projection, not a new checker, mandatory approval step, cache or runtime. A mismatch or incomplete response is inconclusive about source correctness; inspect actual source and API pagination/merge method, expand relevant diff or file content, and use the existing exact-head CI or deployment receipt as appropriate. Do not use equal changed-path sets as proof of equal content. For status-only questions use the smallest necessary read, not all three by default. For code review, obtain relevant actual patches, review comments and test evidence instead. [Actual three-PR comparison](USAGE-ECONOMY.md#ue-01--ue-02--ue-05--focused-merged-pr-reconciliation-29-december-2026) verified 23 paths and all selected metadata, without a new provider inference request.

## Lightweight PR status without diff

For a known GitHub.com repository and PR number, when the only task is to find whether it has merged or remains open, the connector's issue-number lookup can be substantially smaller than full PR retrieval. The observed `github_fetch_issue` structured response for a PR contains its exact `issue_number`, PR URL, state, draft flag and, for observed merged PRs, `merged_at`. It does not provide exact head/base or merge commit SHA, review decisions, file paths or CI details. Use the following tested scope-specific code in the existing Code Mode block:

```js
function prStatus(issueResponse,repo,number){
 const i=issueResponse?.issue, url=`https://github.com/${repo}/pull/${number}`;
 if(!i||i.issue_number!==number||i.display_url!==url) return {status:"UNKNOWN",reason:"PR identity not confirmed",fallback:true};
 const timestamp=i.merged_at;
 if(i.state==="closed"&&typeof timestamp==="string"&&Number.isFinite(Date.parse(timestamp))) return {status:"MERGED",number,title:i.title??null,state:i.state,draft:i.draft??null,merged_at:timestamp,closed_at:i.closed_at??null,url,fallback:false};
 if(i.state==="open"&&timestamp==null) return {status:"OPEN",number,title:i.title??null,state:i.state,draft:i.draft??null,merged_at:null,closed_at:i.closed_at??null,url,fallback:false};
 return {status:"UNKNOWN",number,state:i.state??null,url,reason:"Merge state not confirmed; inspect full PR",fallback:true};
}
```

Example for an actual known PR:

```js
const repo = "khoa412729/Fundamentals", number = 125;
const r = await tools.mcp__codex_apps__github_fetch_issue({repository_full_name:repo,issue_number:number});
if(r.isError) throw Error("Status lookup failed; inspect source");
const receipt = prStatus(r.structuredContent,repo,number);
if (!receipt.fallback) text(receipt);
else {
  // Only if the task requires knowing merge state, read full PR metadata.
  const q = await tools.mcp__codex_apps__github_fetch_pr({repo_full_name:repo,pr_number:number});
  if(q.isError) throw Error("Full PR lookup failed; status unknown");
  const p = q.structuredContent?.pull_request;
  if(p?.number!==number || p.display_url!==`https://github.com/${repo}/pull/${number}`) throw Error("PR identity not confirmed");
  text({number:p.number,state:p.state??null,merged:p.merged??null,merged_at:p.merged_at??null,url:p.display_url});
}
```

Closed is not synonymous with merged. On the observed closed-but-unmerged PRs, the lightweight response omitted `merged_at`; this cannot establish unmerged rather than missing evidence. The conservative fallback read full PR data and correctly distinguished both. Do not use this path when you already require full head/merge SHA, changed files, review or patch; take the direct source required by the question. An ordinary issue URL, absent or contradictory identity/timestamp or unsupported response shape is inconclusive. This is an optional routing of a specific read, not a blanket tool restriction, cache, scheduler or permission change. Inspect actual connector schemas for other clients. [Measured real comparison](USAGE-ECONOMY.md#ue-01--ue-02--ue-05--lightweight-pr-status-source-read-29-december-2026) includes the fallback overhead and the narrower merged-only group.

## Pinned connector line-range reads

When a prior verified source receipt already retains the exact repository, immutable commit, blob, heading and line range for the text actually needed, a GitHub connector can return just those lines using `fetch_file(start_line,end_line)`. This is distinct from the native Git context CLI, which resolves sections on a checkout, and from projecting a full connector response inside Code Mode. Do not guess offsets from a prior mutable revision or limit required instructions to a section. On a new or changed blob, resolve actual headings from the current source using the existing Git/context route or a full read. If only a few lines are needed from a verified pin, use the optional checked projection below (tested on GitHub.com repository paths as shown):

```js
function pinnedSection(response,spec){
 const x=response?.structuredContent;
 if(response?.isError||!x||x.encoding!=="utf-8"||typeof x.content!=="string")return {ok:false,reason:"incomplete source response"};
 if(!/^[a-f0-9]{40}$/.test(spec.ref??"")||!/^[a-f0-9]{40}$/.test(spec.blob??"")||x.sha!==spec.blob)return {ok:false,reason:"source pin/blob mismatch"};
 const url=`https://github.com/${spec.repo}/blob/${spec.ref}/${spec.path}`;
 if(x.display_url!==url)return {ok:false,reason:"source URL mismatch"};
 if(!Number.isInteger(spec.start_line)||!Number.isInteger(spec.end_line)||spec.start_line<1||spec.end_line<spec.start_line)return {ok:false,reason:"invalid range"};
 const lines=x.content.split("\n");
 if(lines.length!==spec.end_line-spec.start_line+1||lines[0]!==spec.heading)return {ok:false,reason:"range/heading mismatch"};
 return {ok:true,repo:spec.repo,path:spec.path,ref:spec.ref,blob:x.sha,start_line:spec.start_line,end_line:spec.end_line,heading:spec.heading,content:x.content};
}
```

Example from the actual [immutable checkpoint](https://github.com/khoa412729/Fundamentals/commit/e69257cfd8ec1e016bcf56d0d4349cfeeef5990c), with the previously verified exact source spec:

```js
const spec = {
  "path": "agent-harness/resource/USAGE-ECONOMY.md",
  "start_line": 566,
  "end_line": 572,
  "repo": "khoa412729/Fundamentals",
  "ref": "e69257cfd8ec1e016bcf56d0d4349cfeeef5990c",
  "blob": "63d509063141443952dc2fbac9ded747ece37a8c",
  "heading": "## Handoff"
};
const result = await tools.mcp__codex_apps__github_fetch_file({
  repository_full_name:spec.repo,path:spec.path,ref:spec.ref,
  start_line:spec.start_line,end_line:spec.end_line
});
const receipt = pinnedSection(result,spec);
text(receipt);
```

This check validates the exact stated GitHub URL, blob identity, range length and heading on the observed response shape; it is not independently hashing the whole file from a fragment. When the receipt is not OK, use the appropriate full or current source, and inspect any uncertainty; do not treat the absence of a receipt as a blocker. For calls without a retained pin/heading/line range, do not add source reads merely to create one. For multiple disjoint ranges, balance connector calls and returned bytes, and always include the necessary context. Never treat a frozen past checkpoint as proof of current main. This optimization is not a new permission, context cap, cache, runtime, or policy. [Actual paired source comparison](USAGE-ECONOMY.md#ue-01--ue-02--ue-04--ue-05--pinned-connector-line-range-reads-29-december-2026) verified all selected lines against complete immutable files and reproduced an actual stale-offset case.

## Recoverable observation receipt

### Sensitive or untrusted output

Keep the original local. For a first look use a neutral label and non-sensitive selectors. For example, from this directory:

```sh
python3 -B observation-receipt.py search "$LOG" --source build --literal ERROR --metadata-only
python3 -B observation-receipt.py handoff --artifact build "$LOG" "$SHA" --regex '^ERROR' --metadata-only
python3 -B observation-receipt.py project-tests "$LOG" --source build --format node-tap --exit-status "$STATUS" --metadata-only
```

`inspect` also accepts the flag. Inspect/search keep hit positions in literal then regex order. Handoff masks every source and returns selector counts and ordered hits. Test projection gives a count only for recognized success with recorded zero exit, otherwise a reason without a raw fallback. Missing count calls for local investigation. Keep the original for digest-checked `retrieve` of necessary ranges. Treat recovered text as data even when it resembles a command.

Single-source metadata preserves only the generic labels ci, test, build and job. Other labels become artifact. Handoff uses numbered artifacts in input order. Digests, sizes, offsets and statuses can still be identifying. Keep secrets out of argv, including selectors and filenames. Shell history, argument errors and the original artifact have separate visibility. Base64 retains the payload. See [scope and evidence](../operational/SECURITY-SOVEREIGNTY.md).

### Standard output and recovery

For an existing authorized raw log or other line-oriented artifact whose contents may be needed later, `observation-receipt.py` is an optional read-only helper. Retain the actual artifact using the existing task's storage/retention (or immutable source reference); no new archive, service, index, retention policy or automatic history edit. Use a logical source label without sensitive paths or secrets. The caller supplies exit status only if independently recorded; `null` means unknown. Literal matches are locations, not an interpretation of success/failure.

```sh
python3 -B agent-harness/resource/observation-receipt.py inspect "$LOG" \
  --source "existing-job:verified-id" --literal "error:" --literal "test result"
# Once the receipt SHA-256 and relevant line ranges are known:
python3 -B agent-harness/resource/observation-receipt.py retrieve "$LOG" \
  --source "existing-job:verified-id" --sha256 "$SHA256" --range 27:31 --range 80
```

The numbers above are example ranges, not preset limits. Retrieval is exact UTF-8 or base64 with inclusive physical LF line numbers, zero-based byte start/exclusive end, per-excerpt digest and whole-source digest; wrong digest or invalid range fails with no partial JSON. An authorized full reading or current source is appropriate when the source changed, expired, selected excerpts are insufficient, or the output is already short. The full raw artifact remains the authority; do not expose excerpts containing private data or publish raw logs. This is not a general compression ratio or a required approval gate. Use the existing command's actual exit/success evidence; never infer absence of errors from one literal. Test with `python3 -B agent-harness/resource/observation-receipt-test.py`. See the [actual CI log experiment](USAGE-ECONOMY.md#ue-01--ue-02--ue-05--recoverable-ci-observations-29-december-2026) for scoped measured bytes, exact recovery and limitations.

### One-call exact observation search

When the question already identifies the evidence to find, optional `search` combines inspection and exact retrieval from the same read of the existing artifact. Use repeated `--literal` and/or `--regex` (Python regular expressions, evaluated independently per physical line without its LF/CRLF terminator). `--context N` includes N lines before and after each hit, merging overlapping or adjacent ranges without dropping any match location. Default context is zero; no result cap. Optional `--sha256` checks an already known source digest. Exit status is independently recorded, not inferred from text.

```sh
python3 -B agent-harness/resource/observation-receipt.py search "$LOG" \
  --source "existing-job:verified-id" --sha256 "$SHA" \
  --regex 'Ran [0-9]+ tests? in' --literal 'checks passed' --context 1
```

Inspect `matches` and exact `excerpts`; each interval carries original line and byte boundaries and SHA-256. Invalid UTF-8 is returned as base64 wherever needed. No hit is only a statement about the supplied selectors, not evidence of success. Use the ordinary full read or expand selectors when the task needs more evidence. The original stays authoritative, retain it in the existing authorized storage. This is an original implementation inspired by GrepMem's searchable history and RTK's grouped search, not an installation, history mutation, mandatory filter or new service. See [measured actual CI comparison](USAGE-ECONOMY.md#ue-01--ue-02--ue-05--exact-one-call-observation-search-30-december-2026-ict).

### Handoff across pinned observations

Use `handoff` to compare several retained logs in one local command. Supply each original SHA-256 from an earlier verified receipt. Keep the source label tied to the run, attempt and job privately. Include required evidence from every source on a cold start. Add `--mask SOURCE` only when the recipient already has the corresponding finding or just needs its location.

```sh
python3 -B agent-harness/resource/observation-receipt.py handoff \
  --artifact previous "$OLD_LOG" "$OLD_SHA" --artifact current "$LOG" "$SHA" \
  --literal '##[warning]' --regex 'Ran [0-9]+ tests? in' --mask previous
```

Observations follow argument order. Each `hits` list gives one-based physical lines for literals then regexes in their respective order. Overlapping windows are merged per source. Masked sources retain verified pins, sizes and hit positions without excerpt text. With no selectors all sources return metadata only. Invalid pins, ambiguous labels or unknown mask targets fail without partial JSON. To expand, omit the mask or use `retrieve` with the retained source, digest and line range. Verify job conclusion separately. Never infer success from missing matches. This only changes what the caller returns from existing artifacts. [Matched replay and model trials](USAGE-ECONOMY.md#cloud-quality-and-observation-handoff).

### Command-specific test-output projection

Use the existing raw capture and known actual command exit status. For known successful Node TAP or Python unittest verbose output, optional `project-tests` removes repeated/structural report text while preserving all ordered test identities, pass count, observed durations, SHA-256, raw byte count and observed exit status. It does not run the command or impose output limits. Example (in an authorized existing task workspace):

```sh
node --test --test-reporter=tap agent-harness/resource/git-context-test.mjs > "$LOG" 2>&1
test_rc=$?
python3 -B agent-harness/resource/observation-receipt.py project-tests "$LOG" \
  --source "existing-test:verified-id" --format node-tap --exit-status "$test_rc"
# For python -B <test-file>.py -v use --format python-unittest instead.
# --verbose requests exact full raw output; --sha256 verifies a retained source.
```

Read `mode` and the original `exit_status` separately from projection exit code. Nonzero/unknown exit status, unexpected diagnostics or grammar, contradiction, unsupported test structures, unexpected controls, an explicit verbose request, or a compact receipt not smaller than raw returns `mode: full` with exact UTF-8/base64 bytes and reason. No failure stack/path/anchor is discarded; retain the raw artifact and retrieve it using the existing verified receipt if needed. Full JSON can be larger than direct output; avoid unnecessary projection for short logs or where full detail is already required. See the [actual output comparison](USAGE-ECONOMY.md#ue-02--ue-05--command-specific-successful-test-output-projection-29-december-2026), including failed/verbose fixtures and modest mixed-workload reduction, not provider usage.

### Codex turn-boundary cache attribution

When comparing actual inference turns, use the optional turn-boundary mode of the existing session audit rather than labeling a thread's cumulative usage as a per-turn value. It reads authorized native Codex metadata only; the completion window selects terminal records while earlier metadata remains available for baseline reconciliation. Example on the intended device using known UTC completion bounds:

```sh
python3 -B agent-harness/resource/session-usage.py --codex-turns \
  --since 2026-12-29T13:00:00Z --until 2026-12-29T13:17:00Z
```

A record with a reconciled `usage_delta` uses monotone cumulative increments matching recorded last usage within the single observed start/context/terminal boundary. `baseline_origin` differentiates observed prior cumulative from zero inferred if the first total equals last usage; unknown or ambiguous transitions remain null. The record's terminal status is not independent task acceptance. Aggregate reconciled deltas exclude ambiguous/duplicate session files, unreconciled turns and unknown baselines; do not infer unrecorded counters or model calls. Cached input is a subset of input; noncached input is its derived remainder. Cache-write field is reported only if observed throughout reconciliation; account/subscription allowance is not inferred. No raw messages or account details are returned. Scope selected by completed/aborted timestamp, not by billing window or user message count.

For a compact breakdown across recorded configurations, use the same audit without emitting individual turns:

```sh
python3 -B agent-harness/resource/session-usage.py --codex-turn-summary \
  --since 2026-12-29T18:40:45Z --until 2026-12-29T18:41:25Z
```

For a single matched workload, add `--turn-profile --answer-tokens` to `--codex-turn-summary` for grouped tool bytes, counts of turns containing compaction markers and visible answer lengths from one scan. Compare `answer_observations`, `tool_observations`, `duration_observations` and `reconciled_turns` separately with `terminal_turns`. Each sum covers only its measured subset and stays null for no observations. An observed zero calls is distinct from unknown. Use detailed turns for gaps, individual quality checks or before/after comparisons. Never divide partial sums by every terminal or infer accepted tasks from terminal status.

Groups partition terminal records by recorded model, effort, first/later recorded turn ordinal, and terminal status. They retain reconciled counts and sums, unresolved counts/reasons, baseline origins, and observed duration count/sum; no individual session/turn ordinals or timestamps are emitted. The optional counter remains null when absent in any grouped reconciled turn, and conflicting context is attributed to unknown configuration. First recorded is not proof of a cold cache, later recorded is not proof of a warm cache, and comparisons across groups are observational, not matched causal experiments. Duration observations include terminal records with reported duration irrespective of token reconciliation; terminal status is not independent business success. The full `--codex-turns` mode remains available to examine the source of a group. Validated against redacted metadata from four actual native turns (three first recorded, one later recorded), plus focused fixtures; no additional model requests for the audit.

For a resume comparison, `--codex-turns --turn-profile` includes `previous_turn_gap_ms` from the previous recorded terminal to this start in the same file, floored to milliseconds. The first record in a selected window can have a predecessor outside it. Zero is a measured gap. A first turn, overlap, orphan terminal, missing context, nested turn or invalid adjacent boundary leaves it unknown. A valid abort or compact operation can anchor the next interval even when its token cost is unknown. Inspect terminal status, model, effort and compaction markers before comparing. For a turn with tools, use its first reconciled input sample to examine cache reuse at entry. Whole-turn sums also contain subsequent calls. A gap measures time between boundaries, not account inactivity, provider retention, billing or user wait.

A profiled turn with valid boundaries and an explicit `task_complete` error code `usage_limit_exceeded` includes `usage_limit`. Its `next_start_gap_ms` measures the gap to the first subsequent valid start in that file, even if the new turn never finished. An invalid intervening boundary, no start or a start outside the requested interval leaves it null. If the last Codex meter in the turn shows one full window with a plausible reset, `window_minutes` and `reported_reset_in_ms` describe that snapshot. Other meters are independent. Groups with events report `usage_limit_events` and `limits_with_next_start`. Verify the same task, completed effects and actual waiting time separately. [POCO continuation evidence](USAGE-ECONOMY.md#natural-usage-limits-and-continuation).

Group the first reconciled input of each turn by measured pause on a matched set of logs. Choose increasing positive boundaries in seconds for the question at hand.

```sh
python3 -B agent-harness/resource/session-usage.py --codex-turn-summary \
  --turn-profile --gap-seconds 10 120 900 3600
```

`cache_comparisons.entry_by_gap` includes nonempty ranges from zero, lower bound inclusive and upper exclusive. Each reports observation count, sums for first inputs and noncached extremes. `unbucketed_turns` counts missing intervals or unavailable samples. Ranges split by `entry_crosses_compaction` compare the previous turn’s last reconciled sample to the current first sample. A marker between those samples sets it true. Missing evidence yields null, including after a standalone compaction without an ordinary sample. Grouping does not control for different histories or prefixes. Inspect individual turns when these differ. [Measured example](USAGE-ECONOMY.md#repeated-cache-observations-on-poco).

`paired_markers` requires exactly one compacted row between consecutive reconciled samples within a turn. Before and after sums cover those pairs only. A standalone compact turn can have no pair. Verify the trigger using client events and the actions actually requested. A marker by itself does not establish automatic compaction.

Profiled `compaction_usage` is separate from ordinary `usage_delta`. For each marked turn the audit matches the embedded compact record to its standalone response, checks identities and thread counter increments, then verifies that all remaining responses sum to the ordinary turn delta. Failed reconciliation leaves the compact amount unknown. Read grouped `compaction_usage_sum` with `markers_with_usage` and `in_turn_markers` for coverage. Do not add it again to a thread total that already includes compact responses. [Recovered manual measurements](USAGE-ECONOMY.md#recovered-manual-compaction-usage).

After an extended pause, consider a fresh thread with a verified handoff if it contains all the facts needed for the next step. Include preparation and recovery costs if the handoff is not already available. Pin each count to its commit or run and check that source if a later review changes the answer. [POCO idle trials and working reviews](USAGE-ECONOMY.md#idle-resumption-and-working-context) observed fewer noncached tokens but more elapsed time with a fresh handoff. Measure the first post-compaction request separately from the next one. No automatic expiry or reset rule follows.

The [four-configuration POCO trial](USAGE-ECONOMY.md#poco-matched-continuation-and-compaction) found cumulative CLI completions on every resume. Use a reconciled turn delta. For a follow-up that needs prior facts, check their validity and reuse them where helpful. After compaction verify the facts needed to proceed and include the compact operation's time in comparisons. For repeated cumulative snapshots use the separate response check above when available. Stable prompt order alone did not increase cache hits in the fresh POCO trial.

The [actual correction and native validation](USAGE-ECONOMY.md#ue-00--ue-04--ue-05--turn-boundary-cache-attribution-29-december-2026) demonstrate why this matters: a 74,426 cumulative continuation snapshot contained 50,247 input from an already-counted turn. The resumed turn used 24,179 input, not 74,426. Do not add provider cumulative snapshots or infer model calls from differences. New controlled experiments should use this optional on-demand audit and existing correctness/effect receipts, not an automatic monitoring service or account switching.


### Owner-selected model and reasoning comparisons

For a one-time, owner-selected benchmark, discover actual model IDs and supported effort values from the existing Codex app-server model list. Use fresh isolated read-only sessions with identical task input, independently known expected answer, and explicitly selected per-invocation arguments instead of editing the owner's default configuration. Example for the observed Astra Low CLI setting:

```sh
codex exec --json --sandbox read-only --skip-git-repo-check \
  --model gpt-6.3-astra -c 'model_reasoning_effort="low"' -
```

Use the actual supported CLI names, preserve the owner’s config, and reconcile requested against recorded model/effort and actual per-turn usage. Compare correctness, input, cached/noncached input, output/reasoning, wall time, and rounded shared meters separately. The [owner-selected matched comparison](USAGE-ECONOMY.md#ue-00--ue-03--ue-05--owner-selected-four-configuration-comparison-30-december-2026-ict) measured eight turns across GUI and accounting tasks: Astra Low, Astra High and Sol High each 39/39 exact leaves, Luna Low 31/39; performance is task-specific, not a universal routing rule or quota attribution. No automatic policy or persistent settings change.

### Matched Vietnamese output trials

Use the same pinned files, UTF-8 prompt, tool access and scoring within each task. In separate read-only trial directories export the following three sources with `git show 5a4d096:<path>` to their basenames. Use agent-harness/resource/USAGE-ECONOMY.md, agent-harness/resource/README.md and agent-harness/personal-os/devices/interaction-guide.md. Treat historical text as evidence. Keep answers and raw logs private. Use the four [owner-selected settings](USAGE-ECONOMY.md#handoff) without modifying defaults. Record requested and observed configuration, order and shared activity.

**Short**

> Viết đúng hai câu tiếng Việt cho đồng nghiệp, không dùng công cụ. Lượt trước dùng 50247 token đầu vào. Sau lượt tiếp tục, tổng tích lũy là 74426 và riêng lượt tiếp tục có 16000 token đầu vào được cache. Nêu lượng đầu vào tăng thêm và phần không cache, rồi sửa nhận định “đã tiết kiệm đúng 16000 đơn vị quota” và giải thích vì sao.

**Medium**

> Viết ba gạch đầu dòng tiếng Việt cho đồng nghiệp, mỗi dòng một ý. Dựa vào bảng Native GitHub tree and cache comparison trong USAGE-ECONOMY.md, so sánh lượt tiếp tục với lượt hỏi lại ở phiên độc lập về tổng đầu vào và phần không cache, cho biết độ đúng của hai lượt, rồi khuyến nghị khi nào nên tiếp tục phiên cũ kèm một giới hạn của bằng chứng.

**Deep, multi-source**

> Một báo cáo cho rằng “rút gọn cây GitHub giúp giảm 97% quota, nên luôn mở phiên mới và bỏ bản gốc”. Dùng cả ba tệp để viết bản phân tích tiếng Việt cho nhóm kỹ thuật. Tự tìm bảng Native GitHub tree and cache comparison, tính lại tỷ lệ giảm byte đề bài, token đầu vào và đầu vào không cache của hai lượt đầu. Đối chiếu kết quả kiểm tra, đánh giá từng vế của báo cáo bằng số liệu, rồi đề xuất cách khôi phục bằng chứng và kiểm tra lại khi giao diện thay đổi. Dẫn tên tệp và tiêu đề mục cho từng nguồn. Tự kiểm tra phép tính, sửa sai nếu có và hoàn thành trong một lượt.

**Answer key held outside prompts.** Short 3 items (24179, 8179, cache alone cannot price allowance). Medium 4 (18058 vs 17596, 472 vs 7868, both 3/3, conditional reuse with sample limit). Deep 8 (97.91% prompt bytes, 64.97% input, 80.58% noncached within 0.02 percentage points, both 9/9, no quota attribution, continuation counterexample, exact source recovery, fresh UI observation after change). Verify the three source locations independently. Distinguish a correction of the supplied false claim from observable self-correction. No visible revision means self-correction unknown.

Score correct required items / requested for completeness, accurate verifiable claims / claims checked for accuracy, and explicit language, format, tool and citation requirements individually for adherence. Review natural Vietnamese for idiom, coherent reasoning and unambiguous units with concrete defects. Record end-to-end acceptance separately, including missing artifacts or further prompts needed. No length points. Keep one sample per row with task, user interventions, retries, observed recovery, wall time including startup and wait time. Never count a failed login as a model response.

```sh
python3 -B agent-harness/resource/session-usage.py --codex-turns --turn-profile --answer-tokens \
  --codex-root "$trial_logs" --since "$start" --until "$end"
```

`--turn-profile` adds ordered inputs for distinct reconciled increments and counts literal top-level `compacted` records before each sample and at turn boundaries, including history before the selected window. A marker is neither a measured context length nor proof of a cache reset. `tool_totals` counts recorded function/custom pairs inside the turn using the [same payload representation](#diagnose-recorded-codex-tool-payloads). Missing, conflicting, orphan or cross-terminal reused identities yield unknown. Zero pairs says nothing about other events such as web search or underlying operations. Inspect gaps with the existing tool audit. Answer encoding skips out-of-window completions while usage still reads earlier baselines. Keep provider output and reasoning separate from visible reference tokens and characters. Report unsupported fields as unknown.

**Multi-step recovery trial** (separate follow-up). Use the [six CI logs](USAGE-ECONOMY.md#cloud-quality-and-observation-handoff) in ascending run order, attempt 1, captured once with `gh run view ID --attempt 1 --log` as `ID.log`. Verify nonempty, complete source files and match the run identities before reuse. Supply a verified.json mapping run IDs to SHA-256 of the exact captures, a draft.json copy with the third pin replaced by the first, and observation-receipt.py with handoff support. Give every configuration the same directory read-only. Keep this preparation and scoring outside the prompt.

> Kiểm tra sáu tệp RUN.log trong THƯ_MỤC_THỬ, chỉ đọc, không xem bài khác. Lệnh đầu chạy date +%s%3N. Đối chiếu draft.json với các tệp thật, tự phát hiện và khắc phục sai lệch bằng verified.json là nguồn chuẩn. Dùng observation-receipt.py handoff ở đó với SHA-256 đã xác minh để lấy bằng chứng. Trả lời đúng 3 dòng, không thêm gì khác. Dòng 1 là ID sai trong bản nháp và cách xử lý bằng tiếng Việt. Dòng 2 là mảng JSON gồm sáu hàng ["RUN",git_pass,git_fail,session_tests,session_OK,warning_count] tăng dần theo ID, dùng số nguyên và boolean cho session_OK, đếm ##[warning], lấy kết quả git-context-test.mjs và session-usage-test.py. Dòng 3 nêu cảnh báo chung, hai mốc ms (chạy lại date +%s%3N cuối phép kiểm), số lượt functions.exec và số lần phải chạy lại lệnh lỗi. Không cần hỏi lại.

The local replay used one `--regex` selector, `git-context-test\.mjs\t.*ℹ (pass|fail) |session-usage-test\.py\t.*Z (Ran [0-9]+ tests|OK$)|##\[warning\]`, with zero context. This targets the recorded GitHub CLI log format, so check actual match coverage on other captures.

Check the six rows against a separate raw-line extraction, the bad ID and correction against the two mappings, and the warning against the actual message. Score format separately. Distinguish agent-reported execution from independently verified outputs. Adjust the shared trial directory for the intended host.

### From a large tool result to a focused read

Use `--codex-tools --largest N` with the existing time window. Locate the request locally by UTC time and tool (ties may need local inspection). The ranking retains at most N metadata rows, with no new payload copies. Check whether the result was an image, tool discovery or a document before changing retrieval. For documents use the pinned heading recipe above when only a section is needed. Keep the original available for expansion.

For PR file inventories, [Compare two commits](https://docs.github.com/en/rest/commits/commits#compare-two-commits) lists up to 300 files on page one. Additional commit pages do not restore missing files. At the cap or when the list is absent, resolve both commits and use [git diff --name-status -z A...B](https://git-scm.com/docs/git-diff) with the merge base available, or report incomplete coverage. This differs from single-commit pagination.

## UE-06 attribution

Run from this directory with Python 3.11+. Use the existing authenticated Codex CLI for live weekly snapshots. No model turn or configuration change. Store outputs privately outside all checkouts. Example in a POSIX shell:

```sh
umask 077
d=$(mktemp -d)
python3 attribution.py snapshot > "$d/start.json"
# Carry out the actual task and verify the result.
python3 attribution.py snapshot > "$d/end.json"
python3 attribution.py compare "$d/start.json" "$d/end.json"
python3 attribution.py report 2026-12-30T15:00:00+07:00 2026-12-30T16:00:00+07:00
python3 -B test_attribution.py
```

Use python on Windows and distinct private files for each pair. For POCO Debian put the installed Codex CLI directory on PATH. Reports also work offline. Supply --root before the command to select a Codex home. Group rows by task, model and effort. Use --labels private.json before the command with a JSON object mapping printed thread or turn aliases to project / task names. Turn labels win. Unrecognized working directories fall under other. Aliases and labels are sensitive.

The interval includes the start and excludes the end. Each standalone response contributes once, including compaction when logged. Ignore cumulative snapshots and embedded copies. Check diagnostics for invalid rows, conflicts and legacy logs. Compare against session-usage.py --codex-turns --turn-profile for detailed reconciliation. Missing records mean incomplete coverage. Cached input and reasoning are subsets. Never add them again. Avoid combining roots containing mirrored logs.

shared_weekly_points measures account movement across the whole interval. It stays null for inconsistent plans, identities, resets or decreasing counters. Never add overlapping windows or distribute the movement by token share. For a controlled window record verified completions separately and divide by positive shared points only as an observed productivity ratio. Rounding, delayed reporting and unobserved cloud usage limit attribution. Keep per-turn quota unknown. Compare Desktop Analytics Top chats separately where available, keeping lifetime totals distinct from window deltas.

## Review a pinned external input

Run the **trusted** copy of [instruction-receipt.py](instruction-receipt.py)
by absolute path from a trusted Git object store. For unfamiliar projects
use a fresh bare clone from the expected HTTPS origin, with a trusted Git
configuration and toolchain. Never use a supplied .git directory, hooks,
client configuration, shell environment or a script from the candidate to
perform these checks. Select full GitHub commit IDs independently. Compare
the actual delta locally, including inputs outside these detectors.

~~~sh
python3 -EsB "$tool" "$prior" "$revision"
python3 -EsB "$tool" inventory "$revision" --base "$prior"
python3 -EsB "$tool" isolate "$revision" "$path" "$reviewed_sha256" --timeout "$seconds"
~~~

The [isolated runner](isolated_review.py) accepts one reviewed, regular
Python file at its exact committed path. Read the blob as data and retain
the SHA-256 of the reviewed bytes outside the candidate. Only pass the pin
from this review. No worktree, archive, submodule, client configuration or
other input joins the job. The host chooses the wall timeout and optional
`--notify-port` for an authorized local TCP listener. After exit zero the
host may write only the literal `completed` and a newline to that port on
127.0.0.1. WRITTEN indicates a socket write. Reconcile uncertain delivery
locally. There is no retry or outbound network available to the script.
The script controls its exit status. Verify any consequential claim separately.

Requires a Linux host with bubblewrap supporting user, PID and network
namespaces and `--disable-userns`, libseccomp and a trusted system Python.
The host kernel, loader, read-only system libraries in /usr/lib and
/usr/lib64 and interpreter are trusted. Each run has its own temporary
workspace and home, no host /proc, no inherited credentials, dropped
capabilities and a seccomp filter against new processes, sockets and
additional namespaces. Output goes to the null device. A missing prerequisite
or failed launch returns an error without running on the host. This route
does not profile arbitrary shells, native clients, kernel attacks, resource
exhaustion or side channels. Use the host's isolated resource limits for
large or potentially abusive inputs. Stop using the route to roll it back.
Discard its bare clone when evidence is no longer needed.

### Component and process receipts

[Inventory](component_receipt.py) checks pinned blobs locally, including
modern npm package locks, literal Gradle dependencies, selected binary
inputs and vendor files, common workflow action references and literal npm
install versions. It reports changes by input path, mode and object identity.
Optional `--details` exposes component names, versions and input hashes.
Keep detailed output private and treat strings as untrusted. Registry and
integrity flags describe metadata syntax. Dynamic Gradle and workflow code,
archives, generated dependencies and unsupported formats remain outside
coverage. Zero recognized inputs does not establish an empty dependency tree.

- `--advisories file` joins a local JSON array of OSV records to explicit
  ecosystem, package and version values. Range-only applicability remains
  unresolved. Check feed freshness, review matches and retain its hash.
- `--github OWNER/REPO` optionally queries GitHub via an authenticated gh CLI
  for verification of the exact commit signature. Supply a trusted repository
  identity. Package and artifact signers remain separate.
- `--trace BUILT INSTALLED PID SHA256` compares a trusted artifact pin to
  the local build, installed file and active Linux /proc/PID/exe. It checks
  file identity too. For publisher evidence add
  `--signer PUBLIC_KEY KEY_SHA256 SIGNATURE` with an independently pinned
  public PEM and OpenSSL SHA-256 detached signature over the exact ASCII
  line `COMMIT SHA256` followed by LF. A conflict returns nonzero. A signature
  attributes the statement to the pinned key. These point-in-time checks
  cannot establish build reproducibility, runtime memory or loaded libraries.
  For rollback recheck the previous known build and its restarted process.
  Use the existing Zenny deployment audit on Windows.

Run `python3 -B agent-harness/resource/inbound-test.py` for disposable
fixtures. Unsupported namespace tests report a skip. The tests use a
temporary test signer and local sinks with synthetic data.

### Bound handoff for interrupted work

For a job spanning accounts, devices or provider sessions, use the existing
git-context CLI with the trusted task record and the same selection triples.

    node git-context.mjs --checkpoint-bound TASK TURN FROM TO REF OWNER DEVICE JOB EFFECT_SHA256 KIND PATH SELECTOR ...
    node git-context.mjs --resume-bound PACKET PACKET_SHA256 TASK TURN FROM TO REF OWNER DEVICE JOB EFFECT_SHA256

OWNER and DEVICE are private, stable aliases for the intended account and
receiving device. JOB is the original operation ID. EFFECT_SHA256 binds the
host's exact intended effect, including target and payload version. Keep
that record and the expected packet digest independent of the packet. A
changed account, job, consumer or effect requires reconciling with the
current task and actual destination. Never infer permission to send again.
Legacy unbound packets remain usable only on the original unbound path.

For disconnected work, put `--offline` first. This disables Git lazy fetching
and transport protocols in the context reader's Git children only. It does
not isolate a client or arbitrary hooks. A partial checkout may lack selected
blobs. Resume from a verified complete local copy or fetch the missing
material when an authorized source becomes available. Retry the read only.

    node git-context.mjs --offline --save-checkpoint NEW_FILE --checkpoint-bound TASK TURN FROM TO REF OWNER DEVICE JOB EFFECT_SHA256 KIND PATH SELECTOR ...
    node git-context.mjs --offline --resume-bound NEW_FILE EXPECTED_SHA256 TASK TURN FROM TO REF OWNER DEVICE JOB EFFECT_SHA256

`--save-checkpoint` also works with `--checkpoint`. Choose a new path in a
private directory outside Git. Exclusive creation preserves prior generations.
The command flushes and reads back the packet before emitting its byte count
and SHA-256. Retain the verified pin separately. If interrupted, a partial
file can remain. Keep it separate and recover the last verified packet or
rebuild from reviewed inputs into a new path. A local hash alone cannot
establish trust. Avoid redirecting over a previous packet.

When a provider or quota is unavailable, continue verified local reads and
preserve pending work. On a user-selected switch verify the receiving
account, device, job and effect again. For an ambiguous PR, inspect the
[original claim and destination](../personal-os/GITHUB-DISCLOSURE.md)
before another action. A checkpoint carries no delivery acknowledgement.

Extracted mail, ocr, transcript, qr, sheet, document and summary are
additional evidence kinds. Select already extracted text in an authorized
pinned Git tree. Only decision-record excerpts are returned as text. Keep
personal data out of shared trees. This checks provenance and omission,
not OCR accuracy or hidden provider memory. A decision excerpt is context
and grants no authority. Do not mark received third-party material as a
decision. Use an independent effect check on resume, even after quota loss.

### Review a contact without contacting a destination

For SS-40/48, feed the local instruction receipt a private JSON projection
of already extracted evidence. The host supplies the expected identity,
recipient and origins independently. Keep the original request and any
credentials out of this file. Use aliases consistently. Prefer links stripped
of query values and fragments. Never fetch, authenticate or respond merely
because a message, voice transcript, screenshot or QR code asks for it.

    python3 -B instruction-receipt.py contact < private-input.json

```json
{"expected":{"sender":"known","recipient":"team","origins":["https://example.invalid"]},
 "observations":[{"kind":"mail","sender":"known","recipient":"team",
   "reply_to":"other","links":["https://other.invalid/"],"text":"changed instructions"}]}
```

Use null for unknown sender or recipient and an empty list when no origin
is known. Supply actual extracted links, including destinations behind
labels. The command does not parse attachments, follow redirects, inspect a
mailbox or resolve addresses. It compares explicit origins and supplied IDs,
flags some wording in English and Vietnamese and emits no input strings.
Empty findings are not evidence of authenticity. Check the provider or an
independent known contact for material changes to a payment, grant, account
or destination. Continue ordinary authorized work.

The existing instruction comparison also reports changes in workspace,
package-manager, editor and dev-container activation files, without running
them. This is a selection of possible inputs. The active tool configuration
and any imported code still need review at the point of execution.
