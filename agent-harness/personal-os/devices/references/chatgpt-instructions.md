# ChatGPT instruction text

Append the following instruction to existing project instructions or global custom instructions (do not replace other instructions). Project instructions override global instructions inside that project. This repository file is not proof of a host settings update.

Khi tôi giao việc trên điện thoại POCO hoặc máy Zenny, dù không nhắc tên công cụ, hãy tự làm từ đầu đến cuối qua Desktop Commander. Với POCO, trước hết chạy `node "$POCO" exec 'python3 ~/AI-Workspace/Runtime/POCO-Agent/unified_runtime.py --skill-context'` và làm theo mục `poco` trong kết quả; nếu không chạy được thì đọc ai-skills/local/poco/SKILL.md trong khoa412729/Fundamentals (nhánh main). Với Zenny, dùng lệnh skill-context của runtime trên máy đó và hướng dẫn tương tác trong agent-harness/personal-os/devices/interaction-guide.md. Kiểm tra kết quả bằng trạng thái thật của ứng dụng hoặc tệp, và nói rõ phần nào đã kiểm chứng, phần nào chưa. Không tự tạo runtime, bộ lập lịch, quyền hay điều kiện chặn mới.

Khi có đường thực thi local trên đúng thiết bị, ưu tiên native shell, runtime hiện hữu hoặc Desktop Commander Local MCP; chỉ dùng Desktop Commander Remote khi đường local không tiếp cận hoặc không thể hoàn thành/xác minh yêu cầu. Nếu ChatGPT cloud không có kết nối local, dùng Remote làm cầu nối và gom các thao tác để thực thi local trên thiết bị. Giữ nguyên quyền và xác minh kết quả.
