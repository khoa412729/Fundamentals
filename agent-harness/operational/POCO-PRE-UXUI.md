# POCO — Pre-UX/UI Consolidation: Clean Foundation

Owner direction: 2026-12-17. Status: ACTIVE, implementation incomplete.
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

- **Cập nhật:** 24/12/2026 01:35 ICT (UTC+7), Claude Code, chỉ đối chiếu lại vì mã nguồn không đổi từ 22/12; chi tiết ở [bản ghi các giới hạn đã gỡ](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Removed-Restrictions.md) và [POCO #3](https://github.com/khoa412729/POCO/issues/3).
- **SHA** (`git ls-remote`, 01:33): POCO main `b164eab`, rebirth `c64da7b`, Fundamentals main `80e2fc7` (gốc của bản này); POCO không có PR nào đang mở.
- **Đang cài (đọc trên máy lúc 01:29–01:35):** AI Connector 5.2.11-poco/130 từ `c64da7b`, cài lúc 22:48 ngày 22/12; runtime trong Debian khớp từng tệp với main.
  - Kết nối từ xa, màn hình, ADB, shell và Debian đều sẵn sàng, không có việc nào đang chạy.
  - Quyền thư mục dùng chung chưa được cấp, nên các lệnh tệp cần quyền này sẽ báo thiếu quyền cho tới khi chủ dự án chọn thư mục.
- **A+B:** ba bước đã xong, còn 27 mô-đun thay vì 34 và một vòng chờ thay cho sáu; [chạy lại trên máy](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Runtime-Map.md#one-settle-loop) đạt 17/17 bước.
- **Lỗi runtime:** [đã sửa](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Runtime-Map.md#refused-clicks-and-settings-on-the-wide-display) việc thử lại cú bấm bị từ chối và ba tuyến trong Cài đặt trên màn hình nền nằm ngang.
- **Màn hình:** kế hoạch không ghi số màn hình chạy trên màn hình nền của POCO, nhưng app hệ thống của Xiaomi vẫn có thể đẩy quảng cáo lên màn hình của chủ máy.
- **Chủ dự án quyết định:** giữ nguyên mọi guard của Android, gỡ mọi rào chặn và giới hạn mà các phiên trước tự thêm vào runtime POCO, và không thêm cơ chế bảo vệ mới nếu chưa hỏi và được chủ dự án đồng ý.
- **Nghiên cứu AI trên máy:** chủ dự án cho tạm dừng lúc 20:31; đọc [bản tổng kết 17–22/12](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md) trước khi làm tiếp.
  - Làm được: chạy khi mất mạng toàn máy và khi máy khóa (máy được giữ thức), và Qwen3-1.7B chạy trên NPU cùng lúc với POCO và Debian.
  - Chưa làm được: việc qua nhiều ứng dụng bằng công cụ chung, 0/7 lượt chạy trọn với `nano-v4-fast`.
- **Chờ chủ dự án:** đưa việc báo lời gọi trùng vào sản phẩm hay không và registration token để đổi tên runner (E).
- **A–F** vẫn IN PROGRESS như [bản 09:50](https://github.com/khoa412729/Fundamentals/blob/1074bbc/agent-harness/operational/POCO-PRE-UXUI.md#current-state), trừ A+B ở trên; ACC đã ra khỏi kế hoạch.
- **Mục tiêu cuối (chủ dự án, 22/12):** một trợ lý như ChatGPT hoặc Claude chạy trong máy không cần mạng, dùng được máy như qua Remote Desktop Commander; việc này thuộc giai đoạn 5 của lộ trình.
- **G:** ba bước đã cài và [kiểm tra trên máy](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Command-and-State-Proposal.md#result): mỗi lệnh có một bản mô tả, năm từ kết quả kèm mã lỗi ngắn, và một báo cáo sẵn sàng dùng chung.
  - Đèn trên màn hình chính nay chuyển vàng khi mới kết nối được một phần hoặc đang nối lại.
- **Gỡ giới hạn:** [cả phần Debian và phần trong app](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Removed-Restrictions.md) đã gỡ, đã cài và chạy đạt trên máy lúc máy khóa.
  - Tiếp tục một kế hoạch bị dừng nay chạy lại bước chưa rõ kết quả, nên xem màn hình trước khi tiếp tục nếu bước đó gửi hoặc xóa gì.
  - Còn mở: phép thử mất kết nối `device_transport.py` hỏng một lần ngay sau khi cài, rồi đạt 3/3; chưa rõ nguyên nhân.
- **H:** [nghiệm thu trên máy](https://github.com/khoa412729/POCO/blob/main/docs/acceptance/2026-12-22-Clean-Foundation-Acceptance.md) đã đóng: kết nối, Debian, tệp, ứng dụng chạy nền, khôi phục và một kế hoạch 16 bước đều đạt.
  - Gõ chữ qua kết nối bàn phím chỉ được trên màn hình đang dùng, vì Android chỉ giao bàn phím cho một màn hình; trên màn hình nền thì điền chữ trực tiếp, đã đạt.
- **Tiếp theo:** chủ dự án quyết định phần còn lại của C, D, E, F hay chuyển sang giai đoạn 2; tới giai đoạn 5 thì thử Gemma 4 E4B.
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
