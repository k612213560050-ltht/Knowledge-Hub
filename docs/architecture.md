# Kiến trúc và mô hình dữ liệu

## 1. Kiến trúc tổng thể

```
┌───────────────────────────── Người dùng ─────────────────────────────┐
│  Sales / Presales (tra cứu chính)   PM · SA · Dev (đóng góp)   Knowledge Manager │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ trình duyệt
┌──────────────────────── Lớp ứng dụng (static/) ──────────────────────┐
│ Tìm kiếm & lọc │ Chi tiết thẻ │ Tạo/sửa thẻ │ Hỏi ai? │ Xin quyền │ Thống kê │ Đánh giá │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ REST API JSON
┌──────────────────────── Lớp nghiệp vụ (server/) ─────────────────────┐
│ auth.py: phiên, phân quyền theo vai trò và mức độ mật                 │
│ search.py: chuẩn hóa tiếng Việt, đồng nghĩa, chấm điểm                │
│ services.py: thẻ, PIC, checklist, xin quyền, tracking, thống kê       │
│ evaluation.py: task, lượt test, baseline                              │
└──────────────────────────────────┬───────────────────────────────────┘
┌──────────────────────── Lớp dữ liệu (SQLite) ────────────────────────┐
│ use_cases · use_case_pics · demo_assets · checklist · people · taxonomy │
│ access_requests · events · search_logs · eval_tasks · eval_runs        │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ chỉ lưu LINK, không copy file
                     ┌─────────────┴─────────────┐
                 OneDrive (sales)            Jira (dev)
```

Nguyên tắc thiết kế: **liên kết thay vì sao chép**. Hệ thống lưu metadata, tóm tắt và link về nguồn gốc. File gốc vẫn nằm ở OneDrive và Jira. Nhờ vậy hệ thống không trở thành một Document Management System (nằm ngoài phạm vi), và không ai phải đổi thói quen lưu file.

## 2. Mô hình dữ liệu

| Bảng | Vai trò | Trường chính |
|---|---|---|
| `use_cases` | Đối tượng trung tâm: một dự án/use case | code, title, summary · **kinh doanh**: client_name, client_alias, industry, problem, business_challenge, business_value, services, onedrive_url · **kỹ thuật**: solution, key_features, technologies, jira_url, lessons_learned · **quản trị**: status, start/end_date, confidentiality, showcase_allowed |
| `use_case_pics` | Ai phụ trách vai trò gì trong dự án | use_case_id, person_id, role (Sales, PM, SA, BA, Dev Lead, QA Lead) |
| `people` | Danh bạ PIC (không phải HR) | full_name, title, department, status (active/busy/left), domains, technologies |
| `users` | Tài khoản đăng nhập | username, role (admin/sales/pm/sa/dev), person_id |
| `demo_assets` | Tài sản demo lưu lâu dài | kind (video/screenshot/slide/link), title, url |
| `checklist` | Checklist thu thập tri thức khi bàn giao | use_case_id, item_key, done, done_by, done_at |
| `taxonomy` | Bộ phân loại cấu hình được | kind (industry/technology/service/problem), value |
| `access_requests` | Xin quyền xem thẻ Mật | use_case_id, user_id, reason, status, decided_by |
| `events` | Ghi nhận sử dụng | type (view/copy_summary/reuse), note |
| `search_logs` | Nhật ký tìm kiếm | query, filters, result_count |
| `eval_tasks`, `eval_runs` | Dữ liệu đánh giá | scenario, expected_codes · method (system/manual), duration_sec, success, relevance |

Quan hệ chính: `use_cases 1—n use_case_pics n—1 people`, `use_cases 1—n demo_assets / checklist / access_requests / events`.

## 3. Phân quyền

**Theo mức độ mật**

| Mức | Ai xem đầy đủ |
|---|---|
| Công khai | Mọi người; có thể dùng ra bên ngoài |
| Nội bộ | Mọi nhân viên đăng nhập |
| Mật | Knowledge Manager, PIC của thẻ, người tạo thẻ, người được duyệt quyền. Người khác chỉ thấy: tên, lĩnh vực, loại bài toán, công nghệ, dịch vụ, tên khách ẩn danh, PIC, có demo hay không |

Khi thẻ Mật bị ẩn, tìm kiếm cũng **không** tìm trong các trường bị ẩn, để tránh lộ thông tin qua kết quả tìm kiếm.

**Theo vai trò nhập liệu** (chỉ với thẻ mình là PIC hoặc người tạo; admin sửa mọi thẻ)

| Vai trò | Thông tin chung | Kinh doanh | Kỹ thuật | PIC | Tạo thẻ |
|---|---|---|---|---|---|
| Sales | ✓ | ✓ | – | ✓ | ✓ |
| PM / SA | ✓ | – | ✓ | ✓ | ✓ |
| Dev | – | – | ✓ | – | – |
| Knowledge Manager | ✓ | ✓ | ✓ | ✓ | ✓ |

**Duyệt yêu cầu xin quyền**: PIC của thẻ hoặc Knowledge Manager.

## 4. Thuật toán tìm kiếm

1. **Chuẩn hóa**: chữ thường, bỏ dấu tiếng Việt (đ → d), bỏ ký tự đặc biệt. "AI y tế" và "ai y te" cho cùng kết quả.
2. **Mở rộng đồng nghĩa**: nhận cụm nhiều từ trước ("y te", "machine learning"), rồi mở rộng thành cả nhóm (y te ↔ healthcare ↔ benh vien…). Từ điển nằm trong `server/search.py` (`SYNONYM_GROUPS`), cần bổ sung theo từ ngữ sales thực sự dùng khi phỏng vấn.
3. **Khớp theo ranh giới từ**: "ai" không khớp nhầm "tai".
4. **AND giữa các khái niệm**: mọi khái niệm trong câu tìm phải xuất hiện, để kết quả không bị loãng.
5. **Chấm điểm**: mỗi khái niệm lấy trọng số cao nhất của trường khớp (tiêu đề 6, lĩnh vực 5, công nghệ/tag/bài toán 4, tóm tắt/dịch vụ 3, giải pháp 2…), cộng điểm thưởng nếu khớp nguyên cụm.
6. **Bộ lọc** áp dụng trước khi chấm điểm. Khi điểm bằng nhau, thẻ được tái sử dụng nhiều hơn xếp trước.

Cách này đủ cho quy mô vài trăm đến vài nghìn thẻ. Với kho lớn hơn có thể chuyển sang SQLite FTS5 hoặc semantic search.
