# RDC Independence — Consolidated Research & Handoff

**Newer (24 December 2026):** for POCO this is done. Claude Remote Control runs in Debian all the time, and the POCO rescue button on GitHub shows and restarts both ways in. The owner used the phone from the Claude app with RDC switched off; see the [phase 3 result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result). Below is the state of 17 December, still open for ChatGPT, Zenny and ACC.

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

## 7. High-value experiments for a future authorized research/implementation turn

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

## 9. Resume

Read this file, the linked canonical portfolio, POCO Pre-UX/UI, ACC CURRENT/RESEARCH and latest runtime evidence. Preserve implementation progress and current owner decisions; do not restart historical experiments or interpret this research note as an execution order. No credentials, private paths, account IDs, personal data or raw receipts are published here. This file contains the consolidated findings of the seven research rounds and supersedes their fragmented handoff as a research reference only.
