# Personal AI Laboratory

Kho làm việc riêng tư cho các thử nghiệm AI, ngữ cảnh có thể chuyển giao, thư viện kỹ năng và mô phỏng. Mỗi nhóm là một miền độc lập; không giả định chúng đã được tích hợp thành một hệ thống chạy chung.

## Bắt đầu từ đây

| Miền | Điểm vào | Nội dung | Trạng thái |
| --- | --- | --- | --- |
| Context Engineering | [Portable AI Context](portable-ai-context/README.md) | Hồ sơ ngữ cảnh, cognitive model, phương pháp nghiệp vụ, tri thức dự án | Tài liệu v0.6; chưa xác nhận hiệu quả chuyển giao đa model |
| Skill Engineering | [AI Skills](ai-skills/README.md) | Anthropic Skills, OpenAI Skills (legacy), OpenAI Plugins | Upstream được ghim bằng submodule; chưa cài đặt/chạy thử |
| Simulation Engineering | [Sandbox Core](sandbox-core/README.md) | Kernel JavaScript, giao thức GM, benchmark, playtest | v2.4.1 theo README; xem roadmap và bằng chứng kiểm thử lưu trong repo |
| UI Experiments | [Demo catalog](demos/README.md) | NEXUS, PROMETHEUS | HTML prototype; chưa kiểm thử runtime trong lần tổ chức repo này |

## Cấu trúc

```text
/
├── README.md
├── .gitmodules
├── portable-ai-context/
│   ├── README.md
│   ├── CONTEXT.md
│   ├── 02_cognitive_model/
│   ├── 04_methodologies/
│   └── 06_projects/
├── ai-skills/
│   ├── README.md
│   ├── anthropic/        (submodule)
│   ├── openai-legacy/    (submodule, deprecated upstream)
│   └── openai-plugins/   (submodule)
├── sandbox-core/
│   ├── README.md
│   ├── ROADMAP.md
│   ├── *.mjs / *.test.mjs
│   ├── domain documentation (*.md)
│   └── benchmarks/
├── demos/
│   └── README.md         (catalog)
├── nexus.html            (standalone demo, original path)
└── prometheus.html       (standalone demo, original path)
```

Hai HTML giữ tại root để bảo toàn các URL, bản tải xuống và tránh thay đổi đường dẫn lưu trữ cục bộ của NEXUS. Thư mục demos là danh mục điều hướng, không chứa bản sao mã nguồn.

## Làm việc với repo

- Nạp ngữ cảnh theo nhiệm vụ, chỉ mở những module thực sự cần thiết. Xem [Context index](portable-ai-context/README.md).
- Dùng [Skills index](ai-skills/README.md) để đọc và tải tài nguyên upstream. Submodule không tự động cài đặt skill hay cấp quyền chạy script.
- Với mô phỏng, bắt đầu từ [Sandbox Core](sandbox-core/README.md), [roadmap](sandbox-core/ROADMAP.md) và [benchmark evidence](sandbox-core/benchmarks/README.md). Không diễn giải kết quả lưu sẵn là một lần chạy kiểm thử mới.
- Với UI, chọn [demo](demos/README.md), tải HTML gốc và mở trên trình duyệt tương thích.

## Quy ước bảo trì

1. Mỗi tài sản có một vị trí nguồn chính; liên kết thay vì sao chép.
2. Giữ các đường dẫn hiện hữu, trừ khi có kế hoạch migration và kiểm tra tham chiếu.
3. Tách tài liệu thiết kế, code thực thi, kiểm thử và bằng chứng chạy thực tế.
4. Không đổi nội dung, giấy phép hoặc commit upstream của submodule khi chỉ thực hiện dọn repo.
5. Repo chứa ngữ cảnh cá nhân; giữ riêng tư, không công khai hoặc chuyển toàn bộ context cho dịch vụ khác một cách mặc định. Không commit credential, API key hoặc hồ sơ học sinh.
6. Dự án mới nên có thư mục riêng và README ghi mục tiêu, entry point, dependencies, trạng thái kiểm thử.

Lần tổ chức này chỉ bổ sung các mục lục và quy ước; không sửa nội dung các tài sản gốc, không deploy và không chạy code.
