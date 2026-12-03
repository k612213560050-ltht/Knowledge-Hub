# Liên hệ webapp với khóa luận

## 1. Webapp đáp ứng mục tiêu nào

| Mục tiêu cụ thể trong đề cương | Phần tương ứng trong webapp |
|---|---|
| Phân tích quy trình lưu, tìm, tái sử dụng tri thức hiện tại | Ngoài webapp: phỏng vấn, quan sát. Webapp cung cấp **trang Đánh giá → nhập baseline** để ghi số liệu cách hiện tại |
| Xác định yêu cầu hệ thống | Bộ chức năng hiện tại là **giả thuyết yêu cầu v0**, dùng làm công cụ khơi gợi khi phỏng vấn (cho người dùng xem và góp ý) |
| Thiết kế và phát triển hệ thống | Toàn bộ mã nguồn, `docs/architecture.md` |
| Chức năng: tạo, phân loại, tìm, lọc, xem, tái sử dụng | Thẻ Use Case, taxonomy, tìm kiếm, bộ lọc, trang chi tiết, copy cho proposal, đánh dấu tái sử dụng |
| Đánh giá hiệu quả và khả năng sử dụng | Module Đánh giá (thời gian, tỷ lệ thành công, độ liên quan), Thống kê (reuse, từ khóa không ra). SUS làm bằng phiếu riêng |

Các góp ý của thầy đã đưa vào: bản tóm tắt/overview (trường `summary`, đoạn copy), case study (tài sản demo loại slide), xin quyền với tài liệu mật, PIC kèm trạng thái, thời gian diễn ra dự án.

## 2. Ánh xạ sang Design Science Research

| Hoạt động DSR (Peffers et al., 2007) | Trong dự án |
|---|---|
| Xác định vấn đề | OneDrive và Jira tách rời, demo mất sau bàn giao, sales phải hỏi nhau |
| Mục tiêu giải pháp | Giảm thời gian tìm use case/demo, tăng tỷ lệ tìm đúng, ghi lại tri thức tại khâu bàn giao |
| Thiết kế và phát triển | Webapp này (artifact = luồng mới + thẻ Use Case + taxonomy + hệ thống) |
| Trình diễn | Kịch bản demo trong README |
| Đánh giá | Task tìm kiếm trước/sau, SUS, phản hồi định tính |
| Truyền đạt | Khóa luận, buổi bảo vệ |

## 3. Việc cần cập nhật sau khi có kết quả khảo sát

Các phần sau đang là **giả định**, cần sửa theo dữ liệu thật:

1. **Bộ phân loại**: sửa trên trang ⚙ Bộ phân loại (lĩnh vực, bài toán, công nghệ, dịch vụ theo cách gọi của Savvycom).
2. **Từ đồng nghĩa**: `server/search.py` → `SYNONYM_GROUPS`. Ghi lại các từ sales hay dùng khi hỏi trong phỏng vấn.
3. **Các trường của thẻ**: nếu top 5 loại tri thức có loại chưa có chỗ (ví dụ: ước lượng effort, rủi ro), thêm cột vào `server/db.py` và trường vào form `static/js/views.js`.
4. **Checklist bàn giao**: `server/services.py` → `HANDOVER_CHECKLIST`, sửa theo quy trình bàn giao thật.
5. **Vai trò PIC**: `pic_roles` trong `services.get_taxonomy()`.
6. **Dữ liệu**: thay `server/seed.py` bằng dữ liệu thật đã ẩn danh, hoặc chạy `python app.py --reset --no-seed` rồi nhập qua giao diện.
7. **Task đánh giá**: tạo lại trên trang Đánh giá theo tình huống thật mà sales gặp.

## 4. Gợi ý quy trình đánh giá

1. Chọn 5-8 người tham gia, ưu tiên sales/presales. Mã hóa tên thành P01, P02…
2. Mỗi người làm 3 task. Với mỗi task: một lần bằng cách hiện tại (OneDrive + Jira + hỏi đồng nghiệp, người điều phối bấm giờ và nhập baseline), một lần bằng Knowledge Hub. Dùng các task tương đương nhưng khác nhau cho hai cách để tránh nhớ đáp án, và đảo thứ tự giữa các người tham gia.
3. Sau khi dùng hệ thống, người tham gia điền phiếu SUS 10 câu.
4. Phỏng vấn ngắn 5 phút: dễ tìm không, dễ hiểu không, có dùng được cho việc thật không, cần thêm gì.
5. Xuất CSV từ trang Đánh giá, tính trung bình, độ lệch chuẩn, vẽ biểu đồ cho chương Đánh giá.

Lưu ý: baseline phải đo trên dữ liệu thật ở OneDrive/Jira tương ứng với các thẻ trong hệ thống, nếu không thì so sánh không công bằng.

## 5. Giới hạn của webapp

- Nhập metadata thủ công, chưa đồng bộ tự động với OneDrive/Jira.
- Đăng nhập bằng tài khoản riêng, chưa dùng tài khoản Microsoft của công ty.
- Không lưu file, chỉ lưu link (có chủ đích).
- Tìm kiếm dựa trên từ khóa và đồng nghĩa, chưa hiểu ngữ nghĩa.
- Chưa có thông báo (email/Teams) khi có yêu cầu xin quyền.
- SQLite và server Python phù hợp cho demo và nhóm nhỏ, chưa tối ưu cho triển khai toàn công ty.

## 6. Lộ trình phát triển (future work)

| Giai đoạn | Nội dung |
|---|---|
| Ngắn hạn | Đăng nhập Microsoft 365 (SSO); thông báo Teams khi có yêu cầu xin quyền hoặc thẻ thiếu checklist |
| Trung hạn | Đồng bộ metadata qua Microsoft Graph API (OneDrive) và Jira REST API; tự tạo thẻ nháp khi project Jira chuyển trạng thái "Done" |
| Dài hạn | Semantic search; AI tóm tắt tài liệu kỹ thuật thành mô tả cho sales; Customer Use Case Showcase cho khách xem trực tiếp |
| Phương án thay thế | Triển khai cùng mô hình dữ liệu trên SharePoint List + Power Apps để tận dụng hạ tầng Microsoft 365 sẵn có |
