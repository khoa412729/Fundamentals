# POCO — Pre-UX/UI Consolidation: Clean Foundation

Owner direction: 2026-12-17. Status: phase 1 (items A–H below) and phase 2 (UX/UI) are DONE since 24 December 2026; the five phases and where each stands are in the [roadmap](#execution-grouping-and-roadmap), the latest checkpoint in [Current state](#current-state).
Canonical POCO development plan, linked from the Fundamentals portfolio. This consolidates former Packaging & Storage and Runtime & Knowledge phases; it is not a new runtime, scheduler, permission system or automatic job.

## Where to look

This page is the single entry for POCO. The code stays in its own repository for now; the owner may combine the two later.

- **Status and next step:** [Current state](#current-state) below.
- **Code, tests and build:** [POCO](https://github.com/khoa412729/POCO), with its [AGENTS.md](https://github.com/khoa412729/POCO/blob/main/AGENTS.md).
- **Installing on the phone:** [release and recovery](https://github.com/khoa412729/POCO/blob/main/docs/poco-continuous-release.md).
- **On-device AI research:** [summary for the next agent](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md).
- **Handover between agents:** [POCO #3](https://github.com/khoa412729/POCO/issues/3).
- **Merging:** agents merge their own work when it installs nothing; see [Execution](../../AGENTS.md#execution).

## Current state

- **Cập nhật:** 25/12/2026 13:10 ICT (UTC+7), Claude Code, sau khi gỡ ứng dụng thử nghiệm; bản trước ở [lịch sử](https://github.com/khoa412729/Fundamentals/blob/b4eb5af/agent-harness/operational/POCO-PRE-UXUI.md#current-state).
- **SHA:** POCO main `f5ee9c3` ([#79](https://github.com/khoa412729/POCO/pull/79)), rebirth `bcbaac1`; không còn PR nào mở.
- **Đang cài:** AI Connector 5.5.1-poco/139 từ `bcbaac1`, cài lúc 12:10 ngày 25/12 ([chi tiết](https://github.com/khoa412729/POCO/blob/main/docs/rebirth.md#current-handoff)).
- **Dọn máy 25/12:** đã xóa tàn dư thời NOVA và DroidPilot, mọi mô hình nghiên cứu, ứng dụng thử nghiệm `local.poco.research` và ảnh Tốc Chiến, khoảng 17 GB; phần giữ lại và biên nhận ở [hồ sơ](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-1-C-to-F.md#25-december-leftovers-from-before-ai-connector).
- **Chờ bản cài kế tiếp:** mã trên main bỏ hai mục thông báo cũ "Production Vision" và "Streaming Vision Lab".
- **Lỗi Wi-Fi:** đã sửa trong 5.5.1; chủ dự án tắt Wi-Fi 38 giây rồi bật lại, gỡ lỗi không dây tự bật sau 4 giây.
- **Giai đoạn 5:** chủ dự án cho tạm dừng ngày 25/12, chờ mô hình khá hơn, vì Gemma E4B chỉ đạt 2/11 lượt ở bài qua nhiều ứng dụng ([kết quả](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-25-POCO-Gemma-4-E4B-Exact-Tools-Trial.md)); trên máy không còn mô hình nghiên cứu nào.
- **Codex Remote Control:** chạy thường trực trong Debian, đã ghép với ChatGPT, tự chạy lại sau khi Debian khởi động lại; chưa thử nối từ ChatGPT sau lần đó.
- **Giới hạn đã biết:** không có Wi-Fi thì ADB tắt, phiên trong Debian không điều khiển được Android, lúc đó chỉ Desktop Commander làm được.
- **ACC:** chủ dự án cho xóa hẳn ngày 25/12; phần còn sót trong Debian đã xóa lúc 12:46, các dịch vụ của POCO vẫn chạy.
- **Terminal:** mở từ AI Connector, vì mở bằng biểu tượng riêng của nó có thể làm Debian tắt.
- **Chủ dự án đã quyết:** giữ mọi guard của Android, gỡ mọi rào chặn runtime POCO tự thêm, không thêm cơ chế bảo vệ mới nếu chưa hỏi, giữ tên runner `NOVA-POCO`, và để việc báo lời gọi trùng sang giai đoạn 5.
- **Tạm gác theo ý chủ dự án:** thử trả lời thông báo Messenger.
- **Tiếp theo:** không còn việc nào đang làm dở; chờ chủ dự án xem các trang mới và giao việc tiếp.
- **Lưu ý:** push thay đổi ngoài tài liệu lên `rebirth` sẽ cài APK, nên hỏi một lần trước mỗi lần cài; lượt cài của `4930e30` trở về trước không chạy lại được.

## Peer resume

Do not append entries here: a checkpoint replaces [Current state](#current-state), and details go to [POCO #3](https://github.com/khoa412729/POCO/issues/3), an audit or the [history archive](archive/POCO-PRE-UXUI-history.md). Earlier entries, newest first, in Vietnam time (ICT, UTC+7):

- 20 December 2026: [23:20](archive/POCO-PRE-UXUI-history.md#20-december-2026-2320-ict--account-skill-sync-and-guest-restart), [22:35](archive/POCO-PRE-UXUI-history.md#20-december-2026-2235-ict--guest-shutdown-vm_open-and-peerbridge), [17:17](archive/POCO-PRE-UXUI-history.md#20-december-2026-1717-ict--automatic-session-recovery), [11:15](archive/POCO-PRE-UXUI-history.md#20-december-2026-1115-ict--adb-recovery-release) ICT; [short report (Báo cáo ngắn), 22:35 ICT](archive/POCO-PRE-UXUI-history.md#b%C3%A1o-c%C3%A1o-ng%E1%BA%AFn).
- 19 December 2026: [15:55](archive/POCO-PRE-UXUI-history.md#19-december-2026-1555-ict--release-and-device-check), [11:50](archive/POCO-PRE-UXUI-history.md#19-december-2026-1150-ict--pause-checkpoint-claude-code), [11:40](archive/POCO-PRE-UXUI-history.md#19-december-2026-1140-ict--pause-checkpoint-codex) ICT; [Claude Code takeover from 10:38 ICT](archive/POCO-PRE-UXUI-history.md#earlier-claude-code-handover--superseded-where-reconciled-above).
- 18 December 2026: [handover](archive/POCO-PRE-UXUI-history.md#earlier-handover-historical).

## Objective and scope

Complete the unfinished DroidPilot, Termux and NOVA consolidation before the UX/UI overhaul. Preserve verified useful capabilities, remove unnecessary duplication and discretionary restrictions, absorb reusable knowledge, unify POCO identity, resolve existing defects and produce an integrated, tested foundation. Optimize useful capability versus complexity, not APK size or test count for its own sake.

POCO is the Android agent; Zenny is the Windows agent; ChatGPT remains the primary reasoning/interface. **ACC is retired**: out of this plan since 22 December 2026 and deleted by the owner's decision on 25 December. [POCO source](https://github.com/khoa412729/POCO) owns implementation and release evidence. Fundamentals owns shared planning and handover. Preserve existing authorizations, required platform/security permissions, production data and concurrent commitments. Apply the latest owner direction and existing minimal-necessary-constraints guidance; do not add arbitrary hardcode, refusal rules, approval gates, policy engines, extra orchestration layers or a separate scheduler. Reuse existing components. Evaluate inherited constraints against actual user requirements and technical/security necessities rather than automatically preserving them.

**Moved to the [history archive](archive/POCO-PRE-UXUI-history.md):** [version 127 baseline](archive/POCO-PRE-UXUI-history.md#earlier-baseline--version-127-historical-evidence) and execution evidence of [17 December](archive/POCO-PRE-UXUI-history.md#execution-evidence--2026-12-17-utc) and [18 December](archive/POCO-PRE-UXUI-history.md#execution-evidence--2026-12-18-utc).

## A. Architecture Consolidation — DONE 22 December 2026
Map actual entrypoints, callers, state, contracts and evidence for Unified, Universal, Autonomous, Adaptive, Goal Agent/Goal Runtime, Agent Gateway, Execution Engine, Reliability, Recipe Runner, Graph Learning and Multimodal. Consolidate overlapping implementation at the appropriate existing responsibility boundary; preserve useful execution, perception, navigation, recovery, knowledge and persistence. One coherent execution surface, not necessarily one source file. Remove redundant intermediary layers where evidence supports it. Keep native Android and Debian roles distinct. No new framework solely to unify existing frameworks.

## B. Legacy & Constraint Elimination — DONE 22 December 2026
Assess Peer Bridge, AVF Vision V2, old Termux connectivity, bootstrap trials, old acceptance/backup scripts, deprecated entrypoints and fixture-only implementations. Trace actual callers and data dependencies before removing; preserve reusable code and unique evidence. Audit inherited and agent-added hardcode, guards, refusal/stop conditions and fixture assumptions. Remove or adapt discretionary limitations that do not serve owner requirements or mandatory security/technical correctness. Do not turn audit into a new policy engine. Preserve necessary OS/account permissions and explicit owner choices.

## C. Dependency & Storage Consolidation — DONE 24 December 2026
Consolidate the six build-payload trees, redundant slim build checkout, native libraries/binaries (hash, ABI and usage), npm/Python dependencies, build intermediates and workspace backup duplicates. Reuse validated build inputs and preserve useful recovery artifacts. Verify actual storage reclaimed and production usability; do not impose arbitrary size target. Investigate Sharp WASM PNG timeout, fix or use suitable existing backend. Retain validated Slim and completed physical cleanup.

## D. Capability & Knowledge Harvest — DONE 24 December 2026
Verify/reuse the eight shared primitives from completed champion capture/upload. Extract missing practical mechanisms from recovery incidents, previous DroidPilot/NOVA history, game-automation, Android-automation and remote-execution repositories already researched, and Zenny where relevant. Distinguish inspected, extracted, integrated and live-verified evidence; do not import whole repositories or their arbitrary constraints by default. Integrate useful knowledge into existing implementations and demonstrate reuse on non-specialized tasks. Retire task-specific implementations only after preserving useful general capabilities and necessary evidence. Research does not automatically authorize a new product or new transport deployment.

## E. Identity Consolidation — DONE 24 December 2026
Finish NOVA -> POCO across active app text, CLI, runner and infrastructure names, npm/embedded packages, release/build environments and configuration, workspace, documentation, notifications and scripts; handle obsolete offline enrollments through supported authorized mechanisms. Inventory remaining references, not blind string replacement. Preserve historical receipts and Git history; migrate identifiers only with consistent readers/writers and continuity of signing/package identity, enrollment, credentials and private data. Keep compatibility where genuinely needed and document it. No need to erase historic spelling. Result: finished; what keeps the old name does so for continuity and is listed in the [POCO README](https://github.com/khoa412729/POCO#readme), and the runner stays `NOVA-POCO` at the owner's word ([C to F](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-1-C-to-F.md)).

## F. Infrastructure & Defect Resolution — DONE 24 December 2026, monitoring
Resolve existing Debian I/O stall/root cause and practical recovery, Wireless ADB endpoint changes, GitHub runner and release verification receipt, Sharp WASM timeout, source/runtime divergence, virtual display lifecycle, native input reliability, duplicate job logic and measured runtime latency. Diagnose actual failures rather than add speculative restrictions or layers. Retain accepted transport; full RDC Independence and future reliability expansion remain subsequent roadmap phases.

## G. Contract & UX/UI Readiness — DONE 22 December 2026
Unify existing capability catalog, health, connectivity (RDC/ADB/embedded shell/Debian), job lifecycle and receipts, artifact and knowledge metadata, error/recovery reporting and configuration as needed for truthful future UX. Reuse actual state, not parallel display-only state. No new dashboard, UX overhaul or speculative functionality in this phase. Ensure implementation and contract align; distinguish capability discovery from real task acceptance.

## H. Integrated Production Acceptance — DONE 22 December 2026
Build from synchronized source, sign with the existing identity, install in place and verify artifact identity. Verify relevant existing functions, device observation/OCR/input/navigation, isolated background execution, recovery, files/artifacts, knowledge reuse on different work and performance versus baseline. Compare source, live runtime and deployed artifact. Use risk-proportionate regression and actual end-to-end evidence; fixtures alone are not production acceptance. Close verified work, report unresolved actual limitations without creating arbitrary gates. Do not reset accepted capabilities or replay uncertain external effects.

## Execution grouping and roadmap
A+B (architecture and legacy) with D (harvest) as appropriate; C+E (storage and naming); F+G (defects and contracts); H (integrated production acceptance). Independent items can proceed in parallel, not a mandatory serial gate chain. Update evidence/disposition here as work is actually performed. Continue feasible authorized actions in the same task, rather than stop at interim diagnoses. User determines goals and scope; agents choose technical implementation.

As of 25 December 2026, 12:30 ICT:

| Phase | State | What stands and what is left |
| --- | --- | --- |
| 1. Clean Foundation | **DONE** 24 December | Items A–H above. Problems that may come back are on the [monitor list](https://github.com/khoa412729/POCO/blob/main/docs/rebirth.md#current-handoff) |
| 2. UX/UI Overhaul | **DONE** 24 December | New home screen, inner pages, sounds, fonts and icon are installed (5.3.0 to 5.3.2) and accepted by the owner; the three device tests for them pass on the phone ([#53](https://github.com/khoa412729/POCO/pull/53)). Since then 5.4 put ten things that only the AI could reach into the app ([list](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Command-Review.md#in-the-owners-hands)); 5.5 added rows for Codex and PeerBridge and buttons that clear old lists, and removed the pages for other apps ([list](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Command-Review.md#on-the-phone)). The owner's word on the pages new in 5.4 and 5.5 is still open |
| 3. RDC Independence | **DONE** 24 December | Three ways in work without Desktop Commander: Claude Remote Control as a service in Debian, Codex Remote Control beside it since 25 December, and a [rescue button](https://github.com/khoa412729/POCO/actions/workflows/poco-rescue.yml) on GitHub. Desktop Commander stays as the way in that survives a stopped Debian. [Result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result). The owner's own use with Desktop Commander off, a Debian restart and a real Wi-Fi change all passed. Without Wi-Fi, Desktop Commander is still the only way to Android. Since 5.5.1 Wireless debugging comes back by itself after a Wi-Fi drop, seen once on the phone; a move between access points of one network is not covered |
| 4. Reliability & Persistent Execution | **DONE** 24 December | Commands in Debian run as jobs with a stored result, and callers on Android connect again after a drop (5.3.3). Debian marks at its start what a stop cut off, and runs again only what its sender allowed. A 45-minute command came through a real network change complete. [Survey and result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-4-Persistent-Execution-Survey.md#result) |
| 5. Native Intelligence & Adoption | PAUSED 25 December, started 24 December | [Research summary](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md): local models run offline, but none finishes tasks across several apps reliably. Gemma 4 E4B, tried twice in the cloud on a simulated phone, finished 0 of 6 runs, then 2 of 11 with tools that do the exact work ([record](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-25-POCO-Gemma-4-E4B-Exact-Tools-Trial.md)). The owner paused it until a better model fits on the phone |

This supersedes the POCO-only maintenance disposition from 2026-12-15 and previous phase 1/2 ordering. Zenny retains its independently established direction. Existing defects in scope may be fixed now; do not expand into full future phases without owner direction.

## Discovery and handover
Agents working on POCO should read this plan from the Fundamentals portfolio, inspect current source and live state, resume outstanding work and record verified results with evidence links. Planning rows are not queued jobs and must not be inserted as fake runtime receipts. The plan itself grants no extra permissions, starts no autonomous model session and does not imply all AI clients automatically load repository context.
