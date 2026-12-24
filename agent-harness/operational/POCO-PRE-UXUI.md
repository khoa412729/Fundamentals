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

- **Cập nhật:** 24/12/2026 22:40 ICT (UTC+7), Claude Code, sau khi cài 5.4.1 và rà lại tài liệu; chi tiết ở [bàn giao](https://github.com/khoa412729/POCO/blob/main/docs/rebirth.md#current-handoff), bản đầy đủ trước đó ở [lịch sử](https://github.com/khoa412729/Fundamentals/blob/a845f230038d178d4e89444c94f64134f965ba3b/agent-harness/operational/POCO-PRE-UXUI.md#current-state).
- **SHA:** POCO main `9d12ae2` ([#68](https://github.com/khoa412729/POCO/pull/68), chỉ sửa tài liệu), rebirth `4930e30`; không có PR nào đang mở.
- **Đang cài:** AI Connector 5.4.1-poco/137 từ `4930e30`, cài lúc 22:19 ngày 24/12; runtime trong Debian khớp 79/79 tệp.
- **Bước ký app:** từ `70d1e2b` so chữ ký với một dòng mã lưu trên máy; file NOVA 5.2.7 đã xóa theo ý chủ dự án, nên không chạy lại được lượt cài của `4930e30` trở về trước.
- **Giai đoạn 1 đến 4:** xong ngày 24/12; số liệu ở [C đến F](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-1-C-to-F.md), [giai đoạn 3](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result) và [giai đoạn 4](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-4-Persistent-Execution-Survey.md#result).
- **Bản 5.4.0:** sửa loạt lỗi tìm được khi rà mọi lệnh, và đưa vào app mười việc trước đây chỉ AI dùng được; 5.4.1 đặt tên dễ hiểu cho lệnh chạy trong Debian; xem [kết quả trên máy](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Command-Review.md#on-the-phone).
- **Chưa ai xem trên máy thật:** các trang mới, nhất là hình của màn hình ẩn trong "Đang chạy".
- **Giới hạn đã biết:** không có Wi-Fi thì ADB tắt, phiên trong Debian không điều khiển được Android, lúc đó chỉ Desktop Commander làm được.
- **Terminal:** mở từ AI Connector, vì mở bằng biểu tượng riêng của nó có thể làm Debian tắt.
- **Chủ dự án đã quyết:** giữ mọi guard của Android, gỡ mọi rào chặn runtime POCO tự thêm, không thêm cơ chế bảo vệ mới nếu chưa hỏi, giữ tên runner `NOVA-POCO`, và hoãn việc báo lời gọi trùng tới giai đoạn 5.
- **Tạm gác theo ý chủ dự án:** thử trả lời thông báo Messenger.
- **Tiếp theo:** chờ chủ dự án cho đi tiếp giai đoạn 5 ([AI trên máy](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md), tạm dừng).
- **Lưu ý:** push thay đổi ngoài tài liệu lên `rebirth` sẽ cài APK, nên hỏi một lần trước mỗi lần cài.

## Peer resume

Do not append entries here: a checkpoint replaces [Current state](#current-state), and details go to [POCO #3](https://github.com/khoa412729/POCO/issues/3), an audit or the [history archive](archive/POCO-PRE-UXUI-history.md). Earlier entries, newest first, in Vietnam time (ICT, UTC+7):

- 20 December 2026: [23:20](archive/POCO-PRE-UXUI-history.md#20-december-2026-2320-ict--account-skill-sync-and-guest-restart), [22:35](archive/POCO-PRE-UXUI-history.md#20-december-2026-2235-ict--guest-shutdown-vm_open-and-peerbridge), [17:17](archive/POCO-PRE-UXUI-history.md#20-december-2026-1717-ict--automatic-session-recovery), [11:15](archive/POCO-PRE-UXUI-history.md#20-december-2026-1115-ict--adb-recovery-release) ICT; [short report (Báo cáo ngắn), 22:35 ICT](archive/POCO-PRE-UXUI-history.md#b%C3%A1o-c%C3%A1o-ng%E1%BA%AFn).
- 19 December 2026: [15:55](archive/POCO-PRE-UXUI-history.md#19-december-2026-1555-ict--release-and-device-check), [11:50](archive/POCO-PRE-UXUI-history.md#19-december-2026-1150-ict--pause-checkpoint-claude-code), [11:40](archive/POCO-PRE-UXUI-history.md#19-december-2026-1140-ict--pause-checkpoint-codex) ICT; [Claude Code takeover from 10:38 ICT](archive/POCO-PRE-UXUI-history.md#earlier-claude-code-handover--superseded-where-reconciled-above).
- 18 December 2026: [handover](archive/POCO-PRE-UXUI-history.md#earlier-handover-historical).

## Objective and scope

Complete the unfinished DroidPilot, Termux and NOVA consolidation before the UX/UI overhaul. Preserve verified useful capabilities, remove unnecessary duplication and discretionary restrictions, absorb reusable knowledge, unify POCO identity, resolve existing defects and produce an integrated, tested foundation. Optimize useful capability versus complexity, not APK size or test count for its own sake.

POCO is the Android agent; Zenny is the Windows agent; ChatGPT remains the primary reasoning/interface. **ACC is out of this plan** (owner decision, 22 December 2026): no item below waits for an ACC grant, contract, interface or test, and ACC itself keeps running under its [own record](../../automation/CURRENT.md). [POCO source](https://github.com/khoa412729/POCO) owns implementation and release evidence. Fundamentals owns shared planning and handover. Preserve existing authorizations, required platform/security permissions, production data and concurrent commitments. Apply the latest owner direction and existing minimal-necessary-constraints guidance; do not add arbitrary hardcode, refusal rules, approval gates, policy engines, extra orchestration layers or a separate scheduler. Reuse existing components. Evaluate inherited constraints against actual user requirements and technical/security necessities rather than automatically preserving them.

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

As of 24 December 2026:

| Phase | State | What stands and what is left |
| --- | --- | --- |
| 1. Clean Foundation | **DONE** 24 December | Items A–H above. Problems that may come back are on the [monitor list](https://github.com/khoa412729/POCO/blob/main/docs/rebirth.md#current-handoff) |
| 2. UX/UI Overhaul | **DONE** 24 December | New home screen, inner pages, sounds, fonts and icon are installed (5.3.0 to 5.3.2) and accepted by the owner; the three device tests for them pass on the phone ([#53](https://github.com/khoa412729/POCO/pull/53)). Since then 5.4 put ten things that only the AI could reach into the app ([list](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Command-Review.md#in-the-owners-hands)); the owner has not looked at those pages yet |
| 3. RDC Independence | **DONE** 24 December | Two ways in work without Desktop Commander: Claude Remote Control as a service in Debian, and a [rescue button](https://github.com/khoa412729/POCO/actions/workflows/poco-rescue.yml) on GitHub. Desktop Commander stays as the way in that survives a stopped Debian. [Result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result). The owner's own use with Desktop Commander off, a Debian restart and a real Wi-Fi change all passed. Without Wi-Fi, Desktop Commander is still the only way to Android |
| 4. Reliability & Persistent Execution | **DONE** 24 December | Commands in Debian run as jobs with a stored result, and callers on Android connect again after a drop (5.3.3). Debian marks at its start what a stop cut off, and runs again only what its sender allowed. A 45-minute command came through a real network change complete. [Survey and result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-4-Persistent-Execution-Survey.md#result) |
| 5. Native Intelligence & Adoption | PAUSED since 22 December | [Research summary](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md): local models run offline, but none has finished a task across several apps. Next there: try Gemma 4 E4B (3.5 GB; ask the owner first) |

This supersedes the POCO-only maintenance disposition from 2026-12-15 and previous phase 1/2 ordering. Zenny and ACC retain their independently established directions. Existing defects in scope may be fixed now; do not expand into full future phases without owner direction.

## Discovery and handover
Agents working on POCO should read this plan from the Fundamentals portfolio, inspect current source and live state, resume outstanding work and record verified results with evidence links. Planning rows are not queued jobs and must not be inserted as fake runtime receipts. The plan itself grants no extra permissions, starts no autonomous model session and does not imply all AI clients automatically load repository context.
