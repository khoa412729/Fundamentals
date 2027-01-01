# Personal AI Knowledge & Skills

**Codex và Claude Code** cùng dùng [AGENTS.md](AGENTS.md). Xem [hướng dẫn tiếp quản](agent-harness/operational/PEER-CODING.md) để kiểm tra môi trường và khôi phục công việc khi đổi lượt.

**POCO (điện thoại):** [trạng thái, bước tiếp theo và nơi để mọi thứ](agent-harness/operational/POCO-PRE-UXUI.md).

**Điều phối chung / Resume:** [Persistent Project Governance — portfolio, backlog, decisions and handover](agent-harness/operational/PORTFOLIO.md). Read this current work index first when switching chats. Live status and authorization must be verified separately. Historical sections below are not current telemetry.

**Current operational entry:** [Personal AI OS v3.2 — Production Adoption](agent-harness/production/README.md) — PASS_LIMITED_SCOPE; three scoped host-operated adoption paths using v3.1 runtime. [Acceptance](agent-harness/production/acceptance-v3.2.0.json).

Kho tài liệu dành cho ngữ cảnh AI có thể chuyển giao, tri thức nghiệp vụ và thư viện kỹ năng.

| Miền | Điểm vào | Nội dung | Trạng thái |
| --- | --- | --- | --- |
| Context Engineering | [Portable AI Context](portable-ai-context/README.md) | Hồ sơ ngữ cảnh, cognitive model, phương pháp nghiệp vụ, tri thức dự án | v0.6; chưa xác nhận hiệu quả chuyển giao đa model |
| Skill Engineering | [AI Skills](ai-skills/README.md) | Kỹ năng nội bộ và nguồn upstream | Dùng theo tác vụ, kiểm tra nguồn trước khi cài |

## Roadmap

[Lịch sử dự án](https://github.com/khoa412729/Fundamentals/blob/a8e930851773ac0743490fd3d6104a7c100e29de/README.md)

[Integrated roadmap](ROADMAP.md) · [Personal AI OS](agent-harness/ROADMAP.md). Independent version tracks; future milestones are planning only.

## Cấu trúc

- [Chỉ dẫn chung](AGENTS.md) → [tiến độ hiện tại](agent-harness/operational/PORTFOLIO.md#current-progress) → hồ sơ dự án. Khi đổi phiên, dùng [§5](agent-harness/operational/PORTFOLIO.md#5-handover--resume-protocol).
- [Kỹ năng nội bộ](ai-skills/local/) và [ngữ cảnh dùng chung](portable-ai-context/) được nạp theo yêu cầu.
- [Zenny](agent-harness/personal-os/devices/ZENNY.md#operational-baseline) và [POCO](agent-harness/operational/POCO-PRE-UXUI.md#current-state) có vòng phát hành riêng. Đối chiếu phiên bản đã cài trước khi dùng.
- [Rift Suite](https://github.com/khoa412729/Rift-suite) và [Sandbox](https://github.com/khoa412729/Sandbox) giữ mã và quyết định sản phẩm. [Hồ sơ di chuyển](https://github.com/khoa412729/Fundamentals/blob/26a616aea291ad3c8a7ed2c060e252ea76b401fb/README.md) lưu bằng chứng cũ.

## Quy ước bảo trì

- Nạp ngữ cảnh theo nhiệm vụ; chỉ mở module cần thiết. Không xuất toàn bộ hồ sơ cá nhân mặc định.
- Giữ nguyên giấy phép, nguồn và commit upstream của submodule; kiểm tra trước khi cài hoặc chạy script.
- Mỗi tài sản có một vị trí nguồn chính; liên kết thay vì sao chép.
- Không commit credential, API key hoặc hồ sơ học sinh. Giữ tài liệu riêng tư trong kho private. Kiểm tra quyền truy cập thực tế trước khi xuất bản.
- Dự án thử nghiệm và mô phỏng mới thuộc Sandbox; tài sản tri thức và skill tái sử dụng thuộc repo này.

## Chat-first agent harness

Dùng [Personal AI OS](agent-harness/personal-os/README.md) và [sổ vận hành](agent-harness/operational/README.md) cho công việc đã đăng ký. Khi cần khôi phục, đối chiếu [mục tiêu bền vững](agent-harness/persistent-goals/README.md) và [receipt](agent-harness/autonomous/README.md). Xem [Usage Economy](agent-harness/resource/README.md) cho cách đọc theo phạm vi và [lịch sử nghiệm thu](agent-harness/ROADMAP.md#version-roadmap) cho các mốc cũ.

## Local reusable skill extensions

- [Vietnamese professional editing](ai-skills/local/vietnamese-professional-editing/SKILL.md) — task-scoped post-draft editing for Vietnamese professional and school documents; preserves IELTS and research standards.
- [Ecosystem consolidation audit](ai-skills/ECOSYSTEM-AUDIT-20261212.md).
