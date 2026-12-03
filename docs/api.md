# REST API

Mọi API trả về JSON (trừ xuất CSV). Phiên đăng nhập lưu trong cookie `kms_session`. Lỗi trả về `{"error": "thông báo"}` kèm mã HTTP 400/401/403/404.

## Đăng nhập
| Method | Đường dẫn | Mô tả |
|---|---|---|
| POST | `/api/login` | `{username, password}` |
| POST | `/api/logout` | |
| GET | `/api/me` | Người dùng hiện tại |

## Thẻ Use Case
| Method | Đường dẫn | Mô tả |
|---|---|---|
| GET | `/api/use-cases` | Tìm kiếm. Tham số: `q`, `industry`, `technology`, `service`, `problem`, `status`, `confidentiality`, `has_demo=1`, `showcase=1`, `pic` (person_id), `sort` (relevance/newest/popular/completeness) |
| POST | `/api/use-cases` | Tạo thẻ (chỉ lưu các trường vai trò được phép) |
| GET | `/api/use-cases/{id}` | Chi tiết (ghi 1 lượt xem; thêm `?nolog=1` để không ghi) |
| PUT | `/api/use-cases/{id}` | Sửa. Có thể kèm `pics: [{person_id, role}]`, `demo_assets: [{kind, title, url}]` |
| DELETE | `/api/use-cases/{id}` | Xóa (Knowledge Manager) |
| POST | `/api/use-cases/{id}/checklist` | `{item_key, done}` |
| POST | `/api/use-cases/{id}/events` | `{type: "copy_summary" \| "reuse", note}` |
| POST | `/api/use-cases/{id}/access-requests` | `{reason}`: xin quyền xem thẻ Mật |

## Xin quyền
| Method | Đường dẫn | Mô tả |
|---|---|---|
| GET | `/api/access-requests` | `{mine, to_decide}` |
| POST | `/api/access-requests/{id}/decide` | `{decision: "approved" \| "rejected"}` |

## Người phụ trách, phân loại, thống kê
| Method | Đường dẫn | Mô tả |
|---|---|---|
| GET | `/api/people` | Tham số `q`, `domain`, `technology`, `status` |
| POST / PUT | `/api/people`, `/api/people/{id}` | Thêm/sửa (Knowledge Manager) |
| GET | `/api/taxonomy` | Bộ phân loại + nhãn trạng thái + checklist |
| POST / DELETE | `/api/taxonomy` | `{kind, value}` (Knowledge Manager) |
| GET | `/api/stats` | Số liệu cho trang Thống kê |

## Đánh giá
| Method | Đường dẫn | Mô tả |
|---|---|---|
| GET | `/api/eval/tasks` | Danh sách task (đáp án chỉ trả cho Knowledge Manager) |
| POST / PUT | `/api/eval/tasks`, `/api/eval/tasks/{id}` | `{title, scenario, expected_codes, required_count}` |
| POST | `/api/eval/runs` | Bắt đầu lượt test bằng hệ thống `{task_id, participant, participant_role}` |
| POST | `/api/eval/runs/{id}/finish` | `{found_codes, relevance, note}`: hệ thống tự tính thời gian và đúng/sai |
| POST | `/api/eval/manual-runs` | Nhập baseline `{task_id, duration_sec, found_codes, relevance, …}` |
| GET | `/api/eval/results` | Bảng tổng hợp theo task và từng lượt |
| GET | `/api/eval/export.csv` | Xuất toàn bộ lượt test ra CSV (mở được bằng Excel) |
