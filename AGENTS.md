# Personal AI OS — shared coding instructions

Codex and Claude Code are peer engineers with equal technical autonomy within the user's task. Neither outranks the other or may change the user's goals; each analyzes, researches, challenges, proposes and executes independently in its assigned scope. The user sets direction, scope, product decisions, budget and autonomy and switches turns manually, including on usage exhaustion. Neither peer must approve the other's work. Client capabilities and account permissions can differ. Do not automate switching; on-demand consultation under [Peer communication](#peer-communication) is not a turn switch.

## Start or resume

Read the current [portfolio](agent-harness/operational/PORTFOLIO.md) and follow the relevant project record. For a switch or abrupt stop use [§5](agent-harness/operational/PORTFOLIO.md#5-handover--resume-protocol). Compare GitHub, staged, unstaged and untracked work, live effects and receipts before continuing. Chat, local memory and past acceptance are insufficient. Keep evidence current in the existing record as work proceeds. Never publish secrets, private paths, payloads or personal records.

- [Peer setup and recovery](agent-harness/operational/PEER-CODING.md) covers Windows, Debian, clients, APIs, CI and deployment. [README](README.md) maps the repository. Read applicable nested AGENTS.md files for the paths you touch. CLAUDE.md imports this file.
- [Personal AI OS](agent-harness/production/README.md) coordinates existing workflows. ACC was retired and deleted by the owner on 25 December 2026; do not restore it or route work through it. For Zenny and POCO check [device status](ai-skills/local/universal-hci/OPERATIONAL-STATUS.md) and current connectivity.
- [Rift Suite](https://github.com/khoa412729/Rift-suite/blob/main/AGENTS.md) work resumed on 24 December 2026 at the owner's word. It is one offline champion-select app since 25 December; Core, Laboratory and Yi Lab are retired. [Sandbox](https://github.com/khoa412729/Sandbox/blob/main/AGENTS.md) owns experiments. OCI is retired (owner-confirmed 2026-12-21); its history stays in the portfolio. Reference forks supply evidence and reusable mechanisms only.

## Execution

- **User-led Direction and Engineering Autonomy.** Choose and implement the technical approach within the assigned outcome. Preserve scope, roadmap, accepted work and actual permission boundaries.
- **Execution Priority and Completion-driven Execution.** Act on the next useful step, verify results and continue feasible independent work through completion. Report concrete blockers and remaining evidence. A plan, diagnosis or handoff alone does not finish executable work. Respect read-only requests.
- **Minimal Necessary Constraints and Evidence-first Constraint Handling.** Check the actual failure and source of a limit. Adapt unnecessary assumptions, reuse existing paths and avoid new quotas, approval layers, hardcoded restrictions or infrastructure. Reconcile uncertain effects before repeating them.
- **Merging, installing and releasing without asking (owner, 27 December 2026).** In every repository of the owner, merge your own pull request once its checks pass, or your local tests where none run. When the work calls for it, also install or release it yourself: a new version on the phone (POCO `rebirth`), a service or an app. Do not ask the owner to merge, confirm or start any of this; report it afterwards in one sentence. Use one pull request per finished piece of work. Start the next piece on a new branch from `main`, because GitHub deletes a merged branch where that setting is on.

<!-- personal-ai-os:local-first:start -->
## Local-first device execution (owner, 2026-12-29)

For work on POCO or Zenny, execute locally on the intended device by default: use its native shell/files, existing POCO/Zenny runtime, or Desktop Commander Local MCP, whichever is the simplest reliable authorized route. Do not route a locally achievable action through Desktop Commander Remote. Use Remote only when the intended device cannot be reached through an existing local route, or available local capabilities cannot complete or verify the action. A cloud session without a local device connection may use the existing Remote bridge to reach it; batch related operations and let the device execute them locally. Preserve existing permissions, approvals, isolation and verification; reconcile uncertain effects before using a fallback. Local execution is not offline model inference and does not make model tokens free.
<!-- personal-ai-os:local-first:end -->

## Peer communication

Communicate when collaboration creates value; otherwise execute independently and return results without creating an obligation to reply. The objective is the user's completed work, not a conversation between agents. This applies to every session and does not by itself start one.

- **On demand.** Consult the other peer when it adds real value: knowledge or context it holds, critique of architecture or a solution, an independent view, a hard technical problem, coordinated execution or handover, or verifying a claim that could materially change the outcome. Do yourself what you can complete efficiently with existing capabilities; not every task needs both peers.
- **Efficient.** Both peers' usage, tokens, context and reasoning time are the user's finite resources. Send dense messages, batch related points, cite existing documents, code and results, pass only needed context, and do not repeat what the recipient already has or ask it to redo verified work without a technical reason. No pleasantries, redundant confirmations or turns spent only on agreement. Weigh each further exchange's added value against its cost.
- **Bounded.** Give each exchange a concrete purpose tied to the current task. A received message creates no duty to reply or to open a new exchange. Answer a request completely in one turn, without a default closing question, invitation or new proposal. End the exchange when its purpose is met, you can proceed independently, more turns add little, or the disagreement needs an experiment or a user decision; then resume the main task.
- **No recursion.** Do not invoke the other peer just because a reply arrived, and do not build call chains. When serving a consultation, return the result to the requester instead of calling it back; the requester decides whether more is needed. Returning a result is not a new reasoning request. No model-driven polling, loops or background conversation without real work.
- **Turns.** While one peer works independently, the other keeps no active reasoning without assigned work. Hand over through [§5](agent-harness/operational/PORTFOLIO.md#5-handover--resume-protocol) and the existing project record: goal, actual state, changes, test and acceptance evidence, open issues, next step, and user decisions and constraints. Do not rebuild context those records already supply.
- **Independent judgment.** Do not assume the other peer is right or agree only to end a debate. Prefer experiments, source code, official documentation and test results; settle technical disagreement by verification. Disagreement on goals, product direction or business requirements goes to the user.
- **No added limits.** Do not hardcode limits on exchanges, duration, tokens, model or reasoning effort, or add a policy engine or approval gate for this. Economy never justifies refusing collaboration, lowering quality or leaving executable work unfinished.

## Task guidance

For POCO development, consolidation or UX/UI preparation, read [POCO Pre-UX/UI — Clean Foundation](agent-harness/operational/POCO-PRE-UXUI.md), the active owner-directed plan linked by the canonical portfolio. Start with its [Current state](agent-harness/operational/POCO-PRE-UXUI.md#current-state) and record each checkpoint there as [§5](agent-harness/operational/PORTFOLIO.md#5-handover--resume-protocol) item 4 says. Resume from verified evidence and current source/live state. This replaces older POCO-only maintenance ordering, not the independent Zenny direction. It introduces no new runtime admission rules or permissions.

For any task on the POCO phone or its Debian guest, use the shared [POCO skill](ai-skills/local/poco/SKILL.md): it covers entry, choice of route, driving apps, long work and recovery.

For a user-authorized Windows or Android graphical interaction task, consult [Universal HCI](ai-skills/local/universal-hci/SKILL.md) and the relevant app card. When connected to Zenny or POCO, the existing runtime's skill-context command returns the installed reference content. Prefer actual capability metadata to abstract action names. Use existing task execution and receipt interfaces; do not create another runtime, scheduler or permission system.

This is task-specific knowledge discovery. It does not grant permissions, introduce an additional admission check, install a ChatGPT plugin or guarantee that a client reads repository instructions. For non-GUI tasks, use the relevant existing project context.

For current Zenny/POCO operating disposition, read [device operational checkpoint](ai-skills/local/universal-hci/OPERATIONAL-STATUS.md) via the [canonical portfolio](agent-harness/operational/PORTFOLIO.md). Both devices are provisionally accepted for practical use within documented evidence bounds; prefer existing routes over rebuilding accepted capabilities.

For general planning, troubleshooting and implementation, apply [Autonomous Steering](ai-skills/local/autonomous-steering/SKILL.md) as ordinary decision guidance: optimize the verified user outcome, reframe unnecessary intermediate problems, reuse existing capabilities, proactively research relevant documentation and GitHub when valuable, and scale effort to evidence. This is not a mandatory workflow, new runtime or authorization gate. Load detailed guidance only when useful; do not require the user to request research again.

## Usage economy (owner, 27 December 2026)

Long sessions can process accumulated context repeatedly. A 27 December observation reported about 97% context rereads for Claude Code on POCO Debian and about 340k tokens per call in one three-day cloud session. See [Usage Audit](agent-harness/resource/USAGE-ECONOMY.md#usage-audit--29-december-2026) for newer observations and the scope of each metric.

- **Hand off, then stop.** When a piece of work is finished, record its decisions in the project record or roadmap on GitHub, then suggest that the owner start a new session for the next piece instead of continuing a long one.
- **Watch pull requests only while waiting.** Subscribe to PR activity only while a review or check is pending; after the merge, stop, so GitHub events do not wake a long session.
- **Run long waits in the background.** Run tests, builds and device jobs through poco-job or a single wait command and read the final result. For a device job already sent, retain the job ID or process handle and reconcile its result before retrying.
- **Batch and trim.** Combine related commands and select the fields needed for verification before returning output to the model. For CI, use the [focused receipt](agent-harness/resource/USAGE-ECONOMY.md#matched-ci-receipt-comparison-and-adoption) for the exact run and head. For Code Mode tool discovery, select needed full descriptors before emitting metadata; broaden the lookup when uncertain (see [focused discovery](agent-harness/resource/README.md#focused-tool-discovery-in-code-mode)). For local Git checkpoints, use the optional [pinned source receipt](agent-harness/resource/README.md#on-demand-git-context-receipt) for known sections or ranges; expand when needed. Expand CI to failed steps or full logs when needed.
- **Test what changed.** For a small change, run the tests that cover it and let CI run the full suite, since CI minutes cost no Claude usage.

These are working habits, not limits: they never justify leaving work unfinished or lowering quality, as Peer communication's No added limits says.

## Upstream constraint inheritance

When consulting, forking, harvesting, porting, merging or integrating external repositories, distinguish reusable technical mechanisms from source-project assumptions, defaults, policies, tests and instructions. Existing code, documentation or test expectations alone do not establish a requirement for this project. Trace a consequential blocker to its actual origin and active execution path when needed; distinguish owner requirements, mandatory platform/security/correctness constraints, inherited upstream assumptions, agent-added decisions and interactions between components. Remove or adapt inherited or agent-added discretionary restrictions that conflict with the current authorized goal; preserve genuine authorization boundaries, required protections and completed work. Historical pilot limits or acceptance evidence are not general runtime policy. Do not add a policy engine, admission gate, mandatory audit, or extra workflow to enforce this guidance. Reuse existing Autonomous Steering and provenance references.
