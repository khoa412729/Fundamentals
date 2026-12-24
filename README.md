# Personal AI Knowledge & Skills

**Codex và Claude Code** cùng dùng [AGENTS.md](AGENTS.md). Xem [hướng dẫn tiếp quản](agent-harness/operational/PEER-CODING.md) để kiểm tra môi trường và khôi phục công việc khi đổi lượt.

**POCO (điện thoại):** [trạng thái, bước tiếp theo và nơi để mọi thứ](agent-harness/operational/POCO-PRE-UXUI.md).

**Điều phối chung / Resume:** [Persistent Project Governance — portfolio, backlog, decisions and handover](agent-harness/operational/PORTFOLIO.md). Read this current work index first when switching chats. Live status and authorization must be verified separately. Historical sections below are not current telemetry.

**Current operational entry:** [Personal AI OS v3.2 — Production Adoption](agent-harness/production/README.md) — PASS_LIMITED_SCOPE; four scoped host-operated adoption paths using v3.1 runtime. [Acceptance](agent-harness/production/acceptance-v3.2.0.json).

Kho tài liệu dành cho ngữ cảnh AI có thể chuyển giao, tri thức nghiệp vụ và thư viện kỹ năng.

| Miền | Điểm vào | Nội dung | Trạng thái |
| --- | --- | --- | --- |
| Context Engineering | [Portable AI Context](portable-ai-context/README.md) | Hồ sơ ngữ cảnh, cognitive model, phương pháp nghiệp vụ, tri thức dự án | v0.6; chưa xác nhận hiệu quả chuyển giao đa model |
| Skill Engineering | [AI Skills](ai-skills/README.md) | Anthropic Skills, OpenAI Skills (legacy), OpenAI Plugins | Upstream được ghim bằng submodule; chưa cài đặt/chạy thử |

## Roadmap

**One ACC — canonical entry:** [ACC current state and rev26 operational acceptance](automation/CURRENT.md) · [read-only status CLI](automation/status.mjs). As of 2026-12-15, ACC v1.1.12 rev26 is in maintenance after scoped production acceptance; use fresh telemetry for live status. Worker, host integration, adapter and deployment revisions are component identifiers, not independent ACC projects. Historical milestones below are not current production state.

[Integrated roadmap](ROADMAP.md) · [ACC](automation/ROADMAP.md) · [Personal AI OS](agent-harness/ROADMAP.md). Independent version tracks; future milestones are planning only.

## Cấu trúc

```text
/
├── AGENTS.md
├── README.md
├── ROADMAP.md
├── .gitmodules
├── portable-ai-context/
│   ├── README.md
│   ├── CONTEXT.md
│   ├── 02_cognitive_model/
│   ├── 04_methodologies/
│   └── 06_projects/
├── ai-skills/
│   ├── README.md
│   ├── local/            (skill tự viết: POCO, điều khiển thiết bị, biên tập tiếng Việt…)
│   ├── anthropic/        (submodule)
│   ├── openai-legacy/    (submodule, deprecated upstream)
│   └── openai-plugins/   (submodule)
├── agent-harness/        (Personal AI OS)
│   └── operational/      (danh mục dự án, kế hoạch POCO, cách đổi lượt)
└── automation/           (ACC)
```

## Các dự án đã chuyển

Simulation Engineering và UI Experiments đã được chuyển nguyên trạng sang [Sandbox](https://github.com/khoa412729/Sandbox), branch main:

- [Sandbox Core](https://github.com/khoa412729/Sandbox/tree/main/sandbox-core)
- [UI Experiments](https://github.com/khoa412729/Sandbox/tree/main/demos)
- [NEXUS](https://github.com/khoa412729/Sandbox/blob/main/nexus.html)
- [PROMETHEUS](https://github.com/khoa412729/Sandbox/blob/main/prometheus.html)

Migration: 47 file được đối chiếu Git blob SHA và mode tại [commit đích](https://github.com/khoa412729/Sandbox/commit/85fc1cb123166c3820b77f38e6f335f15292464d). Bản gốc vẫn có trong [lịch sử repo](https://github.com/khoa412729/1/tree/2115d159d397e898948fea2f09e499c93a60db43). Không đồng nghĩa kiểm thử runtime.

## Quy ước bảo trì

- Nạp ngữ cảnh theo nhiệm vụ; chỉ mở module cần thiết. Không xuất toàn bộ hồ sơ cá nhân mặc định.
- Giữ nguyên giấy phép, nguồn và commit upstream của submodule; kiểm tra trước khi cài hoặc chạy script.
- Mỗi tài sản có một vị trí nguồn chính; liên kết thay vì sao chép.
- Không commit credential, API key hoặc hồ sơ học sinh. Giữ tài liệu riêng tư trong kho private. Kiểm tra quyền truy cập thực tế trước khi xuất bản.
- Dự án thử nghiệm và mô phỏng mới thuộc Sandbox; tài sản tri thức và skill tái sử dụng thuộc repo này.

## Automation

- [AI Command Center — one system](automation/CURRENT.md) — current release identity from [manifest](automation/release.json); historical acceptance retained in [ACC roadmap](automation/ROADMAP.md). No standing dispatch authority.

## Chat-first agent harness

- [Agent Harness v0.7](agent-harness/README.md) — accepted single-turn POC.
- [Persistent Goal Engine v0.8](agent-harness/persistent-goals/README.md) — accepted within the user-initiated cross-conversation POC scope. [Roadmap](agent-harness/ROADMAP.md). Resume: `PGE resume khoa412729/Fundamentals`.

- [Multi-Workflow Orchestration v0.9](agent-harness/orchestration/README.md) — cooperative serial multi-goal POC; resume: `MWO resume khoa412729/Fundamentals`.

- [Unified Personal Agent Harness v1.0](agent-harness/unified/README.md) — unified Chat-first protocol and bounded optional ACC read-only adapter; resume: `UPAH resume khoa412729/Fundamentals`.

- [Workflow Self-evaluation & Improvement v1.1](agent-harness/improvement/README.md) — pinned incident evaluation, regression checks and staged human-approved improvement; no automatic policy adoption.

- [Resource & Token Optimization v1.2](agent-harness/resource/README.md) — measured scoped immutable reads and context bytes; provider token savings unverified; opt-in POC.


v1.3 Experience Reuse: [acceptance](agent-harness/experience/acceptance-v1.3.0.json). Opt-in, three pinned patterns; trusted adapter required.

- [Adaptive Personal AI System v2.0](agent-harness/adaptive/README.md) — opt-in bounded three-domain read-only POC; [acceptance](agent-harness/adaptive/acceptance-v2.0.0.json).

- [Operational Integration v2.1](agent-harness/operational/README.md) — opt-in common operational ledger and three bounded read-only workflows; [acceptance](agent-harness/operational/acceptance-v2.1.0.json).

- [Continuous Learning v2.2](agent-harness/learning/README.md) — verified observations and staged improvement; no production policy adoption. [Acceptance](agent-harness/learning/acceptance-v2.2.0.json).

- [Autonomous Operations v2.3](agent-harness/autonomous/README.md) — bounded user-activated recovery, [acceptance](agent-harness/autonomous/acceptance-v2.3.0.json).

- [Personal AI Operating System v3.0](agent-harness/personal-os/README.md) — unified bounded dispatch and common ledger; 400 executed checks; no native background runtime.

- [Personal AI OS v3.1 Runtime Integration](agent-harness/runtime/README.md) — two verified live ACC workflows, 119 native CI checks; existing Apps Script release and registry preserved. No automatic Chat activation.

- [Personal AI OS v3.2 — Production Adoption](agent-harness/production/README.md): four delivered artifacts, one live health workflow, 142 native CI checks; existing runtime and registry preserved.


## v0.9.0 — registered orchestration accepted

Revision 12; first daily review COMPLETED 3/3, bootstrap 3/3, 9/9 offline evidence checks. [Acceptance](automation/orchestration/acceptance.json). Existing monitor and trigger retained; no dispatch. Pending admission not directly captured; circuit and recovery fault cases fixture-tested.


## ACC v1.0.0 — reliability release (runtime acceptance open)

Revision 13; guarded CD source readback PASS, worker RUN and Reliability ON read back from existing workbook. Three runtime smoke commands submitted; archive/health and 24-hour soak acceptance require observed worker receipts. [Reliability runbook](automation/reliability/README.md) · [Checkpoint](automation/reliability/checkpoint.json) · [Acceptance](automation/reliability/acceptance.json).


Revision 13. Guarded CD exact source readback PASS; live VERSION/PING/WF_SYSTEM_CHECK 3/3, archive movement (6 rows), all 14 captured receipts verified, historical 12/12 preserved, independent replay 8/8. Functional PASS_LIMITED_SCOPE; first live transient diagnosis recorded, recovery and runtime incremental audit open. Soak started with an exception; 24h acceptance not granted. [Acceptance](automation/reliability/acceptance.json).


**v1.0 functional closure:** next-slot monitor recovery SUCCESS/SUCCESS and runtime full-chain audit verified; exception inbox NONE. Original soak window preserved with one exception. PASS_LIMITED_SCOPE (no same-slot retry, forced live crash or 24h reliability claim).

## Local reusable skill extensions

- [Vietnamese professional editing](ai-skills/local/vietnamese-professional-editing/SKILL.md) — task-scoped post-draft editing for Vietnamese professional and school documents; preserves IELTS and research standards.
- [Ecosystem consolidation audit](ai-skills/ECOSYSTEM-AUDIT-20261212.md).
