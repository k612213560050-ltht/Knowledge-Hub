"""Dữ liệu mẫu GIẢ LẬP để demo. Tên khách hàng, dự án, con người đều là hư cấu.

Khi có dữ liệu thật (đã ẩn danh), thay nội dung các danh sách bên dưới
hoặc nhập trực tiếp qua giao diện.
"""
import json
import random

from . import auth, db

TAXONOMY = {
    "industry": ["Healthcare", "Banking & Finance", "E-commerce & Retail", "Logistics", "Education",
                 "Real Estate", "Manufacturing", "Travel & Hospitality", "Insurance", "Media & Entertainment"],
    "technology": ["AI/ML", "Computer Vision", "NLP/Chatbot", "React", "Angular", "Node.js", "Java Spring",
                   ".NET", "Python", "Flutter", "React Native", "iOS Swift", "Android Kotlin", "AWS", "Azure",
                   "Blockchain", "IoT", "Power BI", "PostgreSQL", "MongoDB", "Kubernetes"],
    "service": ["Custom Software Development", "Mobile App Development", "Dedicated Team", "IT Consulting",
                "Digital Transformation", "QA & Testing", "Cloud Migration", "UI/UX Design", "Maintenance & Support"],
    "problem": ["Số hóa quy trình", "Trải nghiệm khách hàng", "Tự động hóa vận hành", "Phân tích dữ liệu",
                "Thanh toán & ví điện tử", "Định danh điện tử (eKYC)", "Quản lý chuỗi cung ứng",
                "Nền tảng thương mại", "Hiện đại hóa hệ thống cũ"],
}

# key: (họ tên, chức danh, phòng ban, trạng thái, domains, technologies)
PEOPLE = {
    "linh": ("Nguyễn Thùy Linh", "Account Manager", "Sales", "active", ["Healthcare", "Insurance"], []),
    "minh": ("Trần Quang Minh", "Senior Sales Executive", "Sales", "active", ["Banking & Finance", "Real Estate"], []),
    "ha": ("Phạm Thu Hà", "Presales Consultant", "Sales", "busy", ["E-commerce & Retail", "Logistics"], ["AI/ML"]),
    "duc": ("Lê Văn Đức", "Project Manager", "Delivery", "active", ["Healthcare", "Education"], ["React", "Node.js"]),
    "trang": ("Vũ Minh Trang", "Project Manager", "Delivery", "busy", ["Banking & Finance"], ["Java Spring", "Flutter"]),
    "khoa": ("Đỗ Đăng Khoa", "Solution Architect", "Technology", "active", ["Healthcare", "Banking & Finance"], ["AI/ML", "Computer Vision", "AWS", "Python"]),
    "nam": ("Hoàng Nhật Nam", "Solution Architect", "Technology", "active", ["E-commerce & Retail", "Logistics"], ["Kubernetes", "Azure", "Node.js", "Blockchain"]),
    "an": ("Bùi Thanh An", "Business Analyst", "Delivery", "active", ["Healthcare", "Insurance"], []),
    "phuong": ("Ngô Lan Phương", "Tech Lead", "Engineering", "active", ["Banking & Finance"], ["Java Spring", "Angular", "PostgreSQL"]),
    "tuan": ("Đinh Anh Tuấn", "Tech Lead", "Engineering", "busy", ["E-commerce & Retail", "Education"], ["React Native", "Flutter", "React"]),
    "hung": ("Phan Gia Hưng", "AI Engineer Lead", "Engineering", "active", ["Healthcare", "Manufacturing"], ["AI/ML", "Computer Vision", "NLP/Chatbot", "Python"]),
    "mai": ("Trịnh Ngọc Mai", "QA Lead", "Engineering", "active", ["Banking & Finance", "Healthcare"], []),
    "quan": ("Lý Hoàng Quân", "Project Manager", "Delivery", "left", ["Logistics", "Manufacturing"], ["IoT", ".NET"]),
    "thao": ("Mạc Phương Thảo", "Knowledge Manager", "PMO", "active", [], []),
}

USERS = [
    ("admin", "admin123", "thao", "admin"),
    ("linh", "demo123", "linh", "sales"),
    ("minh", "demo123", "minh", "sales"),
    ("duc", "demo123", "duc", "pm"),
    ("khoa", "demo123", "khoa", "sa"),
    ("hung", "demo123", "hung", "dev"),
]

ALL_CHECK = ["summary", "business_info", "tech_info", "demo_video", "screenshots", "links", "confidentiality", "lessons"]

USE_CASES = [
    dict(code="UC-001", title="Ứng dụng đặt lịch khám và tư vấn từ xa", industry="Healthcare", problem="Trải nghiệm khách hàng",
         client_name="Bệnh viện Đa khoa An Khang", client_alias="Một bệnh viện tư nhân tại Hà Nội",
         summary="App mobile cho bệnh nhân đặt lịch khám, khám từ xa qua video và xem kết quả xét nghiệm. Giảm 40% thời gian chờ tại quầy tiếp đón.",
         business_challenge="Bệnh nhân phải xếp hàng lấy số, quá tải giờ cao điểm, không có kênh tư vấn sau khám.",
         solution="App Flutter cho bệnh nhân, web quản trị React cho bệnh viện, tích hợp HIS hiện có qua API, video call WebRTC.",
         key_features="Đặt lịch theo bác sĩ; nhắc lịch; khám từ xa; xem kết quả xét nghiệm; thanh toán online",
         business_value="Giảm 40% thời gian chờ, 25% lượt khám tái khám chuyển sang online.",
         technologies=["Flutter", "React", "Node.js", "AWS", "PostgreSQL"], services=["Mobile App Development", "UI/UX Design"],
         tags=["telemedicine", "booking", "HIS integration"], status="handed_over", start_date="2024-03-01", end_date="2024-11-15",
         confidentiality="internal", showcase_allowed=1, pics=[("linh", "Sales"), ("duc", "PM"), ("khoa", "SA"), ("an", "BA")],
         demos=[("video", "Video demo luồng đặt lịch"), ("screenshot", "Bộ ảnh màn hình app bệnh nhân"), ("slide", "Case study 1 trang")],
         done=ALL_CHECK, lessons="Tích hợp HIS mất gấp đôi dự kiến do tài liệu API cũ, nên khảo sát HIS từ giai đoạn presales."),
    dict(code="UC-002", title="Hệ thống AI hỗ trợ đọc phim X-quang phổi", industry="Healthcare", problem="Tự động hóa vận hành",
         client_name="MedVision Clinic Chain", client_alias="Chuỗi phòng khám chẩn đoán hình ảnh",
         summary="Mô hình computer vision đánh dấu vùng nghi bất thường trên phim X-quang phổi, giúp bác sĩ ưu tiên ca cần đọc trước.",
         business_challenge="Thiếu bác sĩ chẩn đoán hình ảnh, thời gian trả kết quả kéo dài 1-2 ngày.",
         solution="Mô hình CNN huấn luyện trên dữ liệu đã ẩn danh của khách, triển khai trên AWS, tích hợp PACS, giao diện duyệt kết quả cho bác sĩ.",
         key_features="Phát hiện vùng bất thường; xếp hạng ưu tiên ca; heatmap giải thích; bác sĩ xác nhận/sửa kết quả",
         business_value="Thời gian trả kết quả ca ưu tiên giảm từ 24 giờ xuống dưới 2 giờ.",
         technologies=["AI/ML", "Computer Vision", "Python", "AWS", "React"], services=["Custom Software Development", "IT Consulting"],
         tags=["medical imaging", "PACS", "deep learning"], status="handed_over", start_date="2024-06-01", end_date="2025-04-30",
         confidentiality="confidential", showcase_allowed=0, pics=[("linh", "Sales"), ("khoa", "SA"), ("hung", "Dev Lead")],
         demos=[("video", "Video demo đọc phim (dữ liệu ẩn danh)"), ("slide", "Slide kiến trúc giải pháp")],
         done=["summary", "business_info", "tech_info", "demo_video", "links", "confidentiality"],
         lessons="Cần quy trình ẩn danh dữ liệu y tế được khách duyệt trước khi huấn luyện; độ chính xác phải do bác sĩ của khách nghiệm thu."),
    dict(code="UC-003", title="Chatbot tư vấn sức khỏe và sàng lọc triệu chứng", industry="Healthcare", problem="Trải nghiệm khách hàng",
         client_name="HealthPlus Pharmacy", client_alias="Chuỗi nhà thuốc bán lẻ",
         summary="Chatbot trên website và Zalo trả lời câu hỏi thường gặp, sàng lọc triệu chứng cơ bản và chuyển dược sĩ khi cần.",
         business_challenge="Tổng đài quá tải, 70% câu hỏi lặp lại về thuốc và giờ mở cửa.",
         solution="Chatbot NLP tiếng Việt kết hợp kịch bản do dược sĩ duyệt, chuyển tiếp sang người thật, dashboard thống kê câu hỏi.",
         key_features="Hỏi đáp FAQ; sàng lọc triệu chứng theo kịch bản; chuyển dược sĩ; tra cứu tồn kho cửa hàng gần nhất",
         business_value="Tự động xử lý 60% hội thoại, giảm 35% cuộc gọi tổng đài.",
         technologies=["NLP/Chatbot", "AI/ML", "Python", "Azure", "React"], services=["Custom Software Development"],
         tags=["chatbot", "zalo", "pharmacy"], status="handed_over", start_date="2025-01-10", end_date="2025-07-20",
         confidentiality="internal", showcase_allowed=1, pics=[("ha", "Sales"), ("duc", "PM"), ("hung", "Dev Lead")],
         demos=[("video", "Video hội thoại mẫu")], done=["summary", "business_info", "tech_info", "demo_video", "links"],
         lessons="Kịch bản y tế phải có dược sĩ duyệt và câu miễn trừ rõ ràng."),
    dict(code="UC-004", title="Hệ thống quản lý phòng khám (Clinic Management)", industry="Healthcare", problem="Số hóa quy trình",
         client_name="Nha khoa Smile Care", client_alias="Chuỗi nha khoa 12 chi nhánh",
         summary="Phần mềm quản lý lịch hẹn, hồ sơ bệnh án điện tử, kho vật tư và doanh thu cho chuỗi nha khoa nhiều chi nhánh.",
         business_challenge="Mỗi chi nhánh dùng Excel riêng, không có số liệu tổng hợp.",
         solution="Web app đa chi nhánh, phân quyền theo vai trò, báo cáo Power BI.",
         key_features="Lịch hẹn; hồ sơ bệnh án; kho vật tư; báo cáo doanh thu theo chi nhánh",
         business_value="Báo cáo tổng hợp từ 3 ngày xuống tức thời.",
         technologies=[".NET", "Angular", "Azure", "Power BI"], services=["Custom Software Development", "Digital Transformation"],
         tags=["EMR", "multi-branch"], status="ongoing", start_date="2025-09-01", end_date=None,
         confidentiality="internal", showcase_allowed=0, pics=[("linh", "Sales"), ("duc", "PM")], demos=[], done=["summary", "business_info", "links"],
         lessons=None),
    dict(code="UC-005", title="Định danh điện tử eKYC cho ứng dụng ngân hàng số", industry="Banking & Finance", problem="Định danh điện tử (eKYC)",
         client_name="NovaBank", client_alias="Một ngân hàng thương mại cổ phần",
         summary="Mở tài khoản online trong 5 phút: chụp CCCD, OCR, so khớp khuôn mặt và kiểm tra liveness.",
         business_challenge="Khách phải ra quầy mở tài khoản, tỷ lệ bỏ dở đăng ký online cao.",
         solution="SDK eKYC tích hợp app ngân hàng, OCR CCCD, face matching, liveness detection, đối soát C06.",
         key_features="OCR CCCD; so khớp khuôn mặt; chống giả mạo; luồng duyệt thủ công cho ca nghi ngờ",
         business_value="Tỷ lệ hoàn tất mở tài khoản online tăng từ 35% lên 78%.",
         technologies=["AI/ML", "Computer Vision", "Java Spring", "Android Kotlin", "iOS Swift"], services=["Custom Software Development", "Mobile App Development"],
         tags=["eKYC", "onboarding", "OCR", "liveness"], status="handed_over", start_date="2023-08-01", end_date="2024-05-30",
         confidentiality="confidential", showcase_allowed=0, pics=[("minh", "Sales"), ("trang", "PM"), ("khoa", "SA"), ("phuong", "Dev Lead")],
         demos=[("video", "Video luồng mở tài khoản"), ("slide", "Slide giải pháp eKYC")], done=ALL_CHECK,
         lessons="Yêu cầu bảo mật ngân hàng rất khắt khe: chuẩn bị sẵn tài liệu pentest và kiến trúc on-premise."),
    dict(code="UC-006", title="Ví điện tử và thanh toán QR cho chuỗi bán lẻ", industry="Banking & Finance", problem="Thanh toán & ví điện tử",
         client_name="PayGo Fintech", client_alias="Một công ty fintech khởi nghiệp",
         summary="Ví điện tử với nạp/rút, chuyển tiền, thanh toán QR tại cửa hàng và tích điểm khách hàng thân thiết.",
         business_challenge="Cần ra mắt MVP nhanh trong 6 tháng để gọi vốn vòng tiếp theo.",
         solution="App React Native, backend microservices Node.js trên Kubernetes, tích hợp cổng Napas.",
         key_features="Nạp/rút; chuyển tiền; QR thanh toán; tích điểm; quản trị merchant",
         business_value="Ra mắt MVP đúng hạn, đạt 50.000 người dùng sau 3 tháng.",
         technologies=["React Native", "Node.js", "Kubernetes", "AWS", "MongoDB"], services=["Mobile App Development", "Dedicated Team"],
         tags=["e-wallet", "QR", "napas", "MVP"], status="handed_over", start_date="2023-02-01", end_date="2023-08-31",
         confidentiality="public", showcase_allowed=1, pics=[("minh", "Sales"), ("trang", "PM"), ("nam", "SA"), ("tuan", "Dev Lead")],
         demos=[("video", "Video demo app ví"), ("screenshot", "Ảnh màn hình chính"), ("slide", "Case study công khai")], done=ALL_CHECK,
         lessons="Làm MVP fintech: chốt sớm danh sách tính năng cấp phép, tránh phát sinh do yêu cầu pháp lý."),
    dict(code="UC-007", title="Hiện đại hóa core lending từ hệ thống cũ", industry="Banking & Finance", problem="Hiện đại hóa hệ thống cũ",
         client_name="Credit One Finance", client_alias="Một công ty tài chính tiêu dùng",
         summary="Chuyển hệ thống xét duyệt khoản vay từ nền tảng cũ sang kiến trúc microservices, giảm thời gian duyệt hồ sơ.",
         business_challenge="Hệ thống cũ khó mở rộng, mỗi thay đổi sản phẩm vay mất 2-3 tháng.",
         solution="Tách dần module theo strangler pattern, Java Spring microservices, rule engine cho chính sách tín dụng.",
         key_features="Rule engine chấm điểm; luồng duyệt nhiều cấp; tích hợp CIC; báo cáo rủi ro",
         business_value="Thời gian ra mắt sản phẩm vay mới giảm từ 3 tháng xuống 3 tuần.",
         technologies=["Java Spring", "Angular", "PostgreSQL", "Kubernetes"], services=["Dedicated Team", "IT Consulting"],
         tags=["lending", "legacy migration", "microservices"], status="ongoing", start_date="2025-03-01", end_date=None,
         confidentiality="confidential", showcase_allowed=0, pics=[("minh", "Sales"), ("trang", "PM"), ("phuong", "Dev Lead")],
         demos=[], done=["summary", "business_info", "tech_info"], lessons=None),
    dict(code="UC-008", title="Dashboard phân tích rủi ro tín dụng", industry="Banking & Finance", problem="Phân tích dữ liệu",
         client_name="NovaBank", client_alias="Một ngân hàng thương mại cổ phần",
         summary="Dashboard Power BI theo dõi nợ xấu, cảnh báo sớm khoản vay có nguy cơ, mô hình dự báo vỡ nợ.",
         business_challenge="Báo cáo rủi ro làm thủ công hàng tuần từ nhiều nguồn dữ liệu.",
         solution="Data pipeline Python, data warehouse, mô hình ML dự báo vỡ nợ, dashboard Power BI.",
         key_features="Cảnh báo sớm; phân tích danh mục; dự báo vỡ nợ; báo cáo tự động",
         business_value="Phát hiện sớm hơn 30 ngày với 65% khoản vay chuyển nợ xấu.",
         technologies=["Python", "AI/ML", "Power BI", "Azure"], services=["IT Consulting", "Custom Software Development"],
         tags=["risk", "BI", "credit scoring"], status="handed_over", start_date="2024-07-01", end_date="2025-01-31",
         confidentiality="internal", showcase_allowed=0, pics=[("minh", "Sales"), ("khoa", "SA"), ("hung", "Dev Lead")],
         demos=[("screenshot", "Ảnh dashboard (dữ liệu giả)")], done=["summary", "business_info", "tech_info", "screenshots", "links"],
         lessons="Dữ liệu ngân hàng không được ra ngoài: phải làm việc trên máy ảo của khách."),
    dict(code="UC-009", title="Nền tảng thương mại điện tử đa kênh", industry="E-commerce & Retail", problem="Nền tảng thương mại",
         client_name="FashionHub", client_alias="Một thương hiệu thời trang nội địa",
         summary="Website và app bán hàng đồng bộ tồn kho với cửa hàng, Shopee, Lazada; quản lý đơn hàng tập trung.",
         business_challenge="Bán trên 5 kênh, tồn kho lệch nhau gây hủy đơn.",
         solution="Headless commerce, đồng bộ tồn kho qua API sàn, OMS tập trung.",
         key_features="Đồng bộ tồn kho; OMS; khuyến mãi đa kênh; app khách hàng thân thiết",
         business_value="Tỷ lệ hủy đơn do hết hàng giảm 80%.",
         technologies=["React", "Node.js", "MongoDB", "AWS", "React Native"], services=["Custom Software Development", "Mobile App Development"],
         tags=["omnichannel", "OMS", "marketplace integration"], status="handed_over", start_date="2024-01-15", end_date="2024-09-30",
         confidentiality="public", showcase_allowed=1, pics=[("ha", "Sales"), ("duc", "PM"), ("nam", "SA"), ("tuan", "Dev Lead")],
         demos=[("video", "Video demo đồng bộ tồn kho"), ("slide", "Case study")], done=ALL_CHECK,
         lessons="API các sàn thay đổi thường xuyên, cần lớp adapter riêng và giám sát lỗi đồng bộ."),
    dict(code="UC-010", title="Gợi ý sản phẩm cá nhân hóa bằng AI", industry="E-commerce & Retail", problem="Trải nghiệm khách hàng",
         client_name="MegaMart Online", client_alias="Một siêu thị trực tuyến",
         summary="Hệ thống gợi ý sản phẩm theo hành vi mua sắm, tăng giá trị đơn hàng trung bình.",
         business_challenge="Trang chủ hiển thị giống nhau cho mọi khách, tỷ lệ chuyển đổi thấp.",
         solution="Mô hình collaborative filtering + content-based, API gợi ý thời gian thực, A/B testing.",
         key_features="Gợi ý trang chủ; sản phẩm thường mua cùng; email cá nhân hóa; A/B test",
         business_value="Giá trị đơn trung bình tăng 18%.",
         technologies=["AI/ML", "Python", "AWS", "Node.js"], services=["Custom Software Development", "IT Consulting"],
         tags=["recommendation", "personalization"], status="handed_over", start_date="2024-10-01", end_date="2025-03-31",
         confidentiality="internal", showcase_allowed=1, pics=[("ha", "Sales"), ("nam", "SA"), ("hung", "Dev Lead")],
         demos=[("video", "Video demo gợi ý")], done=["summary", "business_info", "tech_info", "demo_video", "confidentiality"],
         lessons="Cần ít nhất 6 tháng dữ liệu hành vi; dự án cold-start nên bắt đầu bằng luật đơn giản."),
    dict(code="UC-011", title="App bán hàng cho đội ngũ sale thị trường (DMS)", industry="E-commerce & Retail", problem="Số hóa quy trình",
         client_name="Vina Beverage", client_alias="Một doanh nghiệp đồ uống",
         summary="App cho nhân viên thị trường đặt hàng, check-in điểm bán, chụp ảnh trưng bày; quản lý tuyến bán hàng.",
         business_challenge="Đặt hàng qua giấy và điện thoại, không kiểm soát được việc viếng thăm điểm bán.",
         solution="App Flutter offline-first, đồng bộ khi có mạng, web quản trị tuyến.",
         key_features="Check-in GPS; đặt hàng offline; chụp ảnh trưng bày; KPI nhân viên",
         business_value="Số điểm bán được viếng thăm đúng tuyến tăng 30%.",
         technologies=["Flutter", "Java Spring", "PostgreSQL", "Azure"], services=["Mobile App Development"],
         tags=["DMS", "offline-first", "field sales"], status="closed", start_date="2022-05-01", end_date="2022-12-31",
         confidentiality="internal", showcase_allowed=1, pics=[("ha", "Sales"), ("quan", "PM"), ("tuan", "Dev Lead")],
         demos=[], done=["summary", "business_info", "tech_info"], lessons="Môi trường demo đã tắt sau bàn giao, không còn video."),
    dict(code="UC-012", title="Hệ thống quản lý vận tải và theo dõi xe (TMS)", industry="Logistics", problem="Quản lý chuỗi cung ứng",
         client_name="FastTrans Logistics", client_alias="Một công ty vận tải",
         summary="Điều phối chuyến xe, theo dõi GPS thời gian thực, app tài xế xác nhận giao hàng bằng ảnh và chữ ký.",
         business_challenge="Điều phối qua điện thoại, khách không biết đơn hàng đang ở đâu.",
         solution="Web điều phối, app tài xế, tích hợp thiết bị GPS, tối ưu tuyến cơ bản.",
         key_features="Điều phối chuyến; GPS realtime; ePOD; tối ưu tuyến; cổng tra cứu cho khách",
         business_value="Chi phí nhiên liệu giảm 12%, cuộc gọi hỏi trạng thái giảm 50%.",
         technologies=[".NET", "Angular", "IoT", "Azure", "Android Kotlin"], services=["Custom Software Development", "Mobile App Development"],
         tags=["TMS", "GPS", "ePOD", "fleet"], status="handed_over", start_date="2023-04-01", end_date="2024-01-31",
         confidentiality="internal", showcase_allowed=1, pics=[("ha", "Sales"), ("quan", "PM"), ("nam", "SA")],
         demos=[("video", "Video demo điều phối"), ("screenshot", "Ảnh app tài xế")], done=ALL_CHECK,
         lessons="PM cũ đã nghỉ, liên hệ SA để hỏi chi tiết kỹ thuật."),
    dict(code="UC-013", title="Truy xuất nguồn gốc nông sản bằng blockchain", industry="Logistics", problem="Quản lý chuỗi cung ứng",
         client_name="GreenFarm Coop", client_alias="Một hợp tác xã nông nghiệp",
         summary="Mã QR trên sản phẩm cho người mua xem hành trình từ trang trại đến kệ hàng, dữ liệu ghi trên blockchain.",
         business_challenge="Cần chứng minh nguồn gốc để xuất khẩu và vào siêu thị.",
         solution="Hyperledger, app ghi nhật ký canh tác, cổng tra cứu QR.",
         key_features="Nhật ký canh tác; QR truy xuất; chứng nhận; cổng cho nhà phân phối",
         business_value="Đủ điều kiện vào 2 chuỗi siêu thị lớn.",
         technologies=["Blockchain", "Node.js", "React", "Flutter"], services=["Custom Software Development", "IT Consulting"],
         tags=["traceability", "QR", "agritech"], status="handed_over", start_date="2023-09-01", end_date="2024-04-30",
         confidentiality="public", showcase_allowed=1, pics=[("ha", "Sales"), ("nam", "SA")],
         demos=[("video", "Video quét QR truy xuất")], done=["summary", "business_info", "tech_info", "demo_video", "confidentiality"],
         lessons=None),
    dict(code="UC-014", title="Hệ thống quản lý kho thông minh (WMS)", industry="Logistics", problem="Tự động hóa vận hành",
         client_name="ColdChain VN", client_alias="Một công ty kho lạnh",
         summary="Quản lý nhập/xuất kho bằng barcode, giám sát nhiệt độ kho lạnh bằng cảm biến IoT, cảnh báo vượt ngưỡng.",
         business_challenge="Hàng hỏng do nhiệt độ không được phát hiện kịp, kiểm kê thủ công.",
         solution="WMS web + app quét mã, cảm biến IoT gửi dữ liệu lên Azure IoT Hub.",
         key_features="Barcode; vị trí kệ; cảm biến nhiệt; cảnh báo; báo cáo tồn",
         business_value="Hàng hỏng do nhiệt độ giảm 90%.",
         technologies=["IoT", ".NET", "Azure", "React"], services=["Custom Software Development", "Digital Transformation"],
         tags=["WMS", "cold chain", "sensor"], status="ongoing", start_date="2025-06-01", end_date=None,
         confidentiality="internal", showcase_allowed=0, pics=[("ha", "Sales"), ("nam", "SA")], demos=[], done=["summary"], lessons=None),
    dict(code="UC-015", title="Nền tảng học trực tuyến (LMS) cho doanh nghiệp", industry="Education", problem="Số hóa quy trình",
         client_name="SkillUp Academy", client_alias="Một đơn vị đào tạo doanh nghiệp",
         summary="LMS với khóa học video, bài kiểm tra, lộ trình học theo vị trí và báo cáo tiến độ cho HR.",
         business_challenge="Đào tạo trực tiếp tốn kém, không đo được hiệu quả.",
         solution="LMS web React + app, lưu video trên AWS, SCORM, báo cáo cho quản lý.",
         key_features="Khóa học video; quiz; lộ trình; chứng chỉ; báo cáo HR",
         business_value="Chi phí đào tạo giảm 45%.",
         technologies=["React", "Node.js", "AWS", "React Native"], services=["Custom Software Development", "UI/UX Design"],
         tags=["LMS", "e-learning", "SCORM"], status="handed_over", start_date="2024-02-01", end_date="2024-08-31",
         confidentiality="public", showcase_allowed=1, pics=[("linh", "Sales"), ("duc", "PM"), ("tuan", "Dev Lead")],
         demos=[("video", "Video demo LMS"), ("slide", "Case study")], done=ALL_CHECK, lessons=None),
    dict(code="UC-016", title="Gia sư AI chấm bài và luyện nói tiếng Anh", industry="Education", problem="Trải nghiệm khách hàng",
         client_name="EnglishBee", client_alias="Một trung tâm tiếng Anh",
         summary="App luyện nói với AI chấm phát âm, chấm bài viết tự động và gợi ý lỗi sai.",
         business_challenge="Giáo viên không đủ thời gian chữa bài cho từng học viên.",
         solution="Tích hợp speech-to-text, mô hình chấm phát âm, LLM nhận xét bài viết có kiểm duyệt.",
         key_features="Chấm phát âm; chấm bài viết; lộ trình cá nhân; báo cáo phụ huynh",
         business_value="Số bài được chữa mỗi tuần tăng 5 lần.",
         technologies=["AI/ML", "NLP/Chatbot", "Flutter", "Python", "AWS"], services=["Mobile App Development", "IT Consulting"],
         tags=["edtech", "speech", "LLM"], status="handed_over", start_date="2025-02-01", end_date="2025-09-15",
         confidentiality="internal", showcase_allowed=1, pics=[("linh", "Sales"), ("duc", "PM"), ("hung", "Dev Lead")],
         demos=[("video", "Video demo luyện nói")], done=["summary", "business_info", "tech_info", "demo_video", "links", "confidentiality"],
         lessons="Chi phí gọi LLM cần ước tính theo số học viên từ lúc báo giá."),
    dict(code="UC-017", title="Cổng quản lý vận hành tòa nhà và cư dân", industry="Real Estate", problem="Trải nghiệm khách hàng",
         client_name="Sunrise Residences", client_alias="Một chủ đầu tư bất động sản",
         summary="App cư dân thanh toán phí, gửi phản ánh, đặt tiện ích; web cho ban quản lý tòa nhà.",
         business_challenge="Thu phí và xử lý phản ánh qua giấy, chậm và thiếu minh bạch.",
         solution="App React Native, tích hợp cổng thanh toán, web quản trị Angular.",
         key_features="Thanh toán phí; phản ánh; đặt tiện ích; thông báo",
         business_value="Thu phí đúng hạn tăng từ 60% lên 92%.",
         technologies=["React Native", "Angular", "Java Spring", "PostgreSQL"], services=["Mobile App Development"],
         tags=["smart building", "resident app"], status="handed_over", start_date="2023-06-01", end_date="2023-12-31",
         confidentiality="internal", showcase_allowed=1, pics=[("minh", "Sales"), ("trang", "PM")],
         demos=[("screenshot", "Ảnh app cư dân")], done=["summary", "business_info", "screenshots"], lessons=None),
    dict(code="UC-018", title="Bảo trì dự đoán cho dây chuyền sản xuất", industry="Manufacturing", problem="Tự động hóa vận hành",
         client_name="Delta Electronics VN", client_alias="Một nhà máy linh kiện điện tử",
         summary="Cảm biến rung và nhiệt trên máy móc, mô hình AI dự đoán hỏng hóc trước khi xảy ra.",
         business_challenge="Dừng máy đột xuất gây thiệt hại lớn mỗi tháng.",
         solution="Cảm biến IoT, edge gateway, mô hình phát hiện bất thường, dashboard cảnh báo.",
         key_features="Thu thập cảm biến; phát hiện bất thường; cảnh báo; lịch bảo trì",
         business_value="Thời gian dừng máy đột xuất giảm 35%.",
         technologies=["IoT", "AI/ML", "Python", "Azure", "Power BI"], services=["Digital Transformation", "IT Consulting"],
         tags=["predictive maintenance", "industry 4.0"], status="handed_over", start_date="2024-04-01", end_date="2025-02-28",
         confidentiality="confidential", showcase_allowed=0, pics=[("ha", "Sales"), ("quan", "PM"), ("hung", "Dev Lead")],
         demos=[("video", "Video dashboard cảnh báo")], done=["summary", "business_info", "tech_info", "demo_video", "confidentiality"],
         lessons="Cần 3 tháng thu dữ liệu nền trước khi mô hình có ý nghĩa."),
    dict(code="UC-019", title="Ứng dụng bảo hiểm số: mua và bồi thường online", industry="Insurance", problem="Số hóa quy trình",
         client_name="SafeLife Insurance", client_alias="Một công ty bảo hiểm",
         summary="App mua bảo hiểm sức khỏe online, nộp hồ sơ bồi thường bằng ảnh chụp, AI đọc hóa đơn viện phí.",
         business_challenge="Bồi thường mất 2-3 tuần, khách phải gửi hồ sơ giấy.",
         solution="App Flutter, OCR hóa đơn, luồng duyệt bồi thường, tích hợp core bảo hiểm.",
         key_features="Mua online; eKYC; nộp bồi thường bằng ảnh; OCR hóa đơn; theo dõi hồ sơ",
         business_value="Thời gian bồi thường trung bình giảm còn 3 ngày.",
         technologies=["Flutter", "AI/ML", "Computer Vision", "Java Spring", "AWS"], services=["Mobile App Development", "Digital Transformation"],
         tags=["insurtech", "claims", "OCR"], status="handed_over", start_date="2024-05-01", end_date="2025-01-15",
         confidentiality="internal", showcase_allowed=1, pics=[("linh", "Sales"), ("trang", "PM"), ("khoa", "SA"), ("an", "BA")],
         demos=[("video", "Video luồng bồi thường"), ("slide", "Case study")], done=ALL_CHECK, lessons=None),
    dict(code="UC-020", title="Hệ thống đặt phòng và quản lý khách sạn", industry="Travel & Hospitality", problem="Nền tảng thương mại",
         client_name="Ocean Pearl Resort", client_alias="Một resort 5 sao",
         summary="Booking engine trên website, quản lý phòng, đồng bộ với các OTA và app check-in không chạm.",
         business_challenge="Phụ thuộc OTA, mất phí hoa hồng cao.",
         solution="Booking engine, channel manager, app khách check-in.",
         key_features="Đặt phòng trực tiếp; channel manager; check-in online; khuyến mãi",
         business_value="Tỷ lệ đặt phòng trực tiếp tăng từ 15% lên 32%.",
         technologies=["React", "Node.js", "PostgreSQL", "AWS"], services=["Custom Software Development", "UI/UX Design"],
         tags=["booking engine", "OTA", "hospitality"], status="closed", start_date="2022-08-01", end_date="2023-03-31",
         confidentiality="public", showcase_allowed=1, pics=[("minh", "Sales"), ("quan", "PM")],
         demos=[("slide", "Case study")], done=["summary", "business_info", "links"], lessons=None),
    dict(code="UC-021", title="Nền tảng OTT phát video và quản lý bản quyền", industry="Media & Entertainment", problem="Nền tảng thương mại",
         client_name="ViewOn Media", client_alias="Một công ty truyền thông",
         summary="Ứng dụng xem video theo gói thuê bao trên web, mobile và Smart TV, có DRM bảo vệ nội dung.",
         business_challenge="Cần chịu tải lớn khi phát sự kiện trực tiếp.",
         solution="CDN, transcoding trên AWS, DRM, autoscaling Kubernetes.",
         key_features="VOD; livestream; thuê bao; DRM; đa nền tảng",
         business_value="Chịu tải 200.000 người xem đồng thời.",
         technologies=["AWS", "Kubernetes", "React", "Node.js", "Android Kotlin"], services=["Dedicated Team", "Cloud Migration"],
         tags=["OTT", "streaming", "DRM"], status="handed_over", start_date="2023-10-01", end_date="2024-07-31",
         confidentiality="internal", showcase_allowed=0, pics=[("minh", "Sales"), ("nam", "SA"), ("tuan", "Dev Lead")],
         demos=[("video", "Video demo app")], done=["summary", "business_info", "tech_info", "demo_video", "links"], lessons=None),
    dict(code="UC-022", title="Di chuyển hệ thống ERP lên cloud Azure", industry="Manufacturing", problem="Hiện đại hóa hệ thống cũ",
         client_name="Hoa Sen Plastic", client_alias="Một doanh nghiệp sản xuất nhựa",
         summary="Chuyển ERP và các hệ thống vệ tinh từ máy chủ tại chỗ lên Azure, thiết lập backup và giám sát.",
         business_challenge="Máy chủ cũ hay sự cố, chi phí vận hành cao.",
         solution="Đánh giá hiện trạng, migration theo đợt, thiết lập DR.",
         key_features="Đánh giá; migration; DR; giám sát",
         business_value="Chi phí hạ tầng giảm 28%, không còn sự cố dừng hệ thống.",
         technologies=["Azure", ".NET", "Kubernetes"], services=["Cloud Migration", "Maintenance & Support"],
         tags=["ERP", "cloud migration", "DR"], status="handed_over", start_date="2025-01-01", end_date="2025-06-30",
         confidentiality="internal", showcase_allowed=0, pics=[("ha", "Sales"), ("nam", "SA")],
         demos=[], done=["summary", "business_info", "tech_info", "links"], lessons="Dự án hạ tầng không có demo giao diện: nên chuẩn bị sơ đồ kiến trúc trước/sau."),
]

EVAL_TASKS = [
    ("Tìm use case AI cho khách Healthcare",
     "Một khách hàng bệnh viện muốn ứng dụng AI. Hãy tìm 3 dự án Savvycom đã làm liên quan đến AI trong lĩnh vực y tế để đưa vào proposal.",
     ["UC-002", "UC-003", "UC-019"], 2),
    ("Tìm dự án ngân hàng có demo",
     "Khách ngân hàng hỏi Savvycom đã làm eKYC hay ví điện tử chưa và muốn xem demo. Tìm 2 dự án phù hợp có video demo.",
     ["UC-005", "UC-006"], 2),
    ("Tìm người phụ trách mảng Logistics",
     "Bạn cần hỏi kỹ thuật về dự án theo dõi xe/vận tải. Tìm mã thẻ dự án và người còn làm việc có thể trả lời.",
     ["UC-012"], 1),
]


def seed_taxonomy():
    for kind, values in TAXONOMY.items():
        for v in values:
            db.execute("INSERT OR IGNORE INTO taxonomy (kind, value) VALUES (?,?)", (kind, v))


def seed_admin_only():
    seed_taxonomy()
    pid = db.execute("INSERT INTO people (full_name, title, department) VALUES ('Knowledge Manager', 'Knowledge Manager', 'PMO')")
    auth.create_user("admin", "admin123", "Knowledge Manager", "admin", pid)


def seed_all():
    seed_taxonomy()
    person_ids = {}
    for key, (name, title, dept, status, domains, techs) in PEOPLE.items():
        email = key + "@example.com"
        person_ids[key] = db.execute(
            "INSERT INTO people (full_name, title, department, email, status, domains, technologies) VALUES (?,?,?,?,?,?,?)",
            (name, title, dept, email, status, json.dumps(domains, ensure_ascii=False), json.dumps(techs, ensure_ascii=False)))
    user_ids = {}
    for username, pw, pkey, role in USERS:
        user_ids[username] = auth.create_user(username, pw, PEOPLE[pkey][0], role, person_ids[pkey])

    uc_ids = []
    for uc in USE_CASES:
        code = uc["code"]
        prefix = code.replace("UC-", "")
        creator = user_ids["admin"]
        uc_id = db.execute(
            """INSERT INTO use_cases (code, title, summary, client_name, client_alias, industry, problem,
               business_challenge, business_value, services, onedrive_url, solution, key_features, technologies,
               jira_url, lessons_learned, tags, status, start_date, end_date, confidentiality, showcase_allowed,
               created_by, updated_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (code, uc["title"], uc["summary"], uc["client_name"], uc["client_alias"], uc["industry"], uc["problem"],
             uc["business_challenge"], uc["business_value"], json.dumps(uc["services"], ensure_ascii=False),
             f"https://onedrive.example.com/sales/Projects/{code}", uc["solution"], uc["key_features"],
             json.dumps(uc["technologies"], ensure_ascii=False), f"https://jira.example.com/projects/P{prefix}",
             uc["lessons"], json.dumps(uc["tags"], ensure_ascii=False), uc["status"], uc["start_date"], uc["end_date"],
             uc["confidentiality"], uc["showcase_allowed"], creator, creator))
        uc_ids.append(uc_id)
        for pkey, role in uc["pics"]:
            db.execute("INSERT OR IGNORE INTO use_case_pics VALUES (?,?,?)", (uc_id, person_ids[pkey], role))
        for i, (kind, title) in enumerate(uc["demos"], 1):
            ext = {"video": "mp4", "screenshot": "zip", "slide": "pdf"}.get(kind, "html")
            db.execute("INSERT INTO demo_assets (use_case_id, kind, title, url) VALUES (?,?,?,?)",
                       (uc_id, kind, title, f"https://onedrive.example.com/demo/{code}/asset-{i}.{ext}"))
        for key in uc["done"]:
            db.execute("INSERT INTO checklist (use_case_id, item_key, done, done_by, done_at) VALUES (?,?,1,?, datetime('now','localtime'))",
                       (uc_id, key, creator))

    # Một ít lượt xem/tái sử dụng giả lập để trang thống kê có dữ liệu.
    rng = random.Random(42)
    viewers = [user_ids[u] for u in ("linh", "minh", "duc", "khoa")]
    for uc_id in uc_ids:
        for _ in range(rng.randint(0, 9)):
            db.execute("INSERT INTO events (user_id, use_case_id, type, created_at) VALUES (?,?, 'view', datetime('now','localtime', ?))",
                       (rng.choice(viewers), uc_id, f"-{rng.randint(0, 40)} days"))
        for _ in range(rng.randint(0, 3)):
            db.execute("INSERT INTO events (user_id, use_case_id, type, note, created_at) VALUES (?,?, 'reuse', ?, datetime('now','localtime', ?))",
                       (rng.choice(viewers[:2]), uc_id, "Dùng trong proposal", f"-{rng.randint(0, 40)} days"))

    for title, scenario, codes, req in EVAL_TASKS:
        db.execute("INSERT INTO eval_tasks (title, scenario, expected_codes, required_count) VALUES (?,?,?,?)",
                   (title, scenario, json.dumps(codes), req))


def seed_project_access_examples():
    """Backfill demo tickets on the original demo dataset."""
    demo_code = "UC-DEMO-PMO"
    demo_title = "Dự án mẫu bàn giao vận hành PMO"
    examples = [
        ("UC-002", "minh", "linh", "Xem kiến trúc AI để chuẩn bị proposal y tế."),
        ("UC-005", "linh", "minh", "Tham khảo dự án eKYC để chuẩn bị tư vấn."),
        ("UC-002", "duc", "linh", "Tham khảo phương án bàn giao dự án AI y tế."),
        ("UC-018", "khoa", "hung", "Tham khảo thiết kế hệ thống bảo trì dự đoán."),
        (demo_code, "hung", "duc", "Xem phạm vi hỗ trợ kỹ thuật sau bàn giao."),
        (demo_code, "minh", "duc", "Tham khảo quy trình bàn giao cho proposal."),
        (demo_code, "admin", "duc", "Xem kế hoạch bàn giao trước khi nhận vai trò Knowledge Manager."),
    ]
    with db.get_conn() as conn:
        project = conn.execute(
            """INSERT INTO use_cases (code, title, summary, industry, confidentiality, created_by, updated_by)
               SELECT ?, ?, ?, uc.industry, 'confidential', uc.created_by, uc.created_by
               FROM use_cases uc JOIN users creator ON creator.id = uc.created_by
               WHERE uc.code = 'UC-004' AND uc.onedrive_url = 'https://onedrive.example.com/sales/Projects/UC-004'
                 AND creator.username = 'admin'
                 AND EXISTS (SELECT 1 FROM users WHERE username = 'duc' AND role = 'pm' AND person_id IS NOT NULL)
               ON CONFLICT (code) DO NOTHING""",
            (demo_code, demo_title, "Tình huống mô phỏng bàn giao dự án do PM phụ trách."),
        )
        if project.rowcount:
            conn.execute(
                "INSERT INTO use_case_pics SELECT ?, person_id, 'PM' FROM users WHERE username = 'duc'",
                (project.lastrowid,),
            )
        conn.executemany(
            """INSERT INTO access_requests (use_case_id, user_id, reason, status, decided_by, decided_at)
               SELECT uc.id, requester.id, :reason, :status,
                      CASE WHEN :status = 'approved' THEN pic.id END,
                      CASE WHEN :status = 'approved' THEN datetime('now', 'localtime') END
               FROM use_cases uc
               JOIN users creator ON creator.id = uc.created_by AND creator.username = 'admin'
               JOIN users pic ON pic.username = :pic
               JOIN use_case_pics team ON team.use_case_id = uc.id AND team.person_id = pic.person_id
               JOIN users requester ON requester.username = :requester
               WHERE uc.code = :code AND uc.confidentiality = 'confidential'
                 AND (uc.onedrive_url = 'https://onedrive.example.com/sales/Projects/' || uc.code
                      OR (uc.code = :demo_code AND uc.title = :demo_title))
                 AND (requester.role <> 'admin' OR :status = 'approved')
                 AND NOT EXISTS (
                     SELECT 1 FROM use_case_pics member
                     WHERE member.use_case_id = uc.id AND member.person_id = requester.person_id
                 )
                 AND NOT EXISTS (
                     SELECT 1 FROM access_requests r WHERE r.use_case_id = uc.id AND r.user_id = requester.id
                 )
               LIMIT 1""",
            [
                dict(code=code, pic=pic, requester=requester, reason="Yêu cầu mẫu: " + reason,
                     status="approved" if requester == "admin" else "pending",
                     demo_code=demo_code, demo_title=demo_title)
                for code, requester, pic, reason in examples
            ],
        )
