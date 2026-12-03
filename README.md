# Knowledge Hub: Savvycom KMS (webapp v1.0)

Webapp hệ thống quản lý tri thức dự án cho khóa luận **"Developing a Digital Knowledge Management System for Knowledge Reuse: A Case Study of Savvycom"**.

Bài toán: sales lưu tài liệu dự án trên **OneDrive**, dev lưu trên **Jira**, demo chỉ tồn tại quanh ngày bàn giao. Khi cần use case hay demo cho khách, mọi người phải hỏi nhau vì không có chỗ tra cứu chung.

Hệ thống này **không thay thế** OneDrive hay Jira. Nó là một **lớp tra cứu** đặt lên trên hai nơi đó: mỗi dự án là một **thẻ Use Case** nối phần kinh doanh, phần kỹ thuật, tài sản demo và người phụ trách (PIC).

> ⚠️ Toàn bộ dữ liệu mẫu (khách hàng, dự án, con người, link) là **giả lập**. Thay bằng dữ liệu thật đã ẩn danh khi được phép.

---

## 1. Chạy thử trong 1 phút

Chỉ cần **Python 3.9 trở lên**. Không cần cài thêm thư viện, không cần database server.

```bash
cd savvy-kms
python app.py
```

Mở trình duyệt tại **http://localhost:8000**.

Trên Windows có thể bấm đúp `run.bat`. Trên macOS/Linux chạy `./run.sh`.

| Lệnh | Tác dụng |
|---|---|
| `python app.py --port 8080` | Chạy ở cổng khác |
| `python app.py --reset` | Xóa database, nạp lại dữ liệu mẫu |
| `python app.py --reset --no-seed` | Database trống, chỉ có tài khoản admin |
| `python app.py --host 0.0.0.0` | Cho máy khác trong mạng LAN truy cập (dùng khi test với nhiều người) |
| `python tests/test_api.py` | Chạy bộ kiểm thử tự động |

### Tài khoản demo

| Tài khoản | Mật khẩu | Vai trò | Dùng để demo |
|---|---|---|---|
| `linh` | `demo123` | Sales (PIC healthcare) | Tìm use case, copy mô tả, duyệt yêu cầu xin quyền thẻ UC-002 |
| `minh` | `demo123` | Sales (banking) | Gặp thẻ Mật, xin quyền truy cập |
| `duc` | `demo123` | Project Manager | Sửa phần kỹ thuật, tick checklist bàn giao |
| `khoa` | `demo123` | Solution Architect | Như PM |
| `hung` | `demo123` | Developer | Chỉ sửa được phần kỹ thuật |
| `admin` | `admin123` | Knowledge Manager | Toàn quyền, quản lý bộ phân loại, duyệt quyền Knowledge |

Trang đăng nhập có nút đăng nhập nhanh cho từng tài khoản.

Trong **Yêu cầu quyền** (dự án) và **Knowledge Access** (tài liệu), mỗi tài khoản demo đều có ticket trong **Yêu cầu của tôi** và **Chờ tôi duyệt** khi mới nạp dữ liệu mẫu. Admin đã có quyền xem, nên ticket gửi đi của admin là hồ sơ mẫu đã duyệt từ trước khi nhận vai trò Knowledge Manager.

---

## 2. Chức năng

| Chức năng | Mô tả | Giải quyết vấn đề gì |
|---|---|---|
| **Thẻ Use Case** | Một dự án = một thẻ, gồm 4 nhóm: kinh doanh (sales), kỹ thuật (PM/SA/Dev), demo, quản trị | Nối dữ liệu OneDrive và Jira bị tách rời |
| **Knowledge Repository** | Tra cứu qua hai tab **Tài liệu** và **Dự án / Use case**. Tìm tiếng Việt có hoặc không dấu, tiếng Anh và từ đồng nghĩa | Dùng một mục để tìm tài liệu, dự án và demo |
| **Bộ lọc** | Lĩnh vực, loại bài toán, công nghệ, dịch vụ, trạng thái, có demo, được nêu tên khách | Lọc theo cách khách mô tả yêu cầu |
| **Copy mô tả cho proposal** | Sinh đoạn mô tả sẵn, tự dùng tên ẩn danh nếu khách chưa cho phép showcase | Tái sử dụng nhanh trong proposal |
| **Hỏi ai? (PIC)** | Danh bạ người phụ trách theo lĩnh vực/công nghệ, có trạng thái (đang làm, đang bận, đã nghỉ) | Thay việc "loạn lên hỏi nhau" |
| **Thẻ Mật + xin quyền** | Thẻ Mật chỉ hiện thông tin tóm lược; người dùng gửi lý do, PIC hoặc Knowledge Manager duyệt | Bảo vệ thông tin khách hàng (góp ý của thầy) |
| **Nhập liệu theo vai trò** | Sales chỉ sửa phần kinh doanh, PM/SA/Dev chỉ sửa phần kỹ thuật | Mỗi người điền phần mình nắm |
| **Checklist bàn giao** | 8 mục cần làm trước khi tắt môi trường (quay video demo, gắn link…) | Demo không bị mất sau bàn giao |
| **Tài sản demo** | Video, ảnh, slide lưu lâu dài (link OneDrive) | Thay cho môi trường demo tạm thời |
| **Ghi nhận tái sử dụng** | Lượt xem, lượt copy, "đánh dấu đã tái sử dụng" kèm mục đích | Đo knowledge reuse |
| **Thống kê** | Độ phủ demo, độ đầy đủ checklist, top tái sử dụng, **từ khóa tìm không ra** | Biết kho còn thiếu gì |
| **Bộ phân loại** | Danh sách lĩnh vực, bài toán, công nghệ, dịch vụ sửa được trên giao diện | Cập nhật theo kết quả phỏng vấn mà không sửa code |

---

## 3. Kịch bản demo đề xuất (khoảng 5 phút)

1. Đăng nhập **linh**. Gõ `AI y tế` → ra 3 thẻ dùng AI cho y tế (bệnh viện, nhà thuốc, bảo hiểm sức khỏe). Thử gõ không dấu `ai y te`, kết quả giống hệt.
2. Mở **UC-001** → bấm **Copy đoạn mô tả cho proposal** → dán vào Notepad. Bấm **Đánh dấu đã tái sử dụng**.
3. Mở **Hỏi ai?** → lọc **Logistics** → thấy người đã nghỉ bị xếp cuối, kèm gợi ý hỏi người cùng dự án.
4. Đăng xuất, vào **minh** → mở **UC-002** (thẻ Mật) → chỉ thấy thông tin tóm lược. Yêu cầu xin quyền đã được gửi sẵn.
5. Vào lại **linh** (PIC của UC-002) → **Yêu cầu quyền** → Duyệt. Vào **minh** xem lại: thấy đầy đủ.
6. Vào **minh** rồi mở **Knowledge Access**. Trong **Yêu cầu của tôi**, Minh theo dõi ticket xin xem tài liệu AI y tế thuộc **UC-002**, do Linh phụ trách. Trong **Chờ tôi duyệt**, Minh có thể duyệt hoặc từ chối ticket của Linh xin xem tài liệu eKYC thuộc **UC-005**.
7. Vào **linh**, mở lại **Knowledge Access** để xem kết quả ticket eKYC và duyệt ticket AI y tế của Minh. Sau khi được duyệt, người gửi mở lại tài liệu từ ticket để xem nội dung. Có thể thử gửi yêu cầu mới bằng tài liệu hạn chế thuộc **UC-008** khi đăng nhập bằng **linh**.
8. **Thống kê** → xem phần "Tìm mà không ra".

---

## 4. Giao diện (v0.2)

Giao diện dựng theo ngôn ngữ thiết kế trong file design.md của nhóm: nền kem, thẻ trắng bo 16, chữ navy, **một sắc vàng duy nhất cho hành động chính** trên mỗi màn, pill trạng thái có dot, icon outline đặt trong ô pastel, hairline vàng dưới app bar ở màn danh sách/chi tiết. Ứng dụng không dùng logo hay thương hiệu của bên thứ ba.

- **Một mẫu lặp lại cho mọi danh sách**: ô tìm kiếm dạng pill → hàng chip trạng thái (có số đếm) → chip lọc phụ → thẻ entity (`#mã` + trạng thái ở hàng đầu).
- **Chi tiết**: header + timeline trạng thái (Đang triển khai → Đã bàn giao → Đã đóng) + các khối thông tin + khối đính kèm.
- **Trang chủ** = lời chào + ô tìm kiếm + 8 lối tắt + "Mới cập nhật" + việc cần xử lý.
- **Responsive**: desktop có sidebar; màn hẹp (≤ 900px) chuyển sang bottom nav + nút FAB vàng ở giữa, sheet trượt từ dưới lên.
- **Dark mode** tự bật theo cài đặt hệ điều hành.
- Font **Plus Jakarta Sans** được tự host trong `static/fonts/` (giấy phép SIL OFL, có đủ dấu tiếng Việt), nên chạy được cả khi không có mạng.
- Token màu, bo góc, bóng nằm ở đầu `static/css/style.css`; bộ icon tự vẽ ở `static/js/icons.js`.

### Polish v0.3 (theo skill impeccable: audit → polish)

- Tương phản đạt WCAG AA: pill xanh, badge, nút Xóa, viền ô nhập (≥ 3:1).
- Focus ring thống nhất cho mọi control; hộp thoại giữ focus bên trong và trả focus khi đóng; toast được trình đọc màn hình thông báo.
- Thẻ kết quả dùng link phủ toàn thẻ, không còn nút lồng trong link; chip lọc dùng `aria-pressed`; landmark `nav` có nhãn; mỗi trang một `h1`.
- Skeleton khi chuyển trang chậm; nút có trạng thái đang xử lý, chặn bấm hai lần.
- `prefers-reduced-motion` có chủ đích: bỏ chuyển động trượt, giữ phản hồi trạng thái.
- Bỏ eyebrow chữ in hoa và thanh màu trái ngoài Notice card; dọn hơn 60 inline style thành class.

## 5. Cấu trúc thư mục

```
savvy-kms/
├── app.py                  # Điểm khởi chạy
├── run.bat / run.sh        # Chạy nhanh trên Windows / macOS-Linux
├── server/                 # Backend (Python, chỉ thư viện chuẩn)
│   ├── db.py               # Schema SQLite và kết nối
│   ├── auth.py             # Đăng nhập, phiên, quy tắc phân quyền theo vai trò
│   ├── search.py           # Chuẩn hóa tiếng Việt, từ đồng nghĩa, chấm điểm liên quan
│   ├── services.py         # Nghiệp vụ: thẻ, tìm kiếm, PIC, xin quyền, checklist, thống kê
│   ├── evaluation.py       # Module đánh giá (task, lượt test, baseline, CSV)
│   ├── http_app.py         # REST API + phục vụ file giao diện
│   └── seed.py             # Dữ liệu mẫu giả lập
├── static/                 # Frontend (HTML/CSS/JavaScript thuần, không cần build)
│   ├── index.html
│   ├── css/style.css
│   ├── fonts/              # Plus Jakarta Sans (OFL) tự host
│   └── js/ (icons.js, api.js, ui.js, views.js, eval.js, app.js)
├── data/kms.db             # Database, tự tạo khi chạy lần đầu
├── tests/test_api.py       # Kiểm thử tự động các luồng chính
└── docs/
    ├── architecture.md     # Kiến trúc, mô hình dữ liệu, phân quyền
    ├── api.md              # Danh sách API
    └── thesis-mapping.md   # Liên hệ với khóa luận, việc cần làm sau khảo sát, lộ trình
```

## 6. Lựa chọn công nghệ

- **Python thư viện chuẩn + SQLite**: chạy được trên mọi máy chỉ với Python, không cần cài gì thêm, dễ mang đi demo và dễ giải thích trong khóa luận.
- **Frontend JavaScript thuần**: không có bước build, sửa file là thấy ngay.
- **Không dùng AI**: đúng phạm vi đã chốt. Tìm kiếm dựa trên metadata, chuẩn hóa tiếng Việt và từ điển đồng nghĩa. Semantic search để ở hướng phát triển.

Đây là webapp để nghiên cứu và đánh giá, chưa phải bản triển khai thật. Xem `docs/thesis-mapping.md` phần "Giới hạn" và "Lộ trình".

## DKMS v1.0 — Chapter 2 alignment

**Knowledge Repository** giúp tìm tài liệu kỹ thuật, kinh nghiệm triển khai và thông tin ngành từ các dự án trước để tái sử dụng. Trang chi tiết cho phép ghi nhận tái sử dụng, gửi phản hồi hoặc xin quyền xem nội dung hạn chế. PIC hoặc Knowledge Manager duyệt yêu cầu trong **Knowledge Access**. **Knowledge Analytics** xếp hạng PIC theo số dự án đã tham gia, sau đó theo số mục tri thức đã xuất bản.

See `docs/v1-requirements.md` for FR mapping and limitations. Run `python tests/test_api.py` to verify the API. The application is intended for local evaluation with synthetic data; change demo credentials and establish production security controls before any real deployment.
