# Personal AI OS — Kiến trúc dùng chung giữa các nhà cung cấp AI

**Đề xuất để owner quyết định · Mốc khảo sát 30/12/2026 (ICT).** [Fundamentals tại 0d73048](https://github.com/khoa412729/Fundamentals/tree/0d73048670dff5e862c2feb758dd193d3938c97d). Khi tiếp tục công việc, đọc [portfolio hiện hành](PORTFOLIO.md) và nguồn của dự án. Báo cáo này chỉ ghi nhận bằng chứng tại mốc khảo sát. Việc xuất bản không mở thêm đợt phát triển hay cấp quyền triển khai.

[Hiện trạng](#baseline) · [Thiết kế](#design) · [Chuyển phiên](#handoff) · [Thiết bị](#devices) · [Realtime](#realtime) · [16 nguồn](#sources) · [Lộ trình](#phases) · [Nghiệm thu](#tests) · [Quyết định](#decisions)

## Kết luận điều hành

Giữ tri thức chung trong Git, để sản phẩm sở hữu trạng thái kỹ thuật và để thiết bị thực hiện những phần việc tự kiểm chứng được. Agent tiếp theo cần tìm được **mục tiêu còn hiệu lực, tác động đã xảy ra và phần việc còn lại**, kể cả khi lượt trước kết thúc đột ngột.

Ưu tiên sửa đường đọc trạng thái và thử bàn giao trên công việc thật. Trên Windows, tiếp tục đo capture 0.2.x song song với công việc native. Chỉ nối thêm client sau khi có thể nhận biết target, xác minh tác động và khôi phục khi mất response. Dùng POCO hiện có trong công việc thực tế. Không yêu cầu mở lại development trên Android.

Thiết kế lấy ChatGPT Plus làm mức sử dụng dài hạn, với Claude và các coding client khi owner có quyền truy cập. Không giả định Pro thường trực, API trả phí, quota vô hạn, cùng bộ công cụ, memory chung hay model chạy liên tục. Owner chọn mục tiêu, ngân sách và thời điểm đổi provider. Agent tự quyết cách làm trong phạm vi đó.

**Cách đọc bằng chứng.** V là kiểm tra trực tiếp source, cây Git hoặc metadata. E là kết quả trong hồ sơ thử nghiệm, chưa chạy lại trên thiết bị trong đợt đánh giá này. U là tuyên bố upstream. I là suy luận kỹ thuật. Các phần thiết kế, lộ trình và tiêu chí nghiệm thu là đề xuất. Quyết định sản phẩm còn mở ở cuối tài liệu.

<a id="baseline"></a>
## 1. Hiện trạng và nguyên nhân gốc

| Phạm vi | Bằng chứng tại mốc khảo sát | Giới hạn khi sử dụng |
|---|---|---|
| Chỉ dẫn chung | V · [AGENTS](../../AGENTS.md) xác lập hai coding peer bình đẳng, [CLAUDE](../../CLAUDE.md) import hướng dẫn chung. [PEER-CODING](PEER-CODING.md) mô tả từng môi trường. | Client chat có thể không tự đọc file. Git không đồng bộ bộ nhớ hay quyền truy cập giữa các tài khoản. |
| Điều phối | V · [Catalog v3.2](../production/catalog.json) định tuyến ba nhóm education, administration và knowledge. [Hồ sơ production](../production/README.md) phân biệt QA, kết quả thực và inventory theo mốc. | PASS_LIMITED_SCOPE. Host chọn phương thức. Danh mục và acceptance lịch sử có thể đếm theo phạm vi khác nhau. |
| Tiến độ | V · [Portfolio §5](PORTFOLIO.md#5-handover--resume-protocol) đã quy định checkpoint, kiểm tra tác động và khôi phục. [Operational](README.md) và [persistent goals](../persistent-goals/README.md) có ledger và quy tắc cho workflow cụ thể. | Dùng ledger trong đúng workflow hỗ trợ. Không khởi tạo lại, nhân bản hay áp giới hạn POC cho mọi nhiệm vụ. |
| Windows | V · [#169](https://github.com/khoa412729/Fundamentals/pull/169) đưa dashboard, tray, CLI và [copy native](../personal-os/devices/zenny/Zenny.cs) vào ứng dụng. [#170](https://github.com/khoa412729/Fundamentals/pull/170) **đã merge** tính năng watch. [CI PR](https://github.com/khoa412729/Fundamentals/actions/runs/52786411548) và [CI main](https://github.com/khoa412729/Fundamentals/actions/runs/52786503635) thành công. [#171](https://github.com/khoa412729/Fundamentals/pull/171) bổ sung vùng ảnh thay đổi và phục hồi chuỗi frame, [CI main đạt](https://github.com/khoa412729/Fundamentals/actions/runs/52788535705). | Source 0.2.1 trên main và hiện trạng cài đặt là hai dữ kiện riêng. Cần kiểm tra lại kết nối, phiên và bản chạy khi sử dụng. |
| Kết quả Windows | V · [Test copy](../personal-os/devices/zenny/test.py) gồm Unicode, đích khác nội dung, file rỗng và hai writer. [Reader](../personal-os/devices/zenny_receipts.py) đọc job có sẵn. | Copy trả receipt cho caller, chưa thêm vào lịch sử job mà reader đọc. Dashboard render offscreen chưa chứng minh tray, DPI hay vòng đời cài đặt. |
| Android | E · [POCO 6.0.0-poco/143](POCO-PRE-UXUI.md#current-state) đã cài, đối chiếu digest và thử đường sử dụng thực. [Skill POCO](../../ai-skills/local/poco/SKILL.md) hướng dẫn app và Debian. | Operational/maintenance. Auth CLI, phục hồi thread và hoàn thành một lượt model bị ngắt là ba tiêu chí riêng. Không suy rộng kết quả auth sang mọi thao tác Claude native. |
| Công việc khác | V · [Roadmap chung](../../ROADMAP.md) giữ các sản phẩm và phiên bản độc lập. [Usage Economy](../resource/README.md) đang theo dõi. [Security & Sovereignty](SECURITY-SOVEREIGNTY.md) đã kiểm chứng nền tảng trong phạm vi thử. | Giữ bảo trì theo nhu cầu. Rift Suite và Sandbox tự quản lý sản phẩm. Ý tưởng dài hạn chưa phải công việc được giao. |

### Nợ kiến trúc có bằng chứng

- **V · Nhiều mốc trong một trang.** Heading của bảng tiến độ mang ngày 25/12 trong khi một số dòng và phần định hướng có thông tin đến 30/12. Tình trạng online từng quan sát không bảo đảm thiết bị đang online. Tách trạng thái sản phẩm, lần quan sát và tiến trình đang chạy.
- **V · Đường dẫn dễ gây hiểu sai.** AGENTS dẫn đến [checkpoint thiết bị](../personal-os/devices/OPERATIONAL-STATUS.md) cho cả hai máy trong khi chính checkpoint chuyển người đọc POCO sang hồ sơ khác. Sửa tại điểm dẫn, giữ hồ sơ chi tiết tại dự án.
- **V · Kết quả tìm kiếm theo từ khóa có thể lẫn mốc.** Catalog hiện hành và inventory theo commit phục vụ hai câu hỏi khác nhau. Hướng dẫn, skill description, summary, handoff và hội thoại cũ có thể giữ tên hoặc đường thao tác đã mất hiệu lực.
- **I · Phục hồi sai thường xảy ra ở ranh giới giữa các nơi lưu.** Một PR không chứa file chưa push. Receipt gửi qua stdout có thể mất khi client chết. Một process có thể hoàn thành sau lần cập nhật tài liệu. Cần kiểm tra đích trước khi replay, kể cả khi CI hoặc client báo lỗi.
- **I · Số lượt gọi tăng khi agent làm thay máy.** Chờ process, lọc log, so khớp file và quan sát màn hình tĩnh đều có thể thực hiện tại nơi có dữ liệu. Giữ quyết định ngữ nghĩa cho model.

<a id="design"></a>
## 2. Kiến trúc đích và tổ chức repository

| Phương án | Lợi ích | Chi phí và quyết định |
|---|---|---|
| Dựa chủ yếu vào chat và bản tóm tắt | Ít thay đổi ban đầu | Không khôi phục được tác động chưa ghi nhận. Chỉ dùng tóm tắt làm chỉ dẫn. |
| Tập trung ở một provider | Thuận tiện trong cùng client | Phụ thuộc quota, memory và quyền client. Không phù hợp chuyển phiên giữa bốn công cụ. |
| Thêm runtime trung tâm hoặc thay cả hệ thống bằng upstream | Có thể điều phối nhiều job tại một chỗ | Thêm nơi lưu trạng thái, dịch vụ, quyền và chi phí duy trì. Chỉ xét lại nếu quy trình nhiều máy thực tế không thể hoàn thành bằng cơ chế sẵn có. |
| **Git chung, công việc có bằng chứng, thực thi tại thiết bị** | Tận dụng công cụ hiện hữu, thay client và phục hồi từng phần | Phải kiểm tra nguồn có thể truy cập, phân biệt trạng thái local và remote, đo chi phí đối chiếu. Chọn phương án này. |

### Trách nhiệm theo đường dẫn

| Vị trí | Giữ hoặc hợp nhất | Khi đọc |
|---|---|---|
| `AGENTS.md`, `CLAUDE.md`, `README.md` | Chỉ dẫn chung, import đặc thù, bản đồ theo mục tiêu. Chuyển status hay thay đổi về dự án. | Khởi động theo client và phạm vi |
| `ROADMAP.md`, `agent-harness/ROADMAP.md` | Định hướng liên dự án và kế hoạch riêng của harness. Dẫn tới nguồn chi tiết thay vì chép hàng trạng thái. | Khi định hướng hoặc dependency đổi |
| `agent-harness/operational/PORTFOLIO.md` | Một bảng current có mốc từng dòng, liên kết ổn định và §5. Đặt phần nghiên cứu dài sau đường đọc thường dùng. | Trạng thái toàn hệ thống hoặc handoff |
| `operational/PEER-CODING.md`, `ai-skills/local/`, `personal-os/devices/interaction-guide.md` | Quy trình theo client, ứng dụng và tương tác chung. Một hướng dẫn sở hữu mỗi thủ tục, skill dẫn đến đoạn cần thiết. | Khi có nhiệm vụ tương ứng |
| `personal-os/devices/ZENNY.md`, `personal-os/devices/zenny/`, `operational/POCO-PRE-UXUI.md` trong harness | Roadmap Zenny, implementation và giao diện Windows, checkpoint Android. Giữ source app Android tại repo sản phẩm. | Theo thiết bị và kết quả cần đạt |
| `agent-harness/resource/`, `agent-harness/production/` | Recipe đang dùng, bằng chứng đo và catalog hiện có. Dùng section hoặc kho lưu trữ hiện có khi cần tách lịch sử. | Theo vấn đề cần giải quyết |

**Vòng đời tri thức.** Trạng thái hiện tại trả lời “đang dùng gì”. Kiến thức vận hành trả lời “làm thế nào”. Work state trả lời “đã làm tới đâu”. Lịch sử trả lời “vì sao có quyết định đó ở mốc ấy”. Không cần thêm CURRENT, HANDOFF hay registry tổng hợp để lưu lại cùng thông tin.

Khi owner thay đổi hướng hoặc một thành phần ngừng sử dụng, cập nhật nguồn dự án, thay dòng portfolio liên quan, bỏ routing và ví dụ hiện hành từ instructions, skills và catalog. Chỉ sửa roadmap nếu hướng đi thay đổi. Giữ nguyên evidence có pin. Nếu còn phụ thuộc thật, mô tả đúng phụ thuộc tại module sử dụng nó. Kiểm tra link, anchor, route và câu trả lời từ phiên mới bằng test sẵn có hoặc bài thử theo thay đổi. Không duy trì blacklist tên cũ.

Tìm kiếm mặc định đi từ current section tới nguồn sở hữu. Chỉ mở lịch sử khi cần giải thích mâu thuẫn. Sau compaction hoặc khi memory của provider trái với hồ sơ, xác nhận lại mục tiêu mới nhất và trạng thái thật. Git không thể tự xóa memory của provider. Không sao chép dữ liệu cá nhân vào tài liệu chung để khắc phục điều này.

<a id="handoff"></a>
## 3. Chuyển provider và khôi phục công việc

**Một checkpoint ngắn trong PR, hồ sơ công việc hoặc job đang có** gồm mục tiêu và phạm vi mới nhất, repo/ref/SHA, phần đã xác minh, thay đổi chưa đồng bộ, job và attempt đang chạy, tác động chưa rõ, bằng chứng truy cập được, bước kế tiếp và điều cần tránh lặp. Bỏ mục không liên quan. Đặt dữ liệu riêng, payload, ảnh và receipt nhạy cảm tại nơi lưu riêng được phép. Public Git chỉ giữ metadata kỹ thuật phù hợp.

Ví dụ chuyển phiên khi caller mất phản hồi lúc copy. Ghi “đã yêu cầu copy, chưa nhận receipt, kiểm tra đích trước khi thử lại”. Client mới so đích với nguồn. Nếu khớp, dùng kết quả và chuyển bước. Nếu khác, giữ nguyên dữ liệu đích và xử lý xung đột theo mục tiêu. Nếu không đọc được, ghi nhận chưa rõ và tiếp tục phần độc lập. Thiếu response không đủ để suy ra thất bại.

| Chuyển lượt | Agent kế tiếp tự làm được khi có quyền | Giới hạn thực tế |
|---|---|---|
| ChatGPT ↔ Claude | Đọc current section, bản ghi dự án, PR và bằng chứng qua connector hoặc tài liệu được chia sẻ. Đối chiếu đích rồi tiếp tục. | Thiếu connector thì dùng nguồn khác đã được phép. Nếu không có đường chia sẻ, cần chuyển phần checkpoint tối thiểu còn thiếu. |
| Claude Code ↔ Codex, cùng checkout | Kiểm tra HEAD, upstream, worktrees, staged, unstaged, untracked, thao tác Git dở, process và output. | Bảo toàn công việc của người dùng và peer. Không suy ra quyền ghi từ việc đọc được repo. |
| Hai môi trường khác nhau | Đối chiếu branch đã push, PR, run đúng SHA/attempt, artifact và receipt bên nhận. | File local chưa chia sẻ vẫn ở máy cũ. Không suy diễn nội dung từ summary. |
| Hết quota hoặc mất phiên đột ngột | Phục hồi từ mốc đã ghi, đối chiếu thay đổi sau mốc, theo dõi job bằng ID. | Owner chuyển lượt. Một job chạy độc lập có thể tiếp tục, model không tự thức dậy hoặc tự đăng nhập provider khác. |

Ghi mốc khi hoàn thành phần có giá trị tái sử dụng, trước thao tác dài hoặc có tác động khó suy ra nếu khả thi, khi có blocker hay hướng mới và trước chuyển lượt. Không phụ thuộc vào final response. Dùng [công cụ đọc theo đoạn](../resource/git-context.mjs) với SHA và bằng chứng trước nếu đã có. Đối chiếu local diff riêng.

Khi công việc độc lập cùng diễn ra, tách branch/worktree cho vùng có nguy cơ xung đột. Kiểm tra lại base trước merge. Trên thiết bị, kiểm tra resource cụ thể trước thao tác. Nếu một target đang được người dùng điều khiển, nhường target đó và tiếp tục việc độc lập. Không cần lock server toàn hệ thống.

<a id="devices"></a>
## 4. Thực thi kết hợp trên Zenny và POCO

Giữ một sản phẩm Windows có dashboard, CLI và các operation dùng chung. MCP chỉ ánh xạ operation đã kiểm chứng cho client có quyền. Một ứng dụng vẫn có thể tách process để cô lập capture hoặc duy trì job dài. Trên Android, dùng [đường thao tác hiện hữu](../../ai-skills/local/poco/SKILL.md) và chỉ sửa theo nhu cầu sử dụng. Hai app có phiên bản và vòng đời riêng.

**Hợp đồng logic đề xuất.** Tận dụng capability metadata và tên command thực tế. Yêu cầu mô tả nhiệm vụ, operation, target và điều kiện hoàn tất. Với job dài, trả ID, lần chạy, tiến độ mới và khả năng hủy. Kết quả nêu trạng thái, tham chiếu output, bằng chứng đã kiểm tra và phần chưa rõ. Phân biệt pending, running, succeeded, failed, cancelled và unknown. Ánh xạ vào định dạng hiện có trước khi thêm trường. Đây không phải yêu cầu tạo một giao thức hoặc một bộ MCP tool mới.

### Chọn phương thức theo tác vụ

Tuân thủ hướng dẫn [local-first](../../AGENTS.md) trên thiết bị đích. Dùng remote hiện hữu khi không có đường local phù hợp để làm hoặc kiểm chứng. Trong các đường khả thi, cân nhắc độ đúng, quyền, trạng thái app, khả năng readback, chi phí và ảnh hưởng tới người dùng. Tránh chuỗi fallback cố định.

| Tác vụ | Cách làm phù hợp | Cách xác minh |
|---|---|---|
| File, source, process | Native copy đúng semantics, shell, Git, script hoặc API | Hash, đọc lại file, diff, exit code và artifact |
| Tài liệu Windows | API định dạng, COM nếu có Office phù hợp, UIA khi cần trạng thái app | Mở lại output, kiểm tra nội dung và rendering nếu quan trọng |
| Web | Connector dịch vụ, DOM hoặc browser headless đúng profile | Đọc lại trạng thái đã lưu tại dịch vụ hoặc trong tab đúng |
| Form Windows hoặc Android | UIA hoặc Accessibility khi app cung cấp node và quyền đã có | Resolve đúng control, đọc lại giá trị và trạng thái lưu |
| Canvas, custom control | OCR, vùng ảnh, tọa độ theo geometry đã xác minh | So vùng có ý nghĩa và kiểm tra kết quả ứng dụng |
| Chuyển Windows → Android | Tạo và kiểm tra artifact, dùng kênh truyền hiện có phù hợp độ riêng tư | Phía POCO kiểm tra đúng artifact và mở thành công trước bước tiếp theo |

### Vòng quan sát và hành động

1. Xác định instance cửa sổ, tab hoặc activity. Lấy snapshot ngữ nghĩa gọn, ví dụ `s42 / window7 / e2 button Save enabled`. Reference chỉ có nghĩa trong target và thế hệ quan sát tương ứng.
2. Với cùng target, trả phần đổi kể từ snapshot đã biết. Nếu mất base, đổi app, DPI hoặc layout ảnh hưởng thao tác, lấy lại phần cần thiết. Đừng dùng thời gian sống cố định làm bằng chứng duy nhất.
3. Resolve lại control và điều kiện trước thao tác. Từ chối dùng tọa độ cũ khi binding đã mất. Chuyển sang phương thức có thể xác minh nếu snapshot thiếu thông tin, không tự mở rộng capture sang desktop.
4. Gom chuỗi đã xác định thành batch cục bộ. Ví dụ xuất PDF, chờ file ổn định, mở lại và kiểm tra số trang. Chờ theo event/process hoặc điều kiện đích. Retry lỗi tạm thời khi thao tác có thể lặp an toàn. Với side effect chưa rõ, kiểm tra đích trước.
5. Báo phần đã làm, bước lỗi và kết quả thực. Việc dispatch thành công hay pixel thay đổi chưa chứng minh đã lưu đúng tài liệu. Chỉ chuyển về AI khi cần quyết định mới, xử lý ngoại lệ hoặc đọc ngữ nghĩa.

Khi người dùng đang làm việc trên Zenny, ưu tiên đường giữ nguyên focus, clipboard và input. Kiểm tra tác động thực của UIA và COM. Chỉ dùng phiên cô lập sẵn có khi phù hợp, không tự khởi động child đã dừng. Khi có input xung đột, ngừng phát lệnh trên target, bảo toàn kết quả, bỏ thao tác dựa trên quan sát cũ và đối chiếu mục tiêu mới. Hủy phần còn lại không hoàn tác những gì đã xảy ra.

**Hợp đồng mất kết nối.** Watch kết thúc theo pipe và phục vụ một phiên quan sát. Job cần tồn tại sau khi caller chết phải dùng process/job có vòng đời phù hợp và có cách đọc lại kết quả. Thử mất client, mất mạng và khởi động lại riêng biệt. Không mặc định mọi process sống qua restart. Nếu Zenny offline, cô lập dependency của nó, tiếp tục cloud hoặc POCO và kiểm tra lại khi kết nối trở về.

<a id="realtime"></a>
## 5. Realtime theo từng năng lực

**V · Mốc kỹ thuật.** [Realtime.cs](../personal-os/devices/zenny/Realtime.cs) và [watch_test.py](../personal-os/devices/zenny/watch_test.py) cho thấy `watch HWND PID INTERVAL_MS [png|tiles]` dùng PrintWindow và pipe cục bộ. Có kiểm tra PID, thread, kích thước và mất target. Từ 0.2.1, [Tiles.cs](../personal-os/devices/zenny/Tiles.cs) so hàng BGR trước khi mã hóa. Mặc định chỉ trả metadata, không encode PNG. Chế độ png trả ảnh đầy đủ. Với tiles, giữ canvas riêng theo stream, chỉ áp dụng delta cùng kích thước và baseSeq bằng seq đã áp dụng. Cập nhật seq sau khi ghép đủ vùng. Khi mất base, khởi động lại stream lấy ảnh đầy đủ. Không tự bỏ delta trung gian. Một mẫu chờ có thể được thay thế, dữ liệu đã ghi vào pipe không thể thu hồi. Consumer chậm vẫn có thể chặn writer. Stop hoặc EOF yêu cầu kết thúc. Cửa sổ GPU, frame trống, target treo và tái sử dụng handle cần đối chiếu riêng.

**E · Phạm vi đo.** [Hồ sơ Windows](../personal-os/devices/zenny/README.md) ghi bốn lần lặp sau sửa fixture, đúng 40/40 giá trị pixel, median 25,105 ms và p95 38,35 ms từ lệnh tới PNG qua pipe trên cửa sổ thử 640 × 360, chưa tính decode. Không suy ra FPS desktop, chất lượng app thật hay latency model.

**E · So sánh 0.2.1 ở 1920 × 1080.** [Phép đo](../personal-os/devices/zenny/measure.py) di chuyển khối 19 × 19 giữa hai góc, một lượt mỗi chế độ, 12 thay đổi ngoài ảnh đầu. Hồ sơ ghi 13/13 ảnh đúng mỗi lượt. Median từ lệnh đến dòng JSON là 62,98 ms cho png và 18,72 ms cho tiles, tương ứng 132.929 và 11.605 byte cập nhật, không tính ảnh đầu, bản ghi cuối và thời gian decode. Test reader chậm nhận lại frame đầy đủ sau gap. PrintWindow vẫn dựng toàn bề mặt. Chưa ngoại suy sang video, mạng, model hoặc mức tiết kiệm quota.

| Năng lực | Bước kỹ thuật và tiêu chí đánh giá | Khả thi với baseline không API trả phí |
|---|---|---|
| 1. Capture nhanh | So PrintWindow với Windows Graphics Capture trên cùng app, 1080p, DPI, GPU, thu nhỏ và frame đen. Chỉ thử capture desktop khi đúng phạm vi. | Cục bộ, cần đo |
| 2. Quan sát theo event | Kết hợp UIA, process và sự kiện file với đọc lại đích khi event thiếu | Cục bộ |
| 3. Cập nhật tăng dần | Dùng tiles 0.2.1, thử nội dung chuyển động nhiều, delta ngữ nghĩa và tuổi frame khi consumer chậm | Cục bộ |
| 4. Thao tác cục bộ | Thực hiện batch, chờ và kiểm tra tại máy | Có theo operation |
| 5. Input và takeover | Phát hiện xung đột, nhường target, đo thay đổi focus và clipboard | Phụ thuộc backend |
| 6. Ngắt và hủy | Đo từ yêu cầu dừng tới khi không phát thêm action, kiểm tra process và phần tác động còn lại | Cục bộ với job hỗ trợ |
| 7. Điều chỉnh trực tiếp | Nhận intent mới qua GUI hoặc client có kênh lệnh, bỏ kế hoạch cũ và quan sát lại | Theo kênh đang mở |
| 8. Overlay | Hướng dẫn trực quan không chiếm focus, kiểm tra sai lệch DPI và overlay lọt vào capture | Tùy nhu cầu |
| 9. Audio và voice | Thử mic WASAPI theo yêu cầu, VAD, speech hoặc TTS khi có. Loopback chỉ khi đúng mục tiêu. | Tùy hệ điều hành và client |
| 10. Full duplex | Đo echo, ngắt lời, độ trễ lượt nói và khả năng dừng output đang phát | Cần client/model hỗ trợ, không bảo đảm |
| 11. WebRTC | So transport sẵn có trước. Đo bitrate, độ phân giải, encoder, ICE/STUN/TURN, relay, reconnect và kênh lệnh | Có thể phát sinh hạ tầng và chi phí |
| 12. Liên thiết bị | Thử event, chuyển tiến độ và artifact trước video liên tục. Đo độ trễ và mất kết nối hai chiều. | Theo quyền và đường truyền thực |

Đo riêng **thiết bị** (event → frame hữu ích), **transport** (gửi → nhận, dùng RTT nếu đồng hồ chưa đồng bộ), **model** (queue và inference nếu quan sát được) và **đầu cuối** (ý định → kết quả xác minh). Dùng đồng hồ đơn điệu trong cùng process và ID để nối các đoạn. Đo đầu cuối trực tiếp vì các bước có thể chồng lấn. Trả delta, vùng ảnh hoặc snapshot theo nhu cầu, không truyền mọi frame cho model.

E · [Snapshot phần cứng](../personal-os/devices/ZENNY.md) ghi Core Ultra 5 225H, Arc 130T và khoảng 15,37 GiB RAM khả dụng tổng. I · Thử OCR, so ảnh, VAD hoặc nhận dạng giọng nói nhỏ trước nếu có workload. Đo RAM trống, CPU/GPU và mức ảnh hưởng tới người dùng. Chưa có bằng chứng cho inference đa phương thức liên tục. Tính năng voice trong ChatGPT Plus hay Claude không tự cấp quyền API cho ứng dụng. Inference cục bộ tùy chọn trên Windows và API có phí nằm ngoài đường triển khai cơ bản.

<a id="sources"></a>
## 6. Khảo sát 16 repository và quyết định tiếp nhận

V · Đọc chọn lọc ở commit đã ghim, bổ sung cho [nghiên cứu realtime của Zenny](../personal-os/devices/zenny/RESEARCH.md) có phạm vi khác. Mỗi tên dẫn tới file cụ thể tại SHA đầy đủ. Ngày là ngày tác giả commit HEAD theo UTC khi khảo sát, chỉ phản ánh một điểm hoạt động. Không suy ra cam kết bảo trì. Các hàng A, B, C giữ nhóm ưu tiên khảo sát của owner.

| Nhóm và upstream | SHA · ngày UTC | License quan sát | Source, dependency và bằng chứng | Đề xuất cho Personal AI OS |
|---|---|---|---|---|
| A · [microsoft/Hybrid-Computer-Use](https://github.com/microsoft/Hybrid-Computer-Use/blob/3dce91a97018837ea4bf5522924e6851ec2cb4a0/computer-use/internal/core/app_snapshot.go) | `3dce91a9` · 2026-11-26 | MIT | Go 1.22. Snapshot, notes và busy signal từ Linux. Test cách trình bày cho model. [go.mod](https://github.com/microsoft/Hybrid-Computer-Use/blob/3dce91a97018837ea4bf5522924e6851ec2cb4a0/computer-use/go.mod) · [app_snapshot_test.go](https://github.com/microsoft/Hybrid-Computer-Use/blob/3dce91a97018837ea4bf5522924e6851ec2cb4a0/computer-use/internal/core/app_snapshot_test.go) | Chuyển nguyên lý snapshot gọn và trạng thái đang xử lý sang UIA. Không suy ra Windows có cùng tín hiệu. |
| A · [vercel-labs/agent-desktop](https://github.com/vercel-labs/agent-desktop/blob/433a9ca3624e44ebdd56827e9b5017fb19803a32/crates/core/src/commands/snapshot.rs) | `433a9ca3` · 2026-12-20 | Apache-2.0 | Rust. Snapshot theo since, kiểm tra ID. Test cho phép bỏ cây khỏi output. [Cargo.toml](https://github.com/vercel-labs/agent-desktop/blob/433a9ca3624e44ebdd56827e9b5017fb19803a32/Cargo.toml) · [snapshot_since_tests.rs](https://github.com/vercel-labs/agent-desktop/blob/433a9ca3624e44ebdd56827e9b5017fb19803a32/crates/core/src/commands/snapshot_since_tests.rs) | Áp dụng delta, ref theo target và xác minh hiệu ứng. Đo lại trên app thật. |
| A · [lymvista/DeskDive](https://github.com/lymvista/DeskDive/blob/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c/src/desktop/win32/capture.rs) | `68349a83` · 2026-12-29 | MIT OR Apache-2.0 | Rust 2024. Biên thời gian QPC, adapter. Test Python xử lý frame bị bỏ. [Cargo.toml](https://github.com/lymvista/DeskDive/blob/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c/Cargo.toml) · [test_capture.py](https://github.com/lymvista/DeskDive/blob/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c/engine/dexter/tests/test_capture.py) | Port chọn lọc logic loại frame quá cũ nếu dùng WGC. Không nhập engine Python. |
| A · [MiG-NJU/MiniSkydive](https://github.com/MiG-NJU/MiniSkydive/blob/463eaf46f43e0b141344f137e2e68cae5b82947e/app/Sources/MiniSkydiveKit/Capture/ScreenCaptureEngine.swift) | `463eaf46` · 2026-12-30 | Apache-2.0 | Swift package macOS 13. Tính tỷ lệ tile đổi trên CGImage. [Package.swift](https://github.com/MiG-NJU/MiniSkydive/blob/463eaf46f43e0b141344f137e2e68cae5b82947e/app/Package.swift) | Tự triển khai so vùng ở Windows. Đo chi phí CPU so với encode hiện tại. |
| A · [droidrun/mobile-harness](https://github.com/droidrun/mobile-harness/blob/ef5be8681e17d2b5b4c5ddc32d1fbed578eef52f/platforms/android/recovery/GUIDE.md) | `ef5be868` · 2026-12-29 | MIT | Skill, app cards và recovery cho ADB, UI dump, Portal. Không thấy benchmark runner tương ứng ảnh kết quả.  | Tận dụng cách tra cứu theo ứng dụng và phân loại lỗi trong skill POCO. Không nhập plugin hay cách lưu credential. |
| B · [barry-ran/QuickDesk](https://github.com/barry-ran/QuickDesk/blob/d17035010160cb4ac9061926bcc81a28410d3a36/quickdesk-android/android/app/src/main/kotlin/com/quickcoder/quickdesk_android/ScreenCaptureService.kt) | `d1703501` · 2026-12-18 | MIT | Android, Flutter, service dành cho MediaProjection. minSdk ít nhất 24. [build.gradle.kts](https://github.com/barry-ran/QuickDesk/blob/d17035010160cb4ac9061926bcc81a28410d3a36/quickdesk-android/android/app/build.gradle.kts) | Tham khảo vòng đời capture. Chỉ đánh giá transport ngoài khi có thiếu hụt đo được. |
| B · [MadeAgents/TopoClaw](https://github.com/MadeAgents/TopoClaw/blob/f0c5c9385ebe8f17a73392cbadebff4de4f0b6e2/TopoMobile/app/src/main/java/com/cloudcontrol/demo/AccessibilityXmlDumper.kt) | `f0c5c938` · 2026-05-12 | Apache-2.0 | Android minSdk 21. Chọn subtree trang hiển thị từ node focus khi có nhiều trang. [build.gradle](https://github.com/MadeAgents/TopoClaw/blob/f0c5c9385ebe8f17a73392cbadebff4de4f0b6e2/TopoMobile/app/build.gradle) | Tham khảo giảm cây thừa. Kiểm tra trường hợp dialog và trang không có focus. |
| B · [zerotap-app/agent](https://github.com/zerotap-app/agent/blob/e1fb4be360a59e5ef20c72f7689cbd77fdb93946/agent/src/main/kotlin/com/inscode/zerotap/agent/accessibility/AccessibilityScreenReader.kt) | `e1fb4be3` · 2026-12-28 | GPLv3 | Kotlin minSdk 26. Đọc trạng thái màn hình và bỏ node cache. [build.gradle.kts](https://github.com/zerotap-app/agent/blob/e1fb4be360a59e5ef20c72f7689cbd77fdb93946/agent/build.gradle.kts) | Chỉ tham khảo invalidation và bounds. Không sao chép mã vào app hiện tại. |
| B · [zerotap-app/android-mcp-server](https://github.com/zerotap-app/android-mcp-server/blob/2a0a66f3a8f8ba3e6c97347185c5720ca2c8de4f/README.md) | `2a0a66f3` · 2026-02-22 | Chưa thấy | Tree chỉ có README và bốn ảnh. U · Danh sách tool trong tài liệu chưa có source hoặc test để kiểm chứng.  | Loại phương án dùng lại code ở mốc này. Chỉ tham khảo UX. |
| B · [zephyr7030/DroidBridge](https://github.com/zephyr7030/DroidBridge/blob/57d0753f305202db366b42a9f93187360f07d1fa/standalone/src/main/java/com/droidbridge/standalone/execution/android/AndroidExecutionBridge.kt) | `57d0753f` · 2026-12-28 | Apache-2.0 | Kotlin standalone minSdk 33. AndroidExecutionBridge nhận request và trả result, có primitive process/cancel. [build.gradle.kts](https://github.com/zephyr7030/DroidBridge/blob/57d0753f305202db366b42a9f93187360f07d1fa/standalone/build.gradle.kts) | Tách semantics khỏi backend. Không biến quyền đặc thù của một backend thành yêu cầu chung. |
| B · [Sanuu7/AndroidHarness](https://github.com/Sanuu7/AndroidHarness/blob/afc5fce1ee764500e4356a50109a28689bad3c7e/app/src/main/java/com/androidharness/app/agent/CodeActivityCapture.kt) | `afc5fce1` · 2026-12-22 | MIT | Kotlin minSdk 26. Snapshot workspace và diff. Unit test loại docs và build. [build.gradle.kts](https://github.com/Sanuu7/AndroidHarness/blob/afc5fce1ee764500e4356a50109a28689bad3c7e/app/build.gradle.kts) · [CodeActivityCaptureTest.kt](https://github.com/Sanuu7/AndroidHarness/blob/afc5fce1ee764500e4356a50109a28689bad3c7e/app/src/test/java/com/androidharness/app/agent/CodeActivityCaptureTest.kt) | Dùng Git và bằng chứng trước/sau. Không kế thừa bộ lọc bỏ tài liệu của upstream. |
| B · [Mars-CRM-Agent/OpenSkydive](https://github.com/Mars-CRM-Agent/OpenSkydive/blob/8e53d440b5993d9473bf068cb0aa56367b52f752/app-win/src/OpenSkydive.Win/CommandBar/WasapiCapture.cs) | `8e53d440` · 2026-12-30 | MIT | C# WASAPI. Project WinUI nhắm net10.0-windows10.0.26100.0 và Windows App SDK. [OpenSkydive.Win.csproj](https://github.com/Mars-CRM-Agent/OpenSkydive/blob/8e53d440b5993d9473bf068cb0aa56367b52f752/app-win/src/OpenSkydive.Win/OpenSkydive.Win.csproj) | Chỉ cân nhắc tách module audio khi cần. Kiểm tra interop và Framework, chưa thể coi là mã chép thẳng. |
| C · [Nexting-ai/open-skydive](https://github.com/Nexting-ai/open-skydive/blob/a18c810c3d083f09224dac0765cf5818c19d8714/Sources/AssistantCore/SessionExecutor.swift) | `a18c810c` · 2026-12-22 | MIT | Swift macOS 14. Kiểm tra timestamp và JPEG mới trước khi lặp action. Test binding phiên. [Package.swift](https://github.com/Nexting-ai/open-skydive/blob/a18c810c3d083f09224dac0765cf5818c19d8714/Package.swift) · [SessionExecutorTests.swift](https://github.com/Nexting-ai/open-skydive/blob/a18c810c3d083f09224dac0765cf5818c19d8714/Tests/AssistantCoreTests/SessionExecutorTests.swift) | Chuyển nguyên lý quan sát lại khi mục tiêu chuyển động. Không nhập giới hạn số bước. |
| C · [colonelpanic8/freefall](https://github.com/colonelpanic8/freefall/blob/59fddf69cab75d13418d34fae347e0b5cc537115/src/backend/win_capture.rs) | `59fddf69` · 2026-12-30 | MIT | Rust 2024, capture Windows có GDI, cursor và xcap fallback. [Cargo.toml](https://github.com/colonelpanic8/freefall/blob/59fddf69cab75d13418d34fae347e0b5cc537115/Cargo.toml) | Tham khảo cách map cursor và xử lý lỗi. Không mở rộng vùng nhìn ngoài target. |
| C · [qybaihe/skyphone](https://github.com/qybaihe/skyphone/blob/84045f605005d7989a3eb743db13cca3475582f2/android/app/src/main/java/com/skyphone/overlay/webrtc/SkydiveRtcClient.kt) | `84045f60` · 2026-12-29 | MIT | Kotlin minSdk 30. PeerConnection, stream-webrtc-android 1.3.10. [build.gradle.kts](https://github.com/qybaihe/skyphone/blob/84045f605005d7989a3eb743db13cca3475582f2/android/app/build.gradle.kts) | Tùy chọn khi cần truyền media. Đánh giá codec, relay và giấy phép riêng. |
| C · [Silung/OpenDroid](https://github.com/Silung/OpenDroid/blob/626239e9bfbba0586e5e47d8626ad3e1dd5e809d/device-bridge/src/main/kotlin/dev/opendroid/device/AccessibilityScreenshot.kt) | `626239e9` · 2026-04-08 | GPLv3 | Kotlin device bridge minSdk 26. Accessibility screenshot dùng callback và coroutine, còn phụ thuộc API thiết bị. [build.gradle.kts](https://github.com/Silung/OpenDroid/blob/626239e9bfbba0586e5e47d8626ad3e1dd5e809d/device-bridge/build.gradle.kts) | Chỉ tham khảo cách đọc ảnh và xử lý lỗi khi có nhu cầu bảo trì Android. |

**Giới hạn của nghiên cứu.** U · [Benchmark gọi tool](https://github.com/microsoft/Hybrid-Computer-Use/blob/3dce91a97018837ea4bf5522924e6851ec2cb4a0/computer-use/internal/core/argument_validation_bench_test.go), [locator trên macOS](https://github.com/vercel-labs/agent-desktop/blob/433a9ca3624e44ebdd56827e9b5017fb19803a32/benchmarks/locator-resolution/README.md), [bảng benchmark DeskDive](https://github.com/lymvista/DeskDive/blob/68349a83f7df0d822dd96dd9ac20d9a7d2ed553c/docs/benchmarks.md) và [so sánh video](https://github.com/Mars-CRM-Agent/OpenSkydive/blob/8e53d440b5993d9473bf068cb0aa56367b52f752/bench/compare-video/README.md) đo các workload khác nhau. Dùng để chọn phép thử, không dùng số liệu đó dự báo kết quả trên hai máy. Chưa build hoặc chạy upstream, kiểm toán toàn bộ dependency bắc cầu, lịch sử bảo trì hay tương thích phân phối.

**Trước khi dùng trực tiếp mã nguồn.** Kiểm tra đúng file, commit, dependency và hình thức phân phối. Giữ notice cần thiết của MIT, kiểm tra NOTICE, điều kiện sửa đổi và patent của Apache, nghĩa vụ phân phối source tương ứng nếu dùng GPL. Xem riêng mã bên thứ ba, codec, model và binary. Không có license rõ thì không mặc định được phép sao chép. Chưa chọn module nào để nhập nguyên trạng. Ưu tiên năng lực đã có, sau đó cân nhắc tách module, port hoặc tự triển khai nguyên lý theo lợi ích đo được. Bảo toàn quyền, bảo mật, tính đúng đắn và giới hạn nền tảng có thật. Không nhập approval flow, refusal, model hardcode, timeout hoặc hạn mức tùy ý từ sản phẩm khác.

<a id="phases"></a>
## 7. Lộ trình triển khai đề xuất

Đây là thứ tự phụ thuộc kỹ thuật, giữ nguyên các mốc phiên bản trong [roadmap ứng dụng](../personal-os/devices/ZENNY.md). **P0 → P1 → P2** cho tính liên tục. Sau P0 có thể làm native và đo capture 0.2.x song song. P4 và P5 dùng chung nhận dạng target. Đường job của P6 cần P2 và P3, chỉ workflow UI mới cần P4 hoặc P5. P7 đánh giá phần thực sự đưa vào sử dụng. Audio, WebRTC và inference tùy chọn không chặn các bước này.

| Pha và kết quả mong đợi | Phụ thuộc, năng lực dùng lại và nguồn tham khảo | Phạm vi và cách thực hiện | Kiểm chứng thực tế và đường lui |
|---|---|---|---|
| **P0 · Xác nhận mốc xuất phát** để bảo toàn công việc đang làm | Git, PR, CI, test Windows, nghiên cứu đã ghim. Không cần mã ngoài. | Kiểm tra lại HEAD, PR mở, checkout và build đang cài. Đối chiếu ZENNY.md, zenny/README và CI. Giữ watch và tiles đã vào main qua #170 và #171. | Build đúng candidate, copy file và watch cửa sổ thử, đóng target rồi kiểm tra kết thúc. Giữ bản đang dùng và binding nếu có chênh lệch. |
| **P1 · Đọc đúng trạng thái trong phiên mới** | P0, portfolio, skills, git-context, cách chia hướng dẫn của mobile-harness | Sửa đường dẫn AGENTS, CLAUDE khi cần, hai roadmap, portfolio và guide. Dùng heading current ổn định, cập nhật inbound links cùng lúc. Để recipe ngắn dẫn tới section bằng chứng dài. | Thử tình huống 1, 9, 10 trên phiên sạch. So status với remote, đo đoạn đọc. Revert thay đổi đường dẫn nếu mất nguồn, giữ pin lịch sử. |
| **P2 · Bàn giao có thể kiểm chứng** | P1, §5, PR, CI, job hiện có, diff của AndroidHarness | Áp dụng các trường bàn giao ở §3 trong PR hoặc project record. Bổ sung PEER-CODING chỉ cho lỗ hổng quan sát được. Ghi rõ file còn local và tác động chưa biết. | Thử 2, 3 và ngắt trước final response. Kiểm tra cùng checkout và checkout khác. Giữ khả năng đọc record cũ, không di chuyển hàng loạt. |
| **P3 · Job native có kết quả bền vững** | P0, semantics ở §3, process và reader hiện có, DroidBridge | Trong Zenny.cs, Dashboard và reader, dùng chung shell, file, process, tiến độ, hủy và kết quả. Ưu tiên job đã có. Bổ sung khả năng đọc lại nơi stdout không đủ. | Thử 4, 6 và 8. Ngắt caller, mở lại, kiểm tra artifact, hủy giữa batch và thử hai writer. Giữ CLI copy, reader cũ và binary trước. |
| **P4 · Điều khiển UI có readback** | Nhận dạng target, operation P3 khi dùng job, UIA, COM, DOM, OCR. Microsoft, Vercel, TopoClaw. | Tích hợp snapshot, delta, ref cục bộ, batch, wait và postcondition trong zenny/ và interaction-guide. Chọn phương thức theo trạng thái app. | Thử 4 và 7 với form Unicode, browser, tài liệu và canvas, đổi layout/DPI sau quan sát. Giữ đường native hoặc headless đã xác minh. |
| **P5 · Phản hồi và takeover** | Đo capture ngay sau P0. Nối action sau P4. Realtime.cs, MiniSkydive, DeskDive, freefall, Nexting. | So WGC và PrintWindow, dùng lại Tiles.cs, ghép UIA event, kiểm tra tuổi frame. Nối stop và thay đổi ý định với Dashboard khi có đường nhận lệnh. | Thử 7 và 8, target treo, consumer chậm, đóng cửa sổ, input người dùng. Đo p50/p95 và tài nguyên. Tắt backend mới mà vẫn dùng được watch và native work. |
| **P6 · Client và thiết bị phối hợp** | P2, P3, capability cần dùng, CLI, MCP, connector và POCO hiện có. Tham khảo DroidBridge và QuickDesk. | Ánh xạ cùng operation cho client có quyền. Chuyển artifact bằng kênh phù hợp, đối chiếu bên nhận. Cập nhật guide/skill theo phát hiện thật. | Thử 2, 5, 11, 12. Gọi độc lập từ Codex và Claude Code, kiểm tra chat khi có connector. Nếu MCP lỗi, giữ CLI/GUI. Không yêu cầu nâng cấp POCO. |
| **P7 · Xác nhận khả năng sử dụng dài hạn** | Các capability được chọn, CI, evidence bảo mật, monitoring. Dùng phương pháp đo upstream đã điều chỉnh. | Kiểm tra packaging, upgrade và rollback trong phạm vi triển khai được giao. Cập nhật hồ sơ dự án và portfolio theo kết quả. | Chạy 12 tình huống, thử cài sạch, ngắt nâng cấp và khôi phục. So với baseline Plus thật khi có. Giữ binary, cấu hình và dữ liệu tương thích trước khi bỏ đường cũ. |

Khi migration, xác định test hành vi cũ trước khi đổi đường gọi chính. Đọc được receipt và artifact đang dùng, thử đường sử dụng thật, chuyển từng capability sau khi có bằng chứng tương đương. Không duy trì hai implementation song song vô thời hạn. Nếu candidate lỗi, khôi phục riêng phần bị ảnh hưởng và đối chiếu lại tác động đã phát sinh.

<a id="tests"></a>
## 8. Kịch bản nghiệm thu và Usage Economy

Các tình huống dưới đây là **kế hoạch thử**, chưa phải kết quả E2E. Dùng dữ liệu thử phù hợp và ghi lại quyền, client, phiên bản, thiết bị, workload và mốc Git.

| # | Bài thử | Điều kiện đạt |
|---|---|---|
| 1 | Hỏi trạng thái trong phiên hoàn toàn mới | Phân biệt active, monitoring, maintenance, hướng dài hạn, PR đang mở và trạng thái chưa kiểm chứng. |
| 2 | ChatGPT hết quota, chuyển Claude | Claude đọc checkpoint có thể truy cập, đối chiếu đích, hoàn thành phần còn lại mà không cần toàn bộ chat. Phân biệt giả lập ngắt với hết quota thật. |
| 3 | Claude Code chuyển Codex | Bảo toàn diff, nhận ra file chưa push, kiểm tra đúng CI và không ghi đè thay đổi song song. |
| 4 | Làm việc khi owner dùng Zenny | Hoàn thành tác vụ đã chọn, theo dõi focus, clipboard và input, nhường quyền khi có xung đột. |
| 5 | Tài liệu Windows sang Android | Xác minh nội dung, nhận đúng file trên POCO và đọc lại kết quả trong ứng dụng. |
| 6 | Ngắt mạng hoặc đóng client giữa job | Có thể xác định phần đã hoàn thành, phần cần chờ và phần chưa rõ. Không ghi trùng khi response bị mất. |
| 7 | Đổi UI sau snapshot | Không tác động nhầm control. Quan sát lại và kiểm tra kết quả đích. |
| 8 | Owner ngắt và sửa yêu cầu | Ngừng lệnh cũ, ghi nhận tác động đã xảy ra, tiếp tục theo ý định mới khi có kênh nhận. |
| 9 | Ngừng sử dụng một thành phần thử | Phiên sạch không còn định tuyến hoặc liệt kê nó trong status. Truy vấn lịch sử đúng mốc vẫn tìm thấy evidence. |
| 10 | Cập nhật toàn roadmap trong phiên mới | Đọc portfolio, hai roadmap và hồ sơ cần thiết. So kết quả với nguồn dự án và PR, không bỏ sót thay đổi. |
| 11 | Chỉ dùng Plus, không dùng API trả phí | Hoàn thành workflow cơ bản trong quota và quyền có thật hoặc khôi phục từ checkpoint sau gián đoạn. Không dựa vào quyền Pro. |
| 12 | Zenny offline | Cloud và POCO tiếp tục công việc độc lập. Khi Zenny trở lại, kiểm tra trạng thái trước khi tiếp tục phần phụ thuộc. |

### Đường đọc và chi phí

V · Đếm bằng `wc -m` trong UTF-8 ở commit khảo sát. Sáu file AGENTS, CLAUDE, README gốc, hai ROADMAP và PORTFOLIO cùng PEER-CODING, USAGE-ECONOMY, ZENNY và interaction-guide có tổng **313.531 ký tự**. Riêng USAGE-ECONOMY có 221.307. AGENTS và portfolio đầy đủ chiếm 34.676. Phần tiến độ và định hướng của portfolio (dòng 12–37) chiếm 4.262, §5 (118–127) chiếm 2.962. Các dòng này chỉ dùng để tái lập phép đo ở đúng SHA. Kích thước file không cho biết client đã nạp bao nhiêu token, chi phí subscription hoặc thời gian phục hồi.

- **Cold start** dùng current section và thay đổi remote liên quan. Coding đọc thêm chỉ dẫn theo đường dẫn và checkout. Tác vụ máy đọc skill hoặc guide tương ứng. Resume đọc §5 khi cần, checkpoint, diff và đích thực. Không bỏ chỉ dẫn tự nạp bắt buộc của client.
- **Trong phiên** dùng tool discovery khi có, status ngắn, log theo lỗi và progress theo thay đổi. Chạy lọc, hash, wait, OCR và so ảnh ở thiết bị khi có lợi. Giữ dữ liệu gốc có thể đọc lại tại nơi phù hợp. Dùng cache và compaction theo khả năng client. Không giả định cùng lifetime hay khả năng giữ intent.
- **Model và reasoning** giữ cài đặt owner đã chọn. Khi có lựa chọn trong phạm vi được giao, dùng tính toán xác định cho việc máy làm được và dành reasoning sâu cho mâu thuẫn, đánh giá ngữ nghĩa hoặc lỗi khó. Không hạ tiêu chuẩn hoàn tất để giảm token.
- **Đo theo nhiệm vụ hoàn thành đúng** với cùng workload trước và sau. So cách gọi từng bước với local batch, snapshot đầy đủ với delta, phiên mới với resume. Ghi input/output/cache nếu có, số tool call, round trip mạng, byte trả về, số ảnh và pixel, CPU/GPU/RAM, thời gian tổng và recovery, số lần cần owner, replay, lỗi và tỷ lệ hoàn thành. Ghi riêng quota quan sát được và tiền thực trả. Báo số mẫu, độ biến động và phần không đo được. Không suy diễn phần trăm tiết kiệm từ token hay benchmark bên ngoài.

<a id="decisions"></a>
## 9. Quyết định sản phẩm còn mở

Mặc định quan sát theo yêu cầu, giữ quyền riêng tư và dùng transport hiện có. Owner chỉ cần đổi định hướng khi muốn quan sát thường trực, lấy voice làm giao diện chính, dùng streaming riêng, trả phí API/relay, yêu cầu inference độc lập với cloud hay chia sẻ hệ thống ra ngoài phạm vi cá nhân. Các hướng này chưa nằm trong cam kết triển khai.

Ưu tiên tiếp theo khi được giao thực hiện là kiểm tra lại baseline, sửa đường đọc hiện hành và thử bàn giao thật. Lựa chọn backend, cách chia module, batch, retry và benchmark thuộc trách nhiệm engineering. Chỉ thêm hạ tầng khi có workload cụ thể chứng minh cơ chế hiện tại không đáp ứng.
