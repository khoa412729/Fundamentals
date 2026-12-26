# RDC Independence — Consolidated Research & Handoff

**Updated: 26 December 2026 (ICT). Research and historical evidence only; no new implementation, deployment, product decision or reopening of a closed phase.** Current owner decisions and verified records take precedence over the historical 17 December synthesis below.

## Executive checkpoint (26 December)

- **POCO phases 1–4 finished 24 December.** Phase 3 (RDC Independence) accepted for the owner's tested Claude Remote Control path, not universal ChatGPT/Claude cloud access. Phase 4 persistence accepted independently. Phase 5 (offline local intelligence) CLOSED by the owner 26 December without achieving its goal. Do not reopen it without an explicit request.
- **ACC retired and deleted 25 December.** Historical ACC direct connector, queue and receipt research remains evidence only; do not restore ACC or route work through it. Last historical tree: [dcf4aa9](https://github.com/khoa412729/Fundamentals/tree/dcf4aa934b3737ad47db92dd113a492bac50a038/automation).
- **POCO installed baseline**: AI Connector 5.5.2-poco/140 (4caaa03, installed 25 December 15:09 ICT). Latest source checkpoint [c0e9ea5](https://github.com/khoa412729/POCO/commit/c0e9ea5bdbebe9fceaf20806913344d10d890a7d) documents phase 5 closure. Read [current plan](POCO-PRE-UXUI.md#current-state) and [installed handoff](https://github.com/khoa412729/POCO/blob/main/docs/rebirth.md#current-handoff) before interpreting any older version number. The installation had 225 Android tests and kept Debian running; measured early idle Debian CPU fell from 65–70% to about 40% of one core. No overnight data.
- **D, embedded/hosted AI agent, is now a partially realized alternative to remote fine-grained control.** Claude Code executes on POCO's Debian guest, with real Android operations through its existing paired ADB/native runtime route. Codex Remote Control also runs in the guest, but ChatGPT-side paired operation after a guest restart has not been verified. Native Codex packaged in AI Connector is still research, not installed/accepted. Remote local execution is NOT offline inference.
- Keep RDC as a working independent access path from the guest services, notably when Debian is stopped or Wireless debugging is unavailable. No cloud backend, personal MCP service, native APK port or new router is selected here. No VPS hunt. ChatGPT remains the owner's primary conversation/intelligence surface; Claude and Codex are peers, with manual turn switching.

## 10. Four research paths, aligned by responsibility

The letters below are the owner's **A–D research taxonomy**, not the different A–D options used in POCO's dated Phase 3 survey. The latter selected Claude Remote Control plus rescue workflow, which belong here mainly to D plus existing B infrastructure.

| Path | What changes | Present evidence | What it does not establish |
| --- | --- | --- | --- |
| A — RDC-compatible backend | Alternative backend/service for a compatible remote client | RDC client source, Supabase Realtime and MQTT, auth/reconnect/heartbeat; historical source inspection | No independently operating compatible server, entitlement or supported ChatGPT client configuration proven. A client fork is not the provider backend. |
| B — Self-host transport/infrastructure | Peer connectivity, job/receipt transport and artifact return on existing devices/services | POCO self-hosted runner; direct authenticated local Android capability; GitHub rescue; durable Debian jobs. Private network/relay candidates remain research | A runner/workflow is not arbitrary interactive ChatGPT GUI control. No new general public relay proven or required. |
| C — Personal MCP | Supported model-facing discovery and invocation of existing capabilities; can use A/B or local stdio/loopback | Existing personal skills reference RDC; earlier Local MCP, WebMCP and Site-hosted MCP research. CLI MCP interfaces exist | Personal ChatGPT Plus web/mobile invocation of our own remote MCP and outbound device reachability not accepted. Host entitlement/permissions and remote transport are separate. |
| D — Embedded AI Agent | Place the agent process, planning loop, tool execution and local work state on the target host | Debian Codex 0.179.0 authentication and app-server handshake on 19 Dec; Claude Remote Control genuine owner E2E on 24 Dec; installed Codex service by 26 Dec | Native Android APK Codex still unproven; remote inference remains dependent on provider, network, account and quotas; cloud chat does not automatically attach to the device. |

### Independence matrix (qualitative, no fabricated scores)
| Layer | A | B | C | D |
| --- | --- | --- | --- | --- |
| RDC transport | Potential backend independence if supported client can connect | Alternative authenticated communication; existing fixed workflow verified | Potential independence when connected through a supported transport | Verified Claude route independent of RDC; Codex equivalent pending owner-side E2E; native local entry may need no device transport |
| Execution | Reuse POCO/Zenny | Reuse native and guest operations | Expose the same operations | Execute on target; existing Debian and POCO native operations; APK-native Codex pending |
| Orchestration | Remote calls remain remote | Existing persistent job/receipt mechanisms; GitHub for scoped builds/rescue | Tool interface only; no inherent persistence guarantee | Agent-native thread/turn flow plus existing durable jobs/checkpoints; no automatic autonomous restart or peer switching implied |
| Inference | No change | No change | No change | Codex/Claude agent process local, model generally cloud; offline local inference is a separate closed research track |

Distinguish **local agent**, **local tools**, **local model**, **remote user surface**, and **provider entitlement**. The D route changes where the reasoning agent client and execution loop live, not necessarily where neural inference runs. Reaching a target from inside Debian may need no RDC calls but may still require Wireless debugging; loss of Wi-Fi switches off that Android bridge. Native Android execution could remove this guest-side bridge for capabilities available to its own UID/authorized POCO services, not Android permission boundaries.

### Complementarity, convergence, duplication
- A and B overlap on connectivity, session lifecycle, authentication, reconnection and result delivery. A is justified by compatible-client needs; B can use ordinary supported HTTPS/SSH/private peers or existing GitHub runner, without cloning RDC's entire provider. Do not treat either as necessary for local agent work.
- C and D compose naturally: a local Codex or Claude process invokes the existing device capability catalog through its CLI or supported MCP interface. MCP may be a local stdio adapter if needed, not necessarily a new server or public endpoint. A supported remote MCP can also let a remote AI call the same capabilities. No independent implementation of the same device tools for each AI.
- D can reduce per-action network round trips through local plans and already-persistent jobs. It does not replace RDC's guest-independent route, physical Android UI service, native permissions or remote user interface. Remote Control uses the provider's network; it is not self-hosted inference. Do not confuse ChatGPT/Codex Remote Control with general ChatGPT connector access.
- GitHub rescue is already a small scoped recovery path, and GitHub Actions is build/test/artifact infrastructure. Keep their proven uses; no generalized broker or command queue on public logs. ACC's retirement removes it from the candidate live architecture altogether, not a reason to invent ACC v2.
- Do not reproduce Codex/Claude's conversation engine, their SDKs, POCO's capability catalog, receipt journal, or job lifecycle in a new AI router. If a specific interface gap is demonstrated later, adapt the closest existing boundary. A shared capability interface may serve multiple clients without sharing their account credentials or forcing migration of their histories.

## 11. D — Embedded Codex technical handoff

### Evidence ladder

| Claim | Classification | Evidence and boundary |
| --- | --- | --- |
| POCO executes Codex CLI 0.179.0 in Debian AVF | Device-observed, 19 Dec | Library research **POCO-Codex-Native-Android-Research.md**: ARM64 Debian, genuine ChatGPT login status, isolated stdio App Server initialize/initialized successful. No model turn during that probe, no native Android binary found. |
| POCO's Android app already embeds native Bionic Node, shell and RDC | Device/source-observed | 19 Dec native Node v24.23.0 identified as Android/arm64 in APK native library location. Existing app packaging and runtime are the analogy; this does not prove a Codex port. |
| Termux compatibility, same-version Codex 0.179.0 | Maintainer/upstream implementation; previous study checked source/release/CI | Wallentx Android build, CLI smoke and App Server daemon lifecycle reported PASS in prior research. Not a test inside POCO app UID. |
| Codex 0.180.0 Android maintained as of 26 Dec | Fresh upstream artifact + CI readback | [OpenAI release 0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0) and [Wallentx 0.180.0 Android release](https://github.com/wallentx/codex-termux/releases/tag/rust-v0.180.0-termux) published 23 Dec. [PR 723](https://github.com/wallentx/codex-termux/pull/723) merged; [CI 51238295517](https://github.com/wallentx/codex-termux/actions/runs/51238295517) successful including aarch64 Android build, ELF normalization, and Termux artifact smoke job. Release archive 189,951,771 bytes; publisher SHA-256 4053eaf5197a9b53414cabaee72c37fd5d71d99820c92a8e2ce7b8156788c130. Archive not downloaded/independently hashed or executed in this update. |
| Termux build recipe 0.180.0 | Fresh source read | [packages/codex/build.sh](https://github.com/termux/termux-packages/blob/master/packages/codex/build.sh) specifies git/libc++/openssl, recommends rg, produces CLI and adjacent code-mode-host; Rust/V8 Android adaptation, newer Rust file locking, patching and reduced build memory. Recipe not a native POCO acceptance. |
| Standalone native Codex APK viable in another project | Third-party implementation/release representation | [Yhoanes/codex-android](https://github.com/Yhoanes/codex-android), [releases](https://github.com/Yhoanes/codex-android/releases): community APK with Codex, Bionic userspace, Node, MCP and web UI. Not installed or reproduced in POCO. Non-commercial/mandatory attribution terms and target SDK/install/execution differences require review; do not import indiscriminately. No need to copy UI or entire Linux userspace. |
| Agent running in existing guest controls phone without RDC | Device-observed E2E, 24 Dec | Owner used Claude app, RDC off, correctly read launcher, captured Settings on secondary display and restored RDC. [Phase 3 result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result). |
| Codex Remote Control in guest | Installed service, not full E2E | [Embedded guide](https://github.com/khoa412729/POCO/blob/main/embedded/README.md#codex-remote-control), [current state](POCO-PRE-UXUI.md#current-state). Existing service uses outbound HTTPS; feature experimental. ChatGPT-side reconnect/paired Android task after Debian restart remains unverified. |
| Native APK Codex, actual model turn and Android action | Hypothesis, unverified | No POCO native build, runtime auth, model request, Android action or release in the 19 Dec native-embedding study or this update. No proof remote-control host support in native app UID. |

The latest releases are upstream observations, not an instruction to upgrade the installed 0.179.0 baseline. The 0.180.0 release also documents progress for long-running MCP tasks, a useful integration fact but not a substitute for POCO's durable job receipts.

### Existing agent interfaces and useful implementation boundaries
- **Debian-first already works:** CLI/PTY, headless `codex exec --json`, App Server (stdio JSON-RPC, initialize/initialized, thread/start or resume, turn/start/interrupt and streamed events), remote-control service. Claude Code counterpart supports interactive/headless CLI, structured output, MCP and Remote Control. Each should use its documented interface and supported authentication. Account/provider usage is not unlimited. No model keys, tokens or provider credentials transferred between guest and app.
- **POCO Android native alternative (not implemented):** reuse APK-installed native-library packaging (Bionic Node precedent), existing process supervision/foreground service, existing PTY/stdio where applicable, a private state directory with separate Codex configuration/session state, adjacent helper resolution and actual dependent native library closure. Investigate upstream/Termux patches for ABI, linker, syscalls, Unix sockets, TLS, V8 and sandbox compatibility. Android 10+ W^X/SELinux and app UID constraints are mandatory; do not lower target SDK, circumvent executable restrictions, assume Termux prefix is portable, or equate app sandbox with workspace sandbox. Check 4/16 KB page compatibility. Prefer source/known-provenance binary and upstream licensing.
- **Debian remains useful** for a full GNU/Linux toolchain, development tools/builds, Git and existing runners. Native embedded client might remove AVF dependence for some device tasks, not every Linux workload. Do not duplicate Node, git/toolchains, shell, libraries, MCP registry, UI or runtime by default.
- **Use existing runtime:** `poco_connect.py --run` creates the private per-command route to Android over the existing paired ADB connection; use actual current CLI/catalog discovery and native job support. Native Android and Debian have distinct privileges and contexts. A guest-to-native adapter or local MCP facade is only a candidate when the existing callable surface doesn't suffice.
- **Persistence already implemented:** `poco-job` and Android native job journal. Phase 4 proven 45-minute job, 2,700 ordered lines, true exit 7, one execution; real network change plus two forced connection resets; reconnect within 3s each. Interrupted guest jobs explicitly report cut, and only sender-authorized repeat jobs replay. Agent thread recovery is separate: same conversation after restart does not prove an unfinished reasoning turn continues. Keep session state with the respective agent, job receipts with current runtime. [Phase 4 evidence](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-4-Persistent-Execution-Survey.md#result).
- **Other current constraints:** Claude remote service recovered the same session after a 12-minute network isolation, in 25 s after availability returned; service used ~290 MB at early observation; actual Wi-Fi return reconnect took 47 s. GitHub rescue answered in 27 s, RDC restart 15 s. Debian-dependent alternatives stop when AVF stops; on mobile data they can retain conversation but Wireless debugging may be unavailable. Native RDC still on Android independently. No direct Android/native app acceptance without Debian is implied. Cloud-session host list remained empty in the Phase 3 study. [Phase 3](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md).

### Inference evidence and owner decision (distinct from Embedded Agent)
The owner CLOSED phase 5 on 26 December, not D research as a whole. Local-model offline tasks 2/2, single-app Settings Nano 6/6, but general multi-app Nano 0/4 long goal, 0/3 short steps. Gemma E4B cloud-simulated multi-app 0/6, exact-tool trial 2/11. One actual GPU run on POCO on 26 Dec measured roughly 5.2 GB by the app and 0.56 GB available (from ~3.4 GB), 2.2/9.3 tokens/s generation, battery 37.8 to 41.6 C, Android killed owner's background apps; agent and VM remained running in that specific trial. Not a general offline assistant. Preserve evidence; do not start new local model trials or install models. Cloud-backed embedded agents avoid resident model weights but their own RAM/thermal/network and provider limits still need measurement. [Local intelligence summary](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md), [on-device Gemma report](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Gemma-4-E4B-Cloud-Trial.md#on-poco-itself-26-december).

## 12. Impact by existing component

| Component | Current role and implication |
| --- | --- |
| POCO/AI Connector | Reuse native device execution and Android-hosted RDC; Debian agent path is operational for Claude. Native Codex APK remains an optional research question, not a reopened product phase. |
| Zenny | Existing Windows child-session runtime and Claude/Codex host-local clients offer analogous D path. [Peer handoff](PEER-CODING.md#actual-peer-handoff-on-19-december-2026) records Windows Claude attachment; [device status](../../ai-skills/local/universal-hci/OPERATIONAL-STATUS.md) reports RDC offline since 21 Dec as read 24 Dec. Do not claim current Zenny E2E or use of GUI without fresh evidence. |
| ACC | Retired/deleted. Keep explicitly historical knowledge only. No service restoration, alternate orchestration mandate, or replacement. |
| Unified Runtime | Existing tool discovery, action plans, device perception, job receipts, recovery; inspect current source/callers before adapting. One execution capability surface across supported clients; no new router solely to coordinate agents. |
| Codex CLI | 19 Dec 0.179.0 Debian proof; working guest Remote Control service but user-side E2E pending. App Server/exec for a future native interface if wanted. Upstream latest 0.180.0 readback, no local upgrade assumed. |
| Claude Code | Verified guest-hosted remote agent. Preserve provider-specific login/session/project instructions. Same shared runtime where supported; no assumption that native Android Claude is available or follows the Codex NDK port. |
| ChatGPT | Primary communication surface per owner. Codex Remote Control is a specific supported product flow, not proof of independent general ChatGPT cloud connectors; Personal MCP eligibility and real invocation still separate. |

## 13. Handoff for Codex / Claude Code (when owner asks)

This handoff does not start work. Read [AGENTS.md](../../AGENTS.md), [portfolio](PORTFOLIO.md), [POCO current](POCO-PRE-UXUI.md#current-state), [peer setup](PEER-CODING.md), latest POCO code/records and the sources above. The 19 December Library report is the native Codex feasibility input, not the authoritative installed state. Agent peers have equal autonomy in assigned work; switching is owner-controlled. Do not run old ACC tasks, reopen phase 5, reset or rollback, change roadmap, deploy APK or start a new provider because of this document.

Open **research questions**, not mandatory gates/next actions:
1. Can the currently existing Codex Remote Control route deliver a benign real Android task from ChatGPT without RDC on the current device, including reconnect? Distinguish user-side availability from service process health.
2. If the owner eventually selects APK-native Codex: can the Android binary and helpers execute inside the proper AI Connector UID, isolated guest unavailable, using existing packaging? Verify process identity, CLI version, stdio handshake, native filesystem/PTY and actual sandbox semantics. Then, if authorized, normal sign-in, a small model turn, existing Android tool and observable outcome, interrupt/resume; compare existing guest route.
3. A/B/C remain open for specific unserved use cases: supported alternative ChatGPT access, transport reliability, device-to-device, and direct personal MCP tool invocation. Recheck official plan eligibility and hosting economics; test small read-only functions first if requested. No provider choice or release timing made here.
4. Evidence would include actual endpoints/surfaces, host UID, job/thread lifecycle, resulting device state, data/latency/memory/energy and incremental costs. Do not use an SDK handshake, build success, version string, model response or broker ACK alone as proof of user-visible completion.

Technical reference URLs: [Codex source](https://github.com/openai/codex); [App Server](https://developers.openai.com/codex/app-server); [CLI reference](https://developers.openai.com/codex/cli/reference); [Claude Remote Control](https://code.claude.com/docs/en/remote-control); [Android execute restrictions](https://developer.android.com/about/versions/10/behavior-changes-10#execute-permission); [Android page sizes](https://developer.android.com/guide/practices/page-sizes); [Wallentx source](https://github.com/wallentx/codex-termux); [Termux package](https://github.com/termux/termux-packages/tree/master/packages/codex); [Yhoanes license](https://github.com/Yhoanes/codex-android/blob/main/LICENSE).

**Verification of this update:** read-only GitHub current documents, upstream source/release/PR/CI job metadata and the 19 December Library report; no new device probes, model turns, downloads, account changes, runtime writes or deployment. Public repo contains sanitized technical evidence only. The earlier seven rounds below are retained for continuity; where they differ, the dated 26 December checkpoint and owner's current decisions win.

---

# Historical annex — seven research rounds, 17 December 2026

**ARCHIVED CONTEXT — NOT AN ACTIVE QUEUE.** All ACC suggestions, scripts, statistics and experiments below are historical. ACC was retired/deleted 25 December. Phase 3/4 were subsequently accepted in their actual scope and phase 5 closed 26 December. Historical technical candidate references require fresh validation if ever selected. Do not execute historical experiments merely because this annex contains them.

Date: 2026-12-17 ICT. Status: research synthesis complete; implementation and independent end-to-end transport acceptance open. Scope: Personal AI OS, POCO, Zenny, ACC, ChatGPT. This is a technical research reference, not a new runtime, scheduler, policy engine, deployment order or permission grant.

## 1. Objective and owner direction

Reduce exclusive reliance on Remote Desktop Commander (RDC), not remove a useful working connector or replace ChatGPT. ChatGPT remains the primary intelligence and conversation surface. Reuse POCO, Zenny, ACC, GitHub and existing account integrations. Aim for zero incremental hosting/API subscription cost; electricity, network, device wear, provider quotas and future price changes still exist. OCI provisioning has been discontinued per owner direction; do not reopen the VPS hunt based on historical portfolio entries. Do not treat proposed architecture, test scope or third-party implementation restrictions as standing product requirements. Preserve mandatory account/OS/security permissions and actual authorization. Alternative communication is for legitimate connectivity/reliability and supported work, not bypassing a denied platform action.

Production ordering remains as documented in [POCO Pre-UX/UI](POCO-PRE-UXUI.md): clean foundation, UX/UI, RDC Independence, Reliability & Persistent Execution, Native Intelligence & Adoption. Research may run in parallel; no production cutover is implied. ACC, named below as one possible route, was deleted by the owner's decision on 25 December 2026.

## 2. Research conclusions (seven rounds)

| Round | Main finding |
| --- | --- |
| I | Separate transport, execution and intelligence. RDC source uses Supabase Realtime and MQTT notifications, authentication, heartbeat, reconnect and recovery; both transports still depend on RDC's service. Forking the client does not reproduce the provider backend. |
| II | Existing ACC and native runtime contracts provide orchestration, state and receipt foundations. Site-hosted MCP, Local MCP, serverless relay and separate artifact transfer are candidate paths, not live integrations. |
| III | Both existing personal plugins are skills with RDC app dependencies, not independent MCP servers. GitHub self-hosted runners and private device-to-device networking can reduce RDC traffic. Batch local plans reduce tool round trips. |
| IV | Live connector read proved independent access to ACC. POCO self-update interrupted its own AVF runner after successful install; readback reconciled the result. Local model inference was demonstrated in a separate research branch. |
| V | Historical ACC Android ticket/receipt and Zenny HMAC HTTP relay code already exist. Rev26 does not make historical grants current; the Zenny hook still checks v1.1.6. Pull-based work acquisition is feasible in principle but needs quota/lifecycle verification. |
| VI | Harvest mature transport principles rather than entire products: separate notification, acquisition, execution and result; persistent receipt; reconnect; hibernating WebSocket; Android lifecycle. |
| VII | The remaining major bottleneck is the ChatGPT-facing tool interface, not a shortage of backend choices. Desktop WebMCP Site Tools and local MCP are promising desktop-only paths; Site-hosted MCP is a personal-account candidate, but mobile invocation and external calls remain unverified. |

## 3. Evidence inventory and limits

| Capability | Evidence | Remaining gap |
| --- | --- | --- |
| Native execution | POCO Android runtime, embedded Node, shell and Debian AVF; Zenny Windows child-session/native interaction accepted in scoped tests | Not every task or lifecycle state tested |
| Persistence | POCO SQLite request fingerprint/receipt; typed and adaptive checkpoints; ACC durable queue | Cross-transport reconciliation and restart tests still needed |
| ACC independent access | Direct Google Sheets connector Health/Ops/Commands read in this research; no RDC tool used | Readback does not prove new device-job dispatch |
| ACC historical Android | Commands rows 129–131: initial ERROR, 2026-12-12 14:48:07 UTC ticket DONE on 1.1.4 rev18; 14:53:07 UTC receipt accepted | Full transport provenance not established; not rev26 live acceptance |
| ACC historical host | Six HOST_RECEIPT_ACCEPTED rows, historical Zalo read-summary scope | Not general remote execution or current authorization |
| GitHub CI | Fundamentals Apps Script CI run 50081633961 success; POCO runner smoke and build/sign/install evidence | Runner type not returned for that Fundamentals job; no new live device dispatch in this study |
| POCO deployment | Installed 5.2.9-poco/128 independently verified after CI 50077684407 lost AVF runner during cleanup; verify-only receipt documented | Continuous self-update with revised lifecycle code not proven |
| POCO intelligence | 15M parameter CPU model 38.875/39.496 tok/s in Debian AVF; FTS5 18 entries/4 sample queries; authenticated interaction-status 129 ms | Not reasoning, NPU/GPU inference, or model-driven GUI acceptance |
| Personal plugins | Account-level readback: personal-ai-os 1.0.0 and universal-hci 1.0.3 both declare existing RDC dependency | No Site-hosted MCP app, no independent transport tested |
| RDC redundancy | Source inspection of remote-channel and MQTT transport | No independent cloud relay or provider outage experiment |
| Device-to-device | Tailscale/private network candidate | No POCO–Zenny live test |

ACC observation from 17 Dec 2026 (timestamp returned by source, not continuous health): v1.1.12, rev26 source blob c4a1046d5f0401f5b8336833922142e939973467; Ops worker 16:14:30 UTC RUN/OK, zero deferred row errors. 167 historical queue entries (153 DONE, 14 ERROR, no pending), 2,417 observed cycles, 23 gaps, 310 exception cycles, 844 archived attempts. Both monitored repositories SUCCESS, daily job COMPLETED, archive READY, exception inbox NONE. DONE may mean a ticket was issued or a workflow reached a terminal disposition; not proof of an external effect. Soak not certified.

Source evidence (public technical references, no credentials/private receipts):
- [ACC current](https://github.com/khoa412729/Fundamentals/blob/dcf4aa934b3737ad47db92dd113a492bac50a038/automation/CURRENT.md), [release](https://github.com/khoa412729/Fundamentals/blob/dcf4aa934b3737ad47db92dd113a492bac50a038/automation/release.json), [worker](https://github.com/khoa412729/Fundamentals/blob/dcf4aa934b3737ad47db92dd113a492bac50a038/automation/apps-script/Code-v1.1.12.gs) and [Android integration history](https://github.com/khoa412729/Fundamentals/blob/dcf4aa934b3737ad47db92dd113a492bac50a038/automation/android-node/v02/integration/README.md).
- [Device acceptance](../../ai-skills/local/universal-hci/OPERATIONAL-STATUS.md), [Zenny CI](https://github.com/khoa412729/Fundamentals/blob/dcf4aa934b3737ad47db92dd113a492bac50a038/automation/zenny-ci/host-runtime/README.md).
- [POCO pre-UX/UI evidence](POCO-PRE-UXUI.md) and its [history archive](archive/POCO-PRE-UXUI-history.md), [POCO source](https://github.com/khoa412729/POCO), [runtime knowledge](https://github.com/khoa412729/POCO/blob/main/runtime/RUNTIME-LEARNED.md), [local intelligence experiment](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-17-POCO-Local-Intelligence-Research.md).
- [POCO CI](https://github.com/khoa412729/POCO/actions/runs/50077684407), [Fundamentals CI](https://github.com/khoa412729/Fundamentals/actions/runs/50081633961).
- [RDC RemoteChannel](https://github.com/khoa412729/DesktopCommanderMCP/blob/main/src/remote-device/remote-channel.ts), [MQTT transport](https://github.com/khoa412729/DesktopCommanderMCP/blob/main/src/remote-device/mqtt/mqtt-transport.ts).

## 4. Existing implementation to reuse or reconcile

ACC rev26: processCommands uses a single existing worker, installed five-minute trigger, Android request/receipt handlers (JOB_ANDROID_HEALTH, ANDROID_HEALTH_RECEIPT), ticket signing, source-bound enrollment and a staged Zenny hook. The Zenny hook's ZX_VERSION is still 1.1.6 and its scope is workspace_verify+knowledge_stats. It is not a general relay and cannot be assumed active on rev26. Do not reactivate closed/expired grants or replay historical effects. Evaluate discretionary version/fixture restrictions against actual intended requirements when implementation is authorized.

POCO: runtime/acc_mobile.py has SQLite receipts and request fingerprint; its historic ACC-mobile-contract.json describes loopback, narrow actions and not-registered state, with stale 5.1.57-nova metadata. runtime/agent_gateway.py, unified_runtime.py, adaptive_runtime.py, goal_runtime and autonomous_runtime are reuse candidates; inspect actual callers before selecting one authoritative interface. Runtime Knowledge records isolated displays, region OCR, ordered navigation, transition recovery, artifact integrity and independent pipelines from champion capture. Do not revive retired champion-specific workflow. Zenny: preserve existing child-session and local execution interface rather than adding a second desktop agent.

## 5. Conceptual architecture (not selected for production)

ChatGPT + existing Personal AI OS / Universal HCI skills
  -> supported tool interfaces (existing RDC; candidate Site-hosted MCP; Desktop local MCP / WebMCP)
  -> existing direct connectors (Google, GitHub) where the task already fits
  -> existing ACC orchestration for eligible durable jobs
  -> POCO / Zenny native capability interfaces and receipts
  -> optional private device-to-device transport or serverless relay only if a concrete gap requires it.

Separate control messages, job state, observation data and large artifacts as appropriate. Keep local work locally executable; no need to send every screen or step through ChatGPT. An authenticated transport does not grant new action permissions. Distinguish acceptance by broker, device receipt, actual execution and verified external outcome. Reconcile uncertain effects rather than replay automatically. Reuse existing persistence and orchestration, not a parallel engine.

Six dimensions: execution (strong foundation), orchestration (direct ACC access verified), persistence (foundation), communication (partial historical evidence), tool interface (unverified independent routes), intelligence (local inference only). No formal maturity score claimed.

## 6. Candidate comparison

| Path | Strength | Boundary |
| --- | --- | --- |
| RDC retained | Existing immediate remote interaction | Shared provider dependency; no fallback for enforced platform denials |
| ACC existing | Already verified direct connector access; durable supported work | Five-minute worker cadence; not live GUI transport |
| GitHub self-hosted runner | Build/test/artifact workflow through outbound HTTPS | Not interactive GUI; host lifecycle and actual workflow permissions |
| Site-hosted MCP | Official personal-account hosting route; potentially mobile/cloud | Test account/surface eligibility, outbound API, auth and future price first |
| Local MCP | Direct local tools on Desktop, no additional server hosting | Not automatically available on web/mobile |
| WebMCP Site Tools | Structured website tools in Desktop built-in browser; UI and agent share capability | Desktop-only currently; browser tab and account support |
| Secure MCP Tunnel | Official private-network connectivity | Supported product/plan required; custom remote MCP on ChatGPT web documented for Business and Enterprise/Edu, not established for Plus |
| Tailscale / private networking | Direct encrypted peer network, NAT traversal | Does not connect ChatGPT cloud by itself |
| Cloudflare Workers + SQLite DO | Stateful WebSocket, hibernation, potential free relay | New provider; compute/storage/request quotas, auth and frontend compatibility |
| Firebase RTDB/FCM, Supabase | Realtime/wakeup alternatives | Quotas, lifecycle and project pause; FCM is not a guarantee of background execution |
| MeshCentral, NATS JetStream, ntfy | Reusable design principles for relay, ACK/replay, notifications | Hosting/operational overhead if adopted wholesale |

No new provider selected. ChatGPT Sites free-hosting end date reported in earlier research as Jan 31 2027; future pricing and current entitlement must be rechecked before relying on it. No guarantee of permanently free service. Google Sheets per-minute quotas and new Workspace usage-tier policies must both be checked for the actual project; do not assume unlimited daily polling. Two devices polling every 60s would generate 2,880 requests/day before other traffic; every 2s would generate 86,400/day, exceeding ordinary per-user/project per-minute budgets if shared. Existing Apps Script trigger is 5min; API writes do not trigger onEdit. Polling expected wait T/2 only under uniform arrival, before processing and network latency.

## 7. Historical candidate experiments (superseded; do not execute from this annex)

These are independent experiments, not mandatory release gates or active jobs:
1. Site-hosted MCP: minimal sample/read-only tool, invoke from personal Plus web and mobile, verify actual tool result. Test a benign outbound API separately, confirm auth and cost.
2. Local MCP and WebMCP: on Zenbook, invoke an existing read-only capability via supported Desktop surface. Establish scope of model/surface support, not just installation.
3. ACC existing relay: inspect current rev26 active consumer and receipt wiring, reconcile historical adapter versions; prove an authorized harmless task with correlated device receipt independent of RDC. Do not presume historic grants or use Sheets as an unrestricted execution endpoint.
4. Private peer link: verify POCO/Zenny authentication, network transition and direct artifact transfer with a sample.
5. Evaluate real workloads: count RDC calls, task latency, bytes, successful completions, reconnect, duplicate-effect prevention, battery/thermal cost and incremental charges. Compare against existing route. No synthetic measured baseline.
6. Only if needed, compare one serverless relay proof against the existing infrastructure. Test reconnection and recovery with benign operations; no production cutover or provider commitment from research.
7. Continue local intelligence experiments in POCO's existing research track; demonstrate model-driven typed task, actual outcome and recovery before claiming autonomy.

Research completion means the evidence and open questions have been consolidated. Independent transport readiness remains unproven. Next value is empirical evidence rather than expanding the list of technologies.

## 8. External reference index (recheck on use)

OpenAI: [Sites MCP hosting](https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites), [Sites usage](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites), [personal/local plugins](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt), [custom MCP connections](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt), [Desktop Site Tools](https://help.openai.com/en/articles/20001423-using-site-tools-in-the-chatgpt-desktop-app), [MCP server guide](https://developers.openai.com/plugins/build/mcp-server).
Google: [Sheets API quotas](https://developers.google.com/workspace/sheets/api/limits), [Workspace usage tiers](https://developers.google.com/workspace/guides/quota-usage-tiers), [Apps Script triggers](https://developers.google.com/apps-script/guides/triggers/), [FCM](https://firebase.google.com/docs/cloud-messaging), [RTDB limits](https://firebase.google.com/docs/database/usage/limits), [Android Doze](https://developer.android.com/training/monitoring-device-state/doze-standby).
Cloudflare: [DO pricing](https://developers.cloudflare.com/durable-objects/platform/pricing/), [WebSocket hibernation](https://developers.cloudflare.com/durable-objects/best-practices/websockets/).
Open source: [MeshCentral](https://github.com/Ylianst/MeshCentral), [NATS](https://github.com/nats-io/nats-server), [ntfy](https://github.com/binwiederhier/ntfy), [GitHub runner](https://github.com/actions/runner), [Supabase](https://supabase.com/docs/guides/realtime), [Tailscale connections](https://tailscale.com/kb/1257/connection-types), [MCP specification](https://modelcontextprotocol.io/specification/).
The current consolidation rechecked OpenAI product distinctions and Google/Cloudflare documentation; links to other prior-study candidates are research pointers, not fresh live acceptance.

## 9. Historical resume note (superseded by §13 above)

Read this file, the linked canonical portfolio, POCO Pre-UX/UI, ACC CURRENT/RESEARCH and latest runtime evidence. Preserve implementation progress and current owner decisions; do not restart historical experiments or interpret this research note as an execution order. No credentials, private paths, account IDs, personal data or raw receipts are published here. This file contains the consolidated findings of the seven research rounds and supersedes their fragmented handoff as a research reference only.
