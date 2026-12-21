# POCO — Pre-UX/UI Consolidation: Clean Foundation

Owner direction: 2026-12-17. Status: ACTIVE, implementation incomplete.
Canonical POCO development plan, linked from the Fundamentals portfolio. This consolidates former Packaging & Storage and Runtime & Knowledge phases; it is not a new runtime, scheduler, permission system or automatic job.

## Current state

- **Cập nhật:** 21/12/2026 22:34 ICT (UTC+7), Claude Code; chi tiết ở [POCO #3](https://github.com/khoa412729/POCO/issues/3#issuecomment-7917405479) và [audit v20](https://github.com/khoa412729/POCO/pull/24).
- **SHA** (`git ls-remote`, 22:34): POCO main [`105d253`](https://github.com/khoa412729/POCO/commit/105d2536a65d00392a4ca03105b3ab61d99b182a), rebirth [`efa9c6e`](https://github.com/khoa412729/POCO/commit/efa9c6e41e574b1603139ff063f00efdf31a2320), Fundamentals main `1074bbc` (gốc của bản này).
- **Chủ dự án quyết định:** giữ nguyên mọi guard của Android, mở toàn bộ guard do runtime POCO tự thêm, và không thêm cơ chế bảo vệ mới nếu chưa hỏi và được chủ dự án đồng ý.
- **APK (quan sát):** AI Connector 5.2.11-poco/130 từ `efa9c6e` ([PR #23](https://github.com/khoa412729/POCO/pull/23)), SHA-256 `4d7d5bd2…de5c`, cài 21:36:45 bởi [run 50819851463](https://github.com/khoa412729/POCO/actions/runs/50819851463) (lần đầu lỗi vì Wireless debugging tắt, đã phục hồi).
- **Bằng chứng mới:** Nano sinh tool call khi toàn máy mất mạng, còn observe/act/chụp màn hình chạy được dưới màn hình khóa sau khi mở guard.
- **Nghiên cứu agent (v20):** bộ tool chung đạt tác vụ Cài đặt chưa gặp, nhưng trượt tác vụ file, trình duyệt và đa ứng dụng vì lặp lệnh và trôi mục tiêu.
- **Cần chủ dự án quyết định:** agent đã tự vào Trình quản lý mật khẩu Chrome và form Phản hồi Xiaomi (chưa gửi gì), chưa thêm cơ chế nào.
- **A–H** vẫn IN PROGRESS như [bản 09:50](https://github.com/khoa412729/Fundamentals/blob/1074bbc/agent-harness/operational/POCO-PRE-UXUI.md#current-state): B đã gỡ ràng buộc runtime, còn E (registration token đổi tên runner) và H (bật lại grant ACC) chờ chủ dự án.
- **Tiếp theo (dự định):** lặp t1–t4 với n≥3, chạy lại E1 offline khi chủ dự án đồng ý cắt mạng, rồi so sánh memory có đối chứng.
- **Lưu ý:** push thay đổi ngoài tài liệu lên `rebirth` sẽ cài APK; không làm UX/UI overhaul trong phase này.

## Peer resume

Do not append entries here: a checkpoint replaces [Current state](#current-state), and details go to [POCO #3](https://github.com/khoa412729/POCO/issues/3), an audit or the [history archive](archive/POCO-PRE-UXUI-history.md). Earlier entries, newest first, in Vietnam time (ICT, UTC+7):

- 20 December 2026: [23:20](archive/POCO-PRE-UXUI-history.md#20-december-2026-2320-ict--account-skill-sync-and-guest-restart), [22:35](archive/POCO-PRE-UXUI-history.md#20-december-2026-2235-ict--guest-shutdown-vm_open-and-peerbridge), [17:17](archive/POCO-PRE-UXUI-history.md#20-december-2026-1717-ict--automatic-session-recovery), [11:15](archive/POCO-PRE-UXUI-history.md#20-december-2026-1115-ict--adb-recovery-release) ICT; [short report (Báo cáo ngắn), 22:35 ICT](archive/POCO-PRE-UXUI-history.md#b%C3%A1o-c%C3%A1o-ng%E1%BA%AFn).
- 19 December 2026: [15:55](archive/POCO-PRE-UXUI-history.md#19-december-2026-1555-ict--release-and-device-check), [11:50](archive/POCO-PRE-UXUI-history.md#19-december-2026-1150-ict--pause-checkpoint-claude-code), [11:40](archive/POCO-PRE-UXUI-history.md#19-december-2026-1140-ict--pause-checkpoint-codex) ICT; [Claude Code takeover from 10:38 ICT](archive/POCO-PRE-UXUI-history.md#earlier-claude-code-handover--superseded-where-reconciled-above).
- 18 December 2026: [handover](archive/POCO-PRE-UXUI-history.md#earlier-handover-historical).

## Objective and scope

Complete the unfinished DroidPilot, Termux and NOVA consolidation before the UX/UI overhaul. Preserve verified useful capabilities, remove unnecessary duplication and discretionary restrictions, absorb reusable knowledge, unify POCO identity, resolve existing defects and produce an integrated, tested foundation. Optimize useful capability versus complexity, not APK size or test count for its own sake.

POCO is the Android agent; Zenny is the Windows agent; ACC coordinates supported operational jobs; ChatGPT remains the primary reasoning/interface. [POCO source](https://github.com/khoa412729/POCO) owns implementation and release evidence. Fundamentals owns shared planning and handover. Preserve existing authorizations, required platform/security permissions, production data and concurrent commitments. Apply the latest owner direction and existing minimal-necessary-constraints guidance; do not add arbitrary hardcode, refusal rules, approval gates, policy engines, extra orchestration layers or a separate scheduler. Reuse existing components. Evaluate inherited constraints against actual user requirements and technical/security necessities rather than automatically preserving them.

**Moved to the [history archive](archive/POCO-PRE-UXUI-history.md):** [version 127 baseline](archive/POCO-PRE-UXUI-history.md#earlier-baseline--version-127-historical-evidence) and execution evidence of [17 December](archive/POCO-PRE-UXUI-history.md#execution-evidence--2026-12-17-utc) and [18 December](archive/POCO-PRE-UXUI-history.md#execution-evidence--2026-12-18-utc).

## A. Architecture Consolidation — IN PROGRESS
Map actual entrypoints, callers, state, contracts and evidence for Unified, Universal, Autonomous, Adaptive, Goal Agent/Goal Runtime, Agent Gateway, Execution Engine, Reliability, Recipe Runner, Graph Learning, Multimodal and ACC Mobile. Consolidate overlapping implementation at the appropriate existing responsibility boundary; preserve useful execution, perception, navigation, recovery, knowledge and persistence. One coherent execution surface, not necessarily one source file. Remove redundant intermediary layers where evidence supports it. Keep native Android and Debian roles distinct. No new framework solely to unify existing frameworks.

## B. Legacy & Constraint Elimination — IN PROGRESS
Assess Peer Bridge, AVF Vision V2, old Termux connectivity, bootstrap trials, old acceptance/backup scripts, deprecated entrypoints and fixture-only implementations. Trace actual callers and data dependencies before removing; preserve reusable code and unique evidence. Audit inherited and agent-added hardcode, guards, refusal/stop conditions and fixture assumptions. Remove or adapt discretionary limitations that do not serve owner requirements or mandatory security/technical correctness. Do not turn audit into a new policy engine. Preserve necessary OS/account permissions and explicit owner choices.

## C. Dependency & Storage Consolidation — IN PROGRESS
Consolidate the six build-payload trees, redundant slim build checkout, native libraries/binaries (hash, ABI and usage), npm/Python dependencies, build intermediates and workspace backup duplicates. Reuse validated build inputs and preserve useful recovery artifacts. Verify actual storage reclaimed and production usability; do not impose arbitrary size target. Investigate Sharp WASM PNG timeout, fix or use suitable existing backend. Retain validated Slim and completed physical cleanup.

## D. Capability & Knowledge Harvest — IN PROGRESS
Verify/reuse the eight shared primitives from completed champion capture/upload. Extract missing practical mechanisms from recovery incidents, previous DroidPilot/NOVA history, game-automation, Android-automation and remote-execution repositories already researched, ACC and Zenny where relevant. Distinguish inspected, extracted, integrated and live-verified evidence; do not import whole repositories or their arbitrary constraints by default. Integrate useful knowledge into existing implementations and demonstrate reuse on non-specialized tasks. Retire task-specific implementations only after preserving useful general capabilities and necessary evidence. Research does not automatically authorize a new product or new transport deployment.

## E. Identity Consolidation — IN PROGRESS
Finish NOVA -> POCO across active app text, CLI, runner and infrastructure names, npm/embedded packages, release/build environments and configuration, workspace, ACC contract, documentation, notifications and scripts; handle obsolete offline enrollments through supported authorized mechanisms. Inventory remaining references, not blind string replacement. Preserve historical receipts and Git history; migrate identifiers only with consistent readers/writers and continuity of signing/package identity, enrollment, credentials and private data. Keep compatibility where genuinely needed and document it. No need to erase historic spelling. Application, repo, active RDC and primary CLI already renamed; runner display registration, other active names and cross-runtime contract remain incomplete.

## F. Infrastructure & Defect Resolution — IN PROGRESS
Resolve existing Debian I/O stall/root cause and practical recovery, Wireless ADB endpoint changes, GitHub runner and release verification receipt, Sharp WASM timeout, source/runtime divergence, virtual display lifecycle, native input reliability, duplicate job logic and measured runtime latency. Diagnose actual failures rather than add speculative restrictions or layers. Retain accepted transport; full RDC Independence and future reliability expansion remain subsequent roadmap phases.

## G. Contract & UX/UI Readiness — IN PROGRESS
Unify existing capability catalog, health, connectivity (RDC/ADB/embedded shell/Debian), job lifecycle and receipts, artifact and knowledge metadata, error/recovery reporting, configuration and ACC interface as needed for truthful future UX. Reuse actual state, not parallel display-only state. No new dashboard, UX overhaul or speculative functionality in this phase. Ensure implementation and contract align; distinguish capability discovery from real task acceptance.

## H. Integrated Production Acceptance — IN PROGRESS
Build from synchronized source, sign with the existing identity, install in place and verify artifact identity. Verify relevant existing functions, device observation/OCR/input/navigation, isolated background execution, recovery, files/artifacts, knowledge reuse on different work, ACC interoperability and performance versus baseline. Compare source, live runtime and deployed artifact. Use risk-proportionate regression and actual end-to-end evidence; fixtures alone are not production acceptance. Close verified work, report unresolved actual limitations without creating arbitrary gates. Do not reset accepted capabilities or replay uncertain external effects.

## Execution grouping and roadmap
A+B (architecture and legacy) with D (harvest) as appropriate; C+E (storage and naming); F+G (defects and contracts); H (integrated production acceptance). Independent items can proceed in parallel, not a mandatory serial gate chain. Update evidence/disposition here as work is actually performed. Continue feasible authorized actions in the same task, rather than stop at interim diagnoses. User determines goals and scope; agents choose technical implementation.

1. Pre-UX/UI — Clean Foundation (current active plan).
2. UX/UI Overhaul (after consolidation; retain the existing UX design documents as inputs).
3. RDC Independence.
4. Reliability & Persistent Execution.
5. Native Intelligence & Adoption (AICore/HyperAI and practical use).

This supersedes the POCO-only maintenance disposition from 2026-12-15 and previous phase 1/2 ordering. Zenny and ACC retain their independently established directions. Existing defects in scope may be fixed now; do not expand into full future phases without owner direction.

## Discovery and handover
Agents working on POCO should read this plan from the Fundamentals portfolio, inspect current source and live state, resume outstanding work and record verified results with evidence links. Use the current registry/receipt interfaces for actual supported ACC jobs; planning rows are not queued jobs and must not be inserted as fake runtime receipts. The plan itself grants no extra permissions, starts no autonomous model session and does not imply all AI clients automatically load repository context.
