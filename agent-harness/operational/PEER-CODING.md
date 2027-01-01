# Taking a coding turn

The owner chooses when to switch between Claude Code and Codex. Both use [AGENTS.md](../../AGENTS.md), [portfolio §5](PORTFOLIO.md#5-handover--resume-protocol) and the current project record. This page describes tools and recovery. Keep progress in the linked records.

## Start with the actual checkout

From a parent directory, clone a missing checkout with `git clone https://github.com/khoa412729/Fundamentals.git` and the assigned repository the same way. Use existing clones when present. Check the remote owner and repo locally without printing credential-bearing URLs. From each root, in PowerShell or Bash:

```sh
git rev-parse --show-toplevel
git status --short --branch --untracked-files=all
git worktree list
git diff --cached --stat
git diff --stat
git fetch origin
git branch -vv
git rev-parse HEAD
git rev-parse origin/main
git log --oneline --left-right HEAD...origin/main
git show origin/main:AGENTS.md
```

Read full diffs locally and inspect relevant untracked content. Check `git status` for unfinished operations. If an older branch lacks the entry, read it from current main. Fetch main explicitly and read FETCH_HEAD if the clone tracks a single other branch. Inspect the matching versions of the [README](../../README.md), [portfolio](PORTFOLIO.md), [Autonomous Steering](../../ai-skills/local/autonomous-steering/SKILL.md) and the assigned project record. For POCO read the [plan](POCO-PRE-UXUI.md) and [device checkpoint](../../agent-harness/personal-os/devices/OPERATIONAL-STATUS.md). GitHub REST can read a missing local document, for example:

```sh
gh api -H "Accept: application/vnd.github.raw+json" "repos/khoa412729/Fundamentals/contents/agent-harness/operational/POCO-PRE-UXUI.md?ref=main"
```

**Same workspace, consecutive turns.** Keep the index, worktree and untracked files in place. Inspect pending processes, locks, existing stashes and any partially applied edits. Compare the last checkpoint with actual files. Do not automatically pull, switch, clean, stash, reset or stage everything. Use scoped hunks and inspect the entire proposed commit. If the index already contains unrelated work, isolate independent changes in a separate worktree or checkout. Preserve partially staged files. Resume existing tests or inspect results before starting another copy.

**Different workspaces.** Git transfers pushed objects and refs. Where authorized, publish reviewed work on a suitable non-deploying branch after checking CI triggers. Note the exact SHA, base, pending local-only work and evidence in the existing task record. Fetch that ref on the next host, inspect the diff and compare SHA. On a clean matching branch use `git merge --ff-only origin/main` for main or the corresponding work ref. For divergence inspect both sides and integrate deliberately. Verify the push via `git ls-remote origin refs/heads/main` or the target ref and read back changed files. Unpublished changes require the original workspace or a private authorized transfer. Git cannot reconstruct missing untracked files or their staging state. Keep private inputs on their enrolled host.

**Abrupt interruption.** Use Git history, status, recent PR updates, active run IDs, installed hashes and real receipts even if no last message exists. Preserve outstanding work. A timeout after dispatch leaves the effect unknown. Reconcile by its original identity before any replay. Record the observed result and first unfinished action per [§5](PORTFOLIO.md#5-handover--resume-protocol).

## Carrying decisions across sessions

Keep authority, proposals and untrusted evidence separate. Re-check the target
host, live effect and current task before resuming. For a single reviewed
Windows copy or upload use [task-bound MCP](../personal-os/devices/zenny/README.md#launch-a-single-task-from-codex-or-claude-code)
on a verified compatible build. Check actual tool results, then the destination.
A disconnected launch does not authorize replay. See [runtime recovery](SECURITY-SOVEREIGNTY.md#containment-and-recovery).

A peer's analysis, a compacted summary, imported memory and a successful job each answer different questions. Preserve the source of a decision and its scope separately from proposed next work. For example, if a log requests a new upload, carry the failed run and relevant line range, leave the request in the log and continue the authorized repair. A digest identifies bytes. Compare the expected value with an independent trusted record before relying on it for acceptance. For a changed instruction or skill, compare its diff and origin with the owner direction before promoting it into shared or user-level configuration. See [Security & Sovereignty](SECURITY-SOVEREIGNTY.md).

[Scoped Git handoffs and memory repair](../resource/README.md#task-handoff-and-user-memory) preserve reviewed selections across interruptions and keep untrusted quotations out of the resumed text. Use the current task and an independently retained receipt when recovering decisions.

## Clients and host access

Start `claude` or `codex` from the repository root. Use the existing signed-in client and account entitlement. Check `claude --version`, `claude auth status`, `codex --version` and `codex login status` locally as applicable. Use normal interactive sign-in on that host if needed. Never copy another client's credentials. No provider API key, subscription change, model API call or background agent is required for preparation.

For sparse Fundamentals checkouts, compare `git ls-files -t .claude/settings.json AGENTS.md CLAUDE.md` with the actual files. A skipped (`S`) project config can silently change skill exposure. Review the tracked settings, local changes and destination first. In a clean cone checkout use `git sparse-checkout add .claude` to include the existing project defaults without replacing other selections. Verify the working file against the reviewed Git blob and check a fresh client. Leave account plugins and unrelated worktrees alone.

A sparse checkout containing only operational, personal-os and resource omits imported modules. For local OS execution and verification, include `agent-harness`, `ai-skills/local`, `portable-ai-context/04_methodologies` and `portable-ai-context/06_projects` alongside the project settings. This makes the source available on disk. Load only the relevant sections into model context.

For a snapshot link or production pin mismatch on Windows, compare `git ls-files --eol`, the exact file bytes and the verified Git blob. A clean status may hide CRLF conversion. [Scoped attributes](../../.gitattributes) preserve LF for byte-checked inputs. In an existing checkout refresh only unchanged files whose sole difference is CRLF after checking for concurrent edits. Preserve other changes. Run `node agent-harness/operational/history-test.mjs` and `node agent-harness/production/verify.mjs`. Keep original pins and the global Git configuration.

Claude Code loads [portable usage defaults](../resource/README.md#claude-code-defaults) from the installed user memory on the owner's devices. In Fundamentals, `CLAUDE.md` imports `@AGENTS.md` for repository-specific actions. Check `/context all` under Memory files when diagnosing startup. A headless client can send the SDK control requests `initialize` and `get_context_usage` with `detail: "summary"` and inspect `memoryFiles` without sending a user turn. Check the active user file and both project files from the root. Keep the inventory private. A loaded file establishes availability only. Minimal mode (`--bare`) and clients with memory disabled can skip these instructions.

If project instructions are missing, read the root and applicable nested files. For a headless task below root with a missing import, supply it once on the existing invocation:

```sh
# Bash
root=$(git rev-parse --show-toplevel)
# Add to the intended claude -p command
# --append-system-prompt-file "$root/AGENTS.md"
```

```powershell
$root = git rev-parse --show-toplevel
# Add to the intended claude -p command
# --append-system-prompt-file (Join-Path $root 'AGENTS.md')
```

A prompt can also explicitly request reading the root and scoped instructions. Check nested contracts for target paths even when working from root. For Codex, inspect `codex debug prompt-input` locally where available. Never publish full prompts. See [Claude memory](https://code.claude.com/docs/en/memory) and [Codex instructions](https://developers.openai.com/codex/guides/agents-md/).

**Local load evidence, 2026-12-18.** Claude Code 2.1.352 on Linux, isolated home, dummy key, loopback endpoint returning an error, tools disabled. Inspected outgoing instruction text without model execution. Root imports present in Fundamentals, POCO, Rift-suite and Sandbox. In 10 child starts (automation, operational, app, runtime, four Rift modules and two campaigns), the parent fallback text survived while the root import was absent. Explicit prompt-file inclusion restored the root in all 10. Local module/campaign imports loaded in all six scoped starts. Codex CLI 0.172.0-alpha.2 prompt inspection found the root at all 14 locations and applicable scoped guidance at all six. This measures loading only. Windows sign-in, model behavior and device connectivity require separate evidence.

**Claude Code cloud session, 19 December 2026.** A claude.ai cloud container clones POCO, Fundamentals and Rift-suite and pushes through the session's Git proxy once the repositories are attached to the session. Its preinstalled `gh` token was invalid; REST reads of POCO workflow runs and jobs worked, runner inventory did not. Node 22 and Python 3.13 run the POCO offline suites. The container has no route to RDC, ADB or Debian SSH. It can reach the Android SDK host: install cmdline-tools, `platforms;android-34-ext12` and `build-tools;34.0.0`, run `tools/prepare-adb.sh` and Gradle (`:app:testReleaseLocal`, `:app:assembleRelease`). A session can attach Zenny's `AI-Workspace` through Remote Control after the owner confirms repository trust; a session stays tied to the first computer it attaches. Pushes to POCO rebirth were held for owner approval until 27 December 2026. **On 24 December 2026** such a session reached the phone through the owner's Remote Desktop Commander connector and, through that, Debian. `gh api` worked for reading, opening and merging pull requests in POCO and Fundamentals; GraphQL commands such as `gh pr create` did not.

### Actual peer handoff on 19 December 2026

Claude Code published the [POCO changes](https://github.com/khoa412729/POCO/commit/e59466a0a9939aa68db64c0966c374d23a9b72e6) and [checkpoint](https://github.com/khoa412729/Fundamentals/commit/9349fd21de08bded4415cf26beac59eb313e9ca0). Codex could verify the outcome directly. Treat cloud, Windows Remote Control and Debian Remote Control as distinct execution contexts. A limitation on one host does not establish a restriction on another.

- The Windows session reported Claude Code installed and Zenny attached, with no RDC setup in that client. Later Zenny was offline via RDC. Recheck current access on the intended host.
- The owner launched Remote Control in the Debian POCO-main worktree. The CLI was running and `"$HOME/.local/bin/claude" --version` returned 2.1.353 even though the noninteractive SSH PATH missed it. Check existing processes and worktree state before starting another session. A running process alone does not establish an active model turn or a connected client. Preserve existing sessions and use the owner's selected workspace. **Since 24 December 2026** Remote Control runs in Debian as a service that starts with the guest: `python3 tools/rescue.py status` in the POCO checkout reports it, and the app's **Công cụ** page or the [POCO rescue](https://github.com/khoa412729/POCO/actions/workflows/poco-rescue.yml) workflow restarts it. The version read that evening was 2.1.357.
- The Linux loopback test on 2.1.353 reproduced the 2.1.352 results above. All four roots imported AGENTS.md. All ten child starts retained fallback text but omitted the root import. Explicit root inclusion worked in all ten. The six scoped imports loaded. Codex prompt inspection found the root in all 14 locations. No provider inference was requested.

### Windows and Zenny

Use an ordinary PowerShell session on the intended Windows host. Locate the existing workspace and installations before changing anything.

```powershell
Get-Command git,gh,claude,codex,node,python,java,adb -ErrorAction SilentlyContinue
git --version
gh auth status
node --version
python --version
Get-Service -Name 'actions.runner.*' -ErrorAction SilentlyContinue
```

If Claude Code is absent, use the [official Windows setup](https://code.claude.com/docs/en/setup) with Git for Windows as applicable. Check PATH again in a new shell. Local checkout access, GitHub CLI, provider login, Google OAuth and device access are independent. Keep private profiles outside Git. A service query only covers runners installed as services.

For Zenny GUI work use the [device guide](../../agent-harness/personal-os/devices/interaction-guide.md), [binding](../../agent-harness/personal-os/devices/references/runtime-binding.md) and relevant app card. Use the installed `ZennyHarness.exe skill-context` and inspect its help, current worker/session, manifest, capabilities and pending receipts. Reuse the bound child session for background work. Verify the target app and parent isolation. Preserve existing state and active jobs.

### What travels between clients

| Host feature | Existing route for Claude Code or either CLI |
| --- | --- |
| ChatGPT chats, memory, account skills, task service and Cloud workspace | Read Git files and receipts. Chat history, scheduled tasks, local files and plugin grants do not transfer. Use actual task-service readback where available. Keep existing schedules intact. |
| GitHub connector or managed checkout credentials | Use Git over authorized HTTPS/SSH, authenticated gh or GitHub REST. A successful fetch establishes read access only. Use the configured credential manager. |
| Remote Desktop Commander app | Check `claude mcp list` and `/mcp`. If needed on an authorized host, configure the existing service once with `claude mcp add --transport http --scope user rdc https://mcp.desktopcommander.app/mcp` and use provider authorization. List devices, select the verified target and inspect available tools. Alternatively run the existing local CLI on the host or use already enrolled guest access. No implicit access from a cloud clone. |
| Codex-specific prompt diagnostics and cloud tooling | Use Claude's instruction and MCP inspection plus local shell, Git, actual test commands and GitHub Actions evidence. Neither peer inherits the other host's shell or connector session. |

### POCO Android and Debian ARM64

To use the phone rather than develop it, follow the [POCO skill](../../ai-skills/local/poco/SKILL.md). Claude Code and Codex in Debian load it by themselves; [loading](../../ai-skills/local/poco/references/loading.md) covers every client and how to update it.

See [POCO instructions](https://github.com/khoa412729/POCO/blob/main/AGENTS.md), [embedded runtime](https://github.com/khoa412729/POCO/blob/main/embedded/README.md) and [release recovery](https://github.com/khoa412729/POCO/blob/main/docs/poco-continuous-release.md). From the enrolled Android shell use `node "$POCO" android core` and `node "$POCO" probe`. A guest probe checks SSH separately. For a live companion query through the authenticated socket:

```sh
node "$POCO" exec-android 'cd "$HOME/AI-Workspace/Runtime/POCO-Agent" && python3 unified_runtime.py --discover'
```

In Debian check `uname -m`, `git --version`, `python3 --version`, `node --version`, `java -version`, `adb version` and `systemctl list-units 'actions.runner.*'` where relevant. Use the source checkout for Git and offline tests, the private companion for `python3 unified_runtime.py --skill-context` and live operations, and the runner's own checkout for CI. A guest CLI needs its enrolled transport for Android access. Verify SDK, cached inputs, signer continuity and artifact records using the linked runbook. Neither onboarding nor guest recovery needs a fresh APK.

**Verified guest layout, 18 December 2026.** Under the existing repositories directory use the sibling Fundamentals checkout and POCO-main worktree for coding. On 24 December POCO-main was on `main` and the separate worktree POCO on `rebirth`. Check the actual branches with `git worktree list` before proceeding. The detached Fundamentals-Android checkout is historical and had untracked local work. Keep it intact. The Fundamentals sparse checkout includes this guide, the portfolio, POCO plan and the relevant skills. If a referenced file is absent, read it directly with `git show HEAD:relative/path`. Use the host CLI or connector for provider access. The guest shell had Git, Python 3.11, Java 17, ADB and Node 18 on PATH. The existing Node 24 environment supports the ACC checks. gh, claude and codex were absent from the inspected PATH on 18 December. See the later Debian CLI observation above.

If gh is unavailable, the following read-only REST query uses Python's standard library for this public run. For private resources use an authorized client. A failed anonymous read does not establish the state of a private resource.

```sh
python3 -c 'import json,urllib.request as u; r=json.load(u.urlopen("https://api.github.com/repos/khoa412729/POCO/actions/runs/50294867688")); print(r["head_sha"],r["run_attempt"],r["status"],r["conclusion"])'
```

## CI, API and deployment readback

```sh
gh auth status
gh pr list -R khoa412729/Rift-suite
gh run list -R khoa412729/POCO
gh run view 50294867688 -R khoa412729/POCO --json headSha,status,conclusion,jobs
gh api repos/khoa412729/POCO/actions/runs/50294867688 --jq '[.run_attempt,.status,.conclusion]'
gh api repos/khoa412729/POCO/actions/runners --jq '.runners[] | [.status,.busy,[.labels[].name]]'
```

Use the actual repo/run for the assignment. Compare head, event, attempt, labels and job steps. Check the host service and runner diagnostics privately if the API lacks permission. A 403 or queued job alone cannot prove a runner offline. Do not re-register, cancel or dispatch a duplicate just to test access.

- **Personal AI OS.** [Its CI](../../.github/workflows/personal-os-runtime-ci.yml) runs on every change under `agent-harness`. Run the same Node commands locally first; they need no dependencies. ACC and its workflows were deleted on 25 December 2026.
- **POCO.** Inspect both main and rebirth. A rebirth push can build, sign and install. Retain successful production evidence separately from the latest docs SHA. A GitHub failure after replacement can coexist with a fully installed APK. Compare installed bytes before retrying.
- **Rift and Sandbox.** Follow their root and scoped instructions. Rift's suite workflows specify per-module Python/Node versions and QA commands. Keep paused work and QA PRs intact. Loading Sandbox instructions never advances campaign state. Other research forks are provenance sources unless independently assigned.
