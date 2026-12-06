# UI Experiments

Danh mục hai HTML prototype độc lập. Mã nguồn chính giữ nguyên tại root để bảo toàn các liên kết và tránh thay đổi đường dẫn lưu trạng thái cục bộ của NEXUS. Không có bản sao thứ hai.

| Prototype | Source | Features observed in source |
| --- | --- | --- |
| NEXUS — Adaptive Workspace | [nexus.html](../nexus.html) | Undo/redo, workspace composition, link/fuse, Run & QA, X-Ray, import/export, localStorage |
| PROMETHEUS — Computational Substrate | [prometheus.html](../prometheus.html) | Step/run, evolving ecosystem, GPU option, compiler validation/X-Ray, capture/restore, numerical tests, import/export |

## Open locally

Tải HTML từ GitHub hoặc clone repo, mở tệp gốc bằng trình duyệt. Repo là private; GitHub Pages không được bật tại thời điểm kiểm kê. Các tính năng trên là quan sát từ source, chưa được kiểm thử trong trình duyệt ở lần tổ chức này. GPU và storage có thể phụ thuộc trình duyệt/môi trường.

## Future additions

Với demo mới, lưu trong `demos/<demo-name>/` nếu cần nhiều tệp hoặc có dependencies, thêm README và link vào danh mục này. Không di chuyển hai HTML gốc nếu chưa có kế hoạch tương thích URL và state.
