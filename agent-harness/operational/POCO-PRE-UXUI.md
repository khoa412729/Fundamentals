# POCO — Pre-UX/UI Consolidation: Clean Foundation

Owner direction: 2026-12-17. Status: ACTIVE, implementation incomplete.
Canonical POCO development plan, linked from the Fundamentals portfolio. This consolidates former Packaging & Storage and Runtime & Knowledge phases; it is not a new runtime, scheduler, permission system or automatic job.

## Current state

- **Cập nhật:** 22/12/2026 20:45 ICT (UTC+7), Claude Code; chi tiết ở [POCO #3](https://github.com/khoa412729/POCO/issues/3#issuecomment-7952547121) và [PR #24](https://github.com/khoa412729/POCO/pull/24).
- **SHA** (`git ls-remote`, 20:45): POCO main `6cac5a2`, rebirth `0e07350`, nhánh nghiên cứu `2950f5f`, Fundamentals main `486872a` (gốc của bản này).
- **Đang cài (quan sát):** AI Connector 5.2.11-poco/130 từ `0e07350`, lúc 09:06:42; runtime Python trong Debian là `8326d21`, chép lúc 10:16:52.
- **A+B:** ba bước đã xong, còn 27 mô-đun thay vì 34 và một vòng chờ thay cho sáu; [chạy lại trên máy](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Runtime-Map.md#one-settle-loop) đạt 17/17 bước.
- **Lỗi runtime:** [đã sửa](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Runtime-Map.md#refused-clicks-and-settings-on-the-wide-display) việc thử lại cú bấm bị từ chối và ba tuyến trong Cài đặt trên màn hình nền nằm ngang.
- **Màn hình:** kế hoạch không ghi số màn hình chạy trên màn hình nền của POCO, nhưng app hệ thống của Xiaomi vẫn có thể đẩy quảng cáo lên màn hình của chủ máy.
- **Chủ dự án quyết định:** giữ nguyên mọi guard của Android, mở toàn bộ guard do runtime POCO tự thêm, và không thêm cơ chế bảo vệ mới nếu chưa hỏi và được chủ dự án đồng ý.
- **Nghiên cứu** ([checkpoint 14:00](https://github.com/khoa412729/POCO/issues/3#issuecomment-7940539725)):
  - Mất mạng toàn máy (E): Nano xong 2/2 việc khi máy khóa và dùng pin, với điều kiện máy được giữ thức.
  - NPU (A): Qwen3-1.7B chạy được trên NPU cùng lúc với POCO và Debian, khoảng 8 token/giây, sau khi trả lại 2,9 GB bản sao thừa ([bổ sung 17:40](https://github.com/khoa412729/POCO/issues/3#issuecomment-7947411900)).
  - Tác vụ chung (B): với công cụ đã sửa, 9 lượt chạy thật cho trình duyệt 1/3, máy tính 2/3 (kết quả không đọc từ màn hình) và nhiều ứng dụng 0/3 ([bổ sung 19:46](https://github.com/khoa412729/POCO/issues/3#issuecomment-7951431900)).
  - Giao Nano từng bước ngắn (B): việc nhiều ứng dụng 0/3, nhưng lượt cuối xong cả bốn bước đúng thứ tự và chỉ chọn sai một giá trị ([bổ sung 20:21](https://github.com/khoa412729/POCO/issues/3#issuecomment-7952547121)).
  - Memory (C, 2 vòng): chưa điều kiện nào nâng tỷ lệ đạt ở c1 và c2.
- **Chờ chủ dự án:** đưa việc báo lời gọi trùng vào sản phẩm hay không và registration token để đổi tên runner (E).
- **A–H** vẫn IN PROGRESS như [bản 09:50](https://github.com/khoa412729/Fundamentals/blob/1074bbc/agent-harness/operational/POCO-PRE-UXUI.md#current-state), trừ A+B ở trên; ACC đã ra khỏi kế hoạch.
- **Mục tiêu cuối (chủ dự án, 22/12):** một trợ lý như ChatGPT hoặc Claude chạy trong máy không cần mạng, dùng được máy như qua Remote Desktop Commander; việc này thuộc giai đoạn 5 của lộ trình.
- **Tiếp theo:** chọn mục kế tiếp trong A–H; nghiên cứu tác tử tạm dừng từ 20:31, và bước để dành cho giai đoạn 5 là thử cùng các việc với Gemma 4 E4B (tới nay mới thử bản nhỏ, `nano-v4-fast`).
- **Lưu ý:** push thay đổi ngoài tài liệu lên `rebirth` sẽ cài APK; không làm UX/UI overhaul trong phase này.

## Peer resume

Do not append entries here: a checkpoint replaces [Current state](#current-state), and details go to [POCO #3](https://github.com/khoa412729/POCO/issues/3), an audit or the [history archive](archive/POCO-PRE-UXUI-history.md). Earlier entries, newest first, in Vietnam time (ICT, UTC+7):

- 20 December 2026: [23:20](archive/POCO-PRE-UXUI-history.md#20-december-2026-2320-ict--account-skill-sync-and-guest-restart), [22:35](archive/POCO-PRE-UXUI-history.md#20-december-2026-2235-ict--guest-shutdown-vm_open-and-peerbridge), [17:17](archive/POCO-PRE-UXUI-history.md#20-december-2026-1717-ict--automatic-session-recovery), [11:15](archive/POCO-PRE-UXUI-history.md#20-december-2026-1115-ict--adb-recovery-release) ICT; [short report (Báo cáo ngắn), 22:35 ICT](archive/POCO-PRE-UXUI-history.md#b%C3%A1o-c%C3%A1o-ng%E1%BA%AFn).
- 19 December 2026: [15:55](archive/POCO-PRE-UXUI-history.md#19-december-2026-1555-ict--release-and-device-check), [11:50](archive/POCO-PRE-UXUI-history.md#19-december-2026-1150-ict--pause-checkpoint-claude-code), [11:40](archive/POCO-PRE-UXUI-history.md#19-december-2026-1140-ict--pause-checkpoint-codex) ICT; [Claude Code takeover from 10:38 ICT](archive/POCO-PRE-UXUI-history.md#earlier-claude-code-handover--superseded-where-reconciled-above).
- 18 December 2026: [handover](archive/POCO-PRE-UXUI-history.md#earlier-handover-historical).

## Objective and scope

Complete the unfinished DroidPilot, Termux and NOVA consolidation before the UX/UI overhaul. Preserve verified useful capabilities, remove unnecessary duplication and discretionary restrictions, absorb reusable knowledge, unify POCO identity, resolve existing defects and produce an integrated, tested foundation. Optimize useful capability versus complexity, not APK size or test count for its own sake.

POCO is the Android agent; Zenny is the Windows agent; ChatGPT remains the primary reasoning/interface. **ACC is out of this plan** (owner decision, 22 December 2026): no item below waits for an ACC grant, contract, interface or test, and ACC itself keeps running under its [own record](../../automation/CURRENT.md). [POCO source](https://github.com/khoa412729/POCO) owns implementation and release evidence. Fundamentals owns shared planning and handover. Preserve existing authorizations, required platform/security permissions, production data and concurrent commitments. Apply the latest owner direction and existing minimal-necessary-constraints guidance; do not add arbitrary hardcode, refusal rules, approval gates, policy engines, extra orchestration layers or a separate scheduler. Reuse existing components. Evaluate inherited constraints against actual user requirements and technical/security necessities rather than automatically preserving them.

**Moved to the [history archive](archive/POCO-PRE-UXUI-history.md):** [version 127 baseline](archive/POCO-PRE-UXUI-history.md#earlier-baseline--version-127-historical-evidence) and execution evidence of [17 December](archive/POCO-PRE-UXUI-history.md#execution-evidence--2026-12-17-utc) and [18 December](archive/POCO-PRE-UXUI-history.md#execution-evidence--2026-12-18-utc).

## A. Architecture Consolidation — IN PROGRESS
Map actual entrypoints, callers, state, contracts and evidence for Unified, Universal, Autonomous, Adaptive, Goal Agent/Goal Runtime, Agent Gateway, Execution Engine, Reliability, Recipe Runner, Graph Learning and Multimodal. Consolidate overlapping implementation at the appropriate existing responsibility boundary; preserve useful execution, perception, navigation, recovery, knowledge and persistence. One coherent execution surface, not necessarily one source file. Remove redundant intermediary layers where evidence supports it. Keep native Android and Debian roles distinct. No new framework solely to unify existing frameworks.

## B. Legacy & Constraint Elimination — IN PROGRESS
Assess Peer Bridge, AVF Vision V2, old Termux connectivity, bootstrap trials, old acceptance/backup scripts, deprecated entrypoints and fixture-only implementations. Trace actual callers and data dependencies before removing; preserve reusable code and unique evidence. Audit inherited and agent-added hardcode, guards, refusal/stop conditions and fixture assumptions. Remove or adapt discretionary limitations that do not serve owner requirements or mandatory security/technical correctness. Do not turn audit into a new policy engine. Preserve necessary OS/account permissions and explicit owner choices.

## C. Dependency & Storage Consolidation — IN PROGRESS
Consolidate the six build-payload trees, redundant slim build checkout, native libraries/binaries (hash, ABI and usage), npm/Python dependencies, build intermediates and workspace backup duplicates. Reuse validated build inputs and preserve useful recovery artifacts. Verify actual storage reclaimed and production usability; do not impose arbitrary size target. Investigate Sharp WASM PNG timeout, fix or use suitable existing backend. Retain validated Slim and completed physical cleanup.

## D. Capability & Knowledge Harvest — IN PROGRESS
Verify/reuse the eight shared primitives from completed champion capture/upload. Extract missing practical mechanisms from recovery incidents, previous DroidPilot/NOVA history, game-automation, Android-automation and remote-execution repositories already researched, and Zenny where relevant. Distinguish inspected, extracted, integrated and live-verified evidence; do not import whole repositories or their arbitrary constraints by default. Integrate useful knowledge into existing implementations and demonstrate reuse on non-specialized tasks. Retire task-specific implementations only after preserving useful general capabilities and necessary evidence. Research does not automatically authorize a new product or new transport deployment.

## E. Identity Consolidation — IN PROGRESS
Finish NOVA -> POCO across active app text, CLI, runner and infrastructure names, npm/embedded packages, release/build environments and configuration, workspace, documentation, notifications and scripts; handle obsolete offline enrollments through supported authorized mechanisms. Inventory remaining references, not blind string replacement. Preserve historical receipts and Git history; migrate identifiers only with consistent readers/writers and continuity of signing/package identity, enrollment, credentials and private data. Keep compatibility where genuinely needed and document it. No need to erase historic spelling. Application, repo, active RDC and primary CLI already renamed; runner display registration, other active names and cross-runtime contract remain incomplete.

## F. Infrastructure & Defect Resolution — IN PROGRESS
Resolve existing Debian I/O stall/root cause and practical recovery, Wireless ADB endpoint changes, GitHub runner and release verification receipt, Sharp WASM timeout, source/runtime divergence, virtual display lifecycle, native input reliability, duplicate job logic and measured runtime latency. Diagnose actual failures rather than add speculative restrictions or layers. Retain accepted transport; full RDC Independence and future reliability expansion remain subsequent roadmap phases.

## G. Contract & UX/UI Readiness — IN PROGRESS
Unify existing capability catalog, health, connectivity (RDC/ADB/embedded shell/Debian), job lifecycle and receipts, artifact and knowledge metadata, error/recovery reporting and configuration as needed for truthful future UX. Reuse actual state, not parallel display-only state. No new dashboard, UX overhaul or speculative functionality in this phase. Ensure implementation and contract align; distinguish capability discovery from real task acceptance.

## H. Integrated Production Acceptance — IN PROGRESS
Build from synchronized source, sign with the existing identity, install in place and verify artifact identity. Verify relevant existing functions, device observation/OCR/input/navigation, isolated background execution, recovery, files/artifacts, knowledge reuse on different work and performance versus baseline. Compare source, live runtime and deployed artifact. Use risk-proportionate regression and actual end-to-end evidence; fixtures alone are not production acceptance. Close verified work, report unresolved actual limitations without creating arbitrary gates. Do not reset accepted capabilities or replay uncertain external effects.

## Execution grouping and roadmap
A+B (architecture and legacy) with D (harvest) as appropriate; C+E (storage and naming); F+G (defects and contracts); H (integrated production acceptance). Independent items can proceed in parallel, not a mandatory serial gate chain. Update evidence/disposition here as work is actually performed. Continue feasible authorized actions in the same task, rather than stop at interim diagnoses. User determines goals and scope; agents choose technical implementation.

1. Pre-UX/UI — Clean Foundation (current active plan).
2. UX/UI Overhaul (after consolidation; retain the existing UX design documents as inputs).
3. RDC Independence.
4. Reliability & Persistent Execution.
5. Native Intelligence & Adoption (AICore/HyperAI and practical use).

This supersedes the POCO-only maintenance disposition from 2026-12-15 and previous phase 1/2 ordering. Zenny and ACC retain their independently established directions. Existing defects in scope may be fixed now; do not expand into full future phases without owner direction.

## Discovery and handover
Agents working on POCO should read this plan from the Fundamentals portfolio, inspect current source and live state, resume outstanding work and record verified results with evidence links. Planning rows are not queued jobs and must not be inserted as fake runtime receipts. The plan itself grants no extra permissions, starts no autonomous model session and does not imply all AI clients automatically load repository context.
