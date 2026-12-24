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

- **Cập nhật:** 24/12/2026 16:58 ICT (UTC+7), Claude Code, sau khi cài phần Debian của giai đoạn 4; chi tiết ở [bàn giao](https://github.com/khoa412729/POCO/blob/main/docs/rebirth.md#current-handoff).
- **SHA:** POCO main `cdfa886` ([#60](https://github.com/khoa412729/POCO/pull/60)), rebirth `eb3c83e`; không có PR nào đang mở.
- **Đang cài:** AI Connector 5.3.2-poco/133 từ `eb3c83e`, cài lúc 12:54 ngày 24/12; runtime trong Debian khớp 79/79 tệp.
- **A, B, G, H:** xong từ 22/12; xem [bản đồ runtime](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Runtime-Map.md), [lệnh và trạng thái](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Command-and-State-Proposal.md#result) và [nghiệm thu](https://github.com/khoa412729/POCO/blob/main/docs/acceptance/2026-12-22-Clean-Foundation-Acceptance.md).
- **C:** đã xóa khoảng 774 MB bản trùng, 6,1 GB APK cũ và mảnh model, rồi thêm 3,9 GB APK và bộ nhớ đệm chiều 24/12; đường build vẫn chạy trọn.
- **D:** cả tám thành phần dùng chung đã chạy thật trên 26 tệp thường.
- **E:** tên NOVA đã hết trong script build và hướng dẫn; README liệt kê các định danh cũ phải giữ.
- **F:** đã sửa lỗi báo mất điện thoại khi ADB rớt lúc bắt tay, và không còn lỗi mở nào khác.
  - Kết nối tới Debian đứt khi điện thoại đổi mạng, còn Debian vẫn chạy; lệnh đang dở khi đó báo `COMMAND_OUTCOME_UNKNOWN`, nên xem kết quả trước khi chạy lại.
  - Mở Terminal bằng biểu tượng riêng của nó vẫn có thể làm Debian tắt, nên mở từ AI Connector.
- **Chủ dự án đã quyết:** giữ mọi guard của Android, gỡ mọi rào chặn runtime POCO tự thêm, và không thêm cơ chế bảo vệ mới nếu chưa hỏi.
- **Chủ dự án chọn ngày 24/12:** giữ tên runner `NOVA-POCO`, xóa APK của 20 bản cũ, xóa các mảnh rời của model 1.7B, và hoãn việc báo lời gọi trùng tới giai đoạn 5.
- **Giai đoạn 2:** xong ngày 24/12; chủ dự án đã nhận bản 132 và 133, và ba bài kiểm tra `device_ui.py`, `device_console.py`, `device_geometry.py` đã đạt trên máy, ở [#53](https://github.com/khoa412729/POCO/pull/53). Màn hình chính mới (khảm trai trên nền ngọc lục bảo, có tiếng và rung) đã cài, ở [#43](https://github.com/khoa412729/POCO/pull/43).
  - Bản 132 đã cài, ở [#45](https://github.com/khoa412729/POCO/pull/45): mọi trang nói rõ đang chạy gì, chọn được tiếng, font tiêu đề mới, bỏ các mục demo.
  - Bản 133 đã cài, ở [#48](https://github.com/khoa412729/POCO/pull/48): cảnh khảm trai nghỉ khi để yên để đỡ tốn pin (đo trên máy: trung bình 32,7 khung hình/giây), icon app mới. Đạt 173 kiểm tra và lint.
  - Đo trên máy ngày 24/12: đủ 120 khung hình mỗi giây, không rớt khung nào trong 36.237 khung.
  - Việc chạy qua `job_run` nay nhận thêm tên việc và bên gửi (`title`, `sender`, không bắt buộc).
- **Nghiên cứu AI trên máy:** tạm dừng từ 22/12; xem [bản tổng kết](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md).
- **Giai đoạn 3:** xong ngày 24/12; chủ dự án chọn cách A và B, cả hai đã chạy, không phải cài lại app.
  - Claude Remote Control chạy thường trực trong Debian, chủ dự án mở phiên "POCO" ngay trong app Claude. Từ đó với được Android mà không cần Desktop Commander.
  - Nút cứu hộ [POCO rescue](https://github.com/khoa412729/POCO/actions/workflows/poco-rescue.yml) trên GitHub: xem tình trạng, khởi động lại Claude Remote Control hoặc Desktop Commander.
  - Mất mạng 12 phút, khởi động lại hay bị giết ngang đều nối lại đúng phiên cũ; số liệu ở [kết quả](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result).
  - Chủ dự án dùng thử lúc 14:55 khi Desktop Commander đang tắt: phiên "POCO" đọc được màn hình, mở Cài đặt ở màn hình phụ rồi bật lại Desktop Commander. Phiên mới giờ chạy chế độ Auto, không còn hỏi gần như từng lệnh.
  - Khởi động lại Debian (15:49) và đổi Wi-Fi thật (15:41 đến 15:58) đều giữ đúng phiên cũ. Khi không có Wi-Fi, ADB tắt nên phiên trong Debian không điều khiển được Android; lúc đó chỉ Desktop Commander làm được.
- **Giai đoạn 4:** đang làm. Chiều 24/12 chủ dự án chọn cách A và B; số liệu ở [kết quả](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-4-Persistent-Execution-Survey.md#result).
  - B xong: Debian bật lại thì mỗi việc dở dang ghi rõ là bị đứt, chỉ việc có đánh dấu mới tự chạy lại. Đã thử bằng một lần tắt Debian thật lúc 16:54.
  - A xong phần Debian: lệnh chạy bằng `poco-job` có sổ ghi, rớt kết nối vẫn chạy tiếp và lấy lại được kết quả.
  - A phần app: lệnh gửi từ Android tự nối lại khi rớt. Mã đã gộp vào `main` thành bản 5.3.3, chưa cài; chạy thử trên điện thoại bằng bản tạm, cắt kết nối hai lần vẫn nhận đủ.
- **Tiếp theo:** hỏi chủ dự án rồi cài 5.3.3, sau đó chạy một lệnh 10 phút trong lúc đổi Wi-Fi sang 4G rồi về lại. Đạt thì khép giai đoạn 4. Vẫn hỏi một lần trước mỗi lần cài.
- **Lưu ý:** push thay đổi ngoài tài liệu lên `rebirth` sẽ cài APK.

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
Finish NOVA -> POCO across active app text, CLI, runner and infrastructure names, npm/embedded packages, release/build environments and configuration, workspace, documentation, notifications and scripts; handle obsolete offline enrollments through supported authorized mechanisms. Inventory remaining references, not blind string replacement. Preserve historical receipts and Git history; migrate identifiers only with consistent readers/writers and continuity of signing/package identity, enrollment, credentials and private data. Keep compatibility where genuinely needed and document it. No need to erase historic spelling. Application, repo, active RDC and primary CLI already renamed; runner display registration, other active names and cross-runtime contract remain incomplete.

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
| 2. UX/UI Overhaul | **DONE** 24 December | New home screen, inner pages, sounds, fonts and icon are installed (5.3.0 to 5.3.2) and accepted by the owner; the three device tests for them pass on the phone ([#53](https://github.com/khoa412729/POCO/pull/53)) |
| 3. RDC Independence | **DONE** 24 December | Two ways in work without Desktop Commander: Claude Remote Control as a service in Debian, and a [rescue button](https://github.com/khoa412729/POCO/actions/workflows/poco-rescue.yml) on GitHub. Desktop Commander stays as the way in that survives a stopped Debian. [Result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-3-Remote-Access-Survey.md#result). The owner's own use with Desktop Commander off, a Debian restart and a real Wi-Fi change all passed. Without Wi-Fi, Desktop Commander is still the only way to Android |
| 4. Reliability & Persistent Execution | IN PROGRESS since 24 December, the owner chose A and B | Commands in Debian run as jobs with a stored result, and Debian marks at its start what a stop cut off; both are installed and seen working. Commands from Android use the same in 5.3.3, merged and not installed. Left: install it, then a ten-minute command through a real network change. [Survey and result](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-24-POCO-Phase-4-Persistent-Execution-Survey.md#result) |
| 5. Native Intelligence & Adoption | PAUSED since 22 December | [Research summary](https://github.com/khoa412729/POCO/blob/main/docs/audits/2026-12-22-POCO-Local-Intelligence-Summary.md): local models run offline, but none has finished a task across several apps. Next there: try Gemma 4 E4B (3.5 GB; ask the owner first) |

This supersedes the POCO-only maintenance disposition from 2026-12-15 and previous phase 1/2 ordering. Zenny and ACC retain their independently established directions. Existing defects in scope may be fixed now; do not expand into full future phases without owner direction.

## Discovery and handover
Agents working on POCO should read this plan from the Fundamentals portfolio, inspect current source and live state, resume outstanding work and record verified results with evidence links. Planning rows are not queued jobs and must not be inserted as fake runtime receipts. The plan itself grants no extra permissions, starts no autonomous model session and does not imply all AI clients automatically load repository context.
