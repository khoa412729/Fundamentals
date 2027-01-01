# Khôi phục ngoại tuyến một tập tệp đã chọn

Áp dụng khi mất nguồn làm việc, mất kết nối hoặc cần quay lại trước một đợt sửa nhầm. Chỉ dùng cho **tệp không bí mật đã xét riêng**. ZIP lưu nguyên văn cả tên và nội dung. Không sao lưu phiên đăng nhập, thông tin xác thực, hồ sơ trình duyệt hoặc khóa. Không gửi ZIP cho dịch vụ khác.

## Chuẩn bị khi máy còn đáng tin

1. Chọn thư mục riêng do chủ sở hữu kiểm soát, ngoài Git và ngoài vùng đồng bộ đang sửa. Kiểm quyền đọc và ghi trên phương tiện đích. Nếu có ổ rời, ngắt nó sau khi xác minh. Bản sao cùng máy, tài khoản hoặc quyền ghi vẫn có thể mất cùng lúc.
2. Lưu riêng hướng dẫn này và ba tệp cùng thư mục từ một revision đã xét gồm `asset_receipt.py`, `instruction-receipt.py`, `git-copy-receipt.py`. Giữ SHA-256 của từng tệp ở nguồn độc lập từ trước sự cố. Đối chiếu bằng công cụ sẵn có như `Get-FileHash` hoặc `sha256sum` trên máy sạch. Dùng thư mục mới, không mang theo cache Python hay cấu hình cũ. Lấy Python 3.10+ từ nguồn chính thức và kiểm nguồn cài. Cả ba tệp đều cần tin cậy trước khi chạy.
3. Tạo bản sao từ checkout công cụ đã kiểm, có Node để chạy bộ phát hiện dữ liệu nhạy cảm. Ghi một tên mới cho mỗi thế hệ. Giữ phần đang sửa và phần đã commit riêng khi cần cả hai. Không lấy mốc tin cậy từ cùng bộ ZIP và biên nhận sau sự cố.

Ví dụ dùng shell cục bộ. Đặt `TOOL` là đường dẫn đến `asset_receipt.py`, `WORK` là nơi chứa bản đang soạn, `VAULT` và `RECORDS` là hai nơi lưu riêng đã có. Giữ đường dẫn, tham số, lịch sử lệnh và biên nhận cục bộ.

```sh
python3 -I -S -B "$TOOL" backup "$WORK" lesson.txt notes/checkpoint.json \
  --archive "$VAULT/work-01.zip" --receipt "$RECORDS/work-01.json"
```

Tên tệp tương đối với nguồn. Chọn từng tệp thường, kể cả tệp chưa theo dõi. Không duyệt thư mục tự động. Để giữ bản DOCX, XLSX hoặc PDF không bí mật mà chủ sở hữu đã kiểm riêng, thêm `--document lesson.docx "$DOC_SHA256"` thay cho tên tương ứng. Tệp phải khớp byte và dấu định dạng cơ bản. Trường `opaque` đếm những tệp không kiểm được nội dung. Kiểm tra này không phát hiện macro, liên kết ngoài hay dữ liệu nhúng. Không dùng để đưa tệp qua bước xét công bố. Tệp bị đánh dấu nhạy cảm vẫn bị từ chối.

Có thể lưu một bộ công cụ từ checkout Git đầy đủ. Dùng `REPO` là gốc Fundamentals và `PIN` là commit đầy đủ đã đối chiếu. Tùy chọn này đọc các blob tại commit, bỏ qua sửa đổi trên đĩa. Mẫu tối thiểu phục hồi một công cụ đọc log và một công cụ bàn giao.

```sh
python3 -I -S -B "$TOOL" backup "$REPO" \
  agent-harness/resource/observation-receipt.py \
  agent-harness/personal-os/devices/zenny/portable_handoff.py \
  agent-harness/resource/OFFLINE-RECOVERY.md --pin "$PIN" \
  --archive "$VAULT/tools-01.zip" --receipt "$RECORDS/tools-01.json"
```

Sau khi lưu, kiểm SHA-256 toàn ZIP và ghi giá trị `archive_sha256` đã đối chiếu cùng định danh thế hệ ở nơi không cùng quyền ghi. Giữ riêng thông tin cách mở phương tiện nếu có mã hóa ổ. Không đưa khóa vào biên nhận. Đồng hồ máy có thể sai. So thời điểm và revision với nguồn thứ hai nếu thứ tự quyết định việc quay lui. Thiếu mốc độc lập thì chưa đủ căn cứ tin bản sao. Nếu bị ngắt trước khi ghi mốc, giữ nguyên kết quả dở và đối chiếu với nguồn đáng tin trước khi tạo thế hệ mới.

## Khi cần cứu dữ liệu

Cách ly nguồn đồng bộ lỗi và bảo vệ bản còn tốt. Trên máy sạch, làm bước kiểm công cụ bên trên trước. Đặt `TOOL` đến bản đã kiểm, `ZIP` đến thế hệ cần dùng, `ANCHOR` đến giá trị SHA-256 đã lưu độc lập, `NEW` đến thư mục **chưa tồn tại** dưới thư mục riêng có sẵn. Các lệnh này chỉ cần Python và bộ ba tệp. Trên Windows có thể dùng `py -3` thay cho `python3` và đường dẫn PowerShell tương ứng.

```sh
python3 -I -S -B "$TOOL" verify-backup "$ZIP" --expected "$ANCHOR"
python3 -I -S -B "$TOOL" restore "$ZIP" --expected "$ANCHOR" --destination "$NEW"
python3 -I -S -B "$TOOL" verify-backup "$ZIP" --expected "$ANCHOR" --destination "$NEW"
```

- `archive_verified` xác nhận byte và cấu trúc. `tree_verified` xác nhận thêm đủ tệp ở đích, không có tệp thừa, từng byte đọc lại khớp. Không chạy bất kỳ tệp nào trong ZIP. Kết quả chỉ phản ánh lúc kiểm.
- Nếu bị ngắt sau khi tạo đích, dùng lệnh cuối để đối chiếu. Nếu thiếu, sai hoặc có chỉnh sửa mới, giữ nguyên thư mục đó, phục hồi sang tên mới và so phần sửa thủ công. Nếu hỏng bản mới, quay về ZIP trước với đúng mốc của nó. Không tự chép đè, nối đồng bộ, gửi lại hoặc tự khôi phục phiên.
- Mở bản dữ liệu đã xét bằng ứng dụng đáng tin khi an toàn. Kiểm ô trống, công thức, văn bản và bố cục. Thử lưu sang tên khác rồi mở lại. Với bộ công cụ, đối chiếu thêm mã nguồn và phiên bản trước khi chạy bài thử như `observation-receipt.py inspect` trên log giả. Khi kết nối lại, đối chiếu công việc đã ghi, phiên bản đích, quyền và người nhận trước thao tác có hiệu ứng.
- Đo riêng thời gian từ gián đoạn đến mốc dữ liệu khôi phục được và từ phát hiện đến khi mở, sửa, lưu thành công. `age_seconds` chỉ là tuổi ảnh tính theo đồng hồ địa phương, trả `unknown` nếu giờ đảo. `elapsed_seconds` chỉ đo lệnh hiện tại.

Công cụ giữ tập đã chọn trong RAM, phù hợp với từng nhóm nhỏ. Không giữ ACL, thời gian tệp, cờ thực thi, lịch sử Git hay quyền đám mây. Phạm vi này không bao gồm dựng lại hệ điều hành, giải mã ổ, xác minh nhà phát hành, kết nối thật giữa hai thiết bị hay bảo vệ trước tiến trình độc hại cùng quyền đang sửa thư mục. Không thao tác trong thư mục có người ghi đồng thời.
