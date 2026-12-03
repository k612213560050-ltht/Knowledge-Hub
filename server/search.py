"""Tìm kiếm thẻ Use Case: từ khóa (có/không dấu, Việt/Anh) + bộ lọc + chấm điểm liên quan.

Không dùng AI. Điểm liên quan = tổng trọng số các trường có chứa từ khóa,
cộng thêm khi khớp nguyên cụm. Từ đồng nghĩa giúp sales gõ "y tế" vẫn ra "Healthcare".
"""
import json
import re
import unicodedata

# Trọng số theo trường: khớp ở tiêu đề/tag quan trọng hơn khớp ở bài học.
FIELD_WEIGHTS = {
    "title": 6,
    "industry": 5,
    "technologies": 4,
    "tags": 4,
    "problem": 4,
    "services": 3,
    "summary": 3,
    "business_challenge": 2,
    "solution": 2,
    "key_features": 2,
    "business_value": 1,
    "lessons_learned": 1,
    "client_display": 2,
    "code": 3,
}

# Nhóm đồng nghĩa: một từ trong nhóm sẽ mở rộng ra cả nhóm.
SYNONYM_GROUPS = [
    ["healthcare", "y te", "benh vien", "hospital", "health", "medical", "suc khoe"],
    ["banking", "ngan hang", "bank", "fintech", "tai chinh", "finance"],
    ["ai", "machine learning", "ml", "tri tue nhan tao", "computer vision", "nlp", "chatbot", "llm"],
    ["ecommerce", "e commerce", "thuong mai dien tu", "retail", "ban le", "marketplace"],
    ["logistics", "van tai", "giao hang", "delivery", "supply chain", "kho van"],
    ["education", "giao duc", "edtech", "e learning", "elearning", "lms"],
    ["mobile", "mobile app", "ung dung di dong", "ios", "android", "flutter", "react native"],
    ["ekyc", "dinh danh", "kyc", "xac thuc khuon mat", "face recognition"],
    ["blockchain", "web3", "crypto", "smart contract"],
    ["iot", "internet of things", "cam bien", "sensor"],
    ["erp", "quan tri doanh nghiep"],
    ["crm", "cham soc khach hang", "customer relationship"],
    ["payment", "thanh toan", "vi dien tu", "e wallet", "wallet"],
    ["cloud", "aws", "azure", "gcp", "dam may"],
    ["dashboard", "bao cao", "bi", "analytics", "phan tich du lieu", "data analytics"],
]


def normalize(text):
    """Chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng, bỏ ký tự đặc biệt."""
    if text is None:
        return ""
    if isinstance(text, (list, tuple)):
        text = " ".join(str(t) for t in text)
    text = str(text).replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = re.sub(r"[^a-zA-Z0-9]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


_SYN_INDEX = {}
for group in SYNONYM_GROUPS:
    for term in group:
        _SYN_INDEX[term] = group


def expand_query(query):
    """Tách câu tìm kiếm thành các 'khái niệm'. Mỗi khái niệm là danh sách biến thể tương đương.

    Ưu tiên khớp cụm nhiều từ trong từ điển đồng nghĩa trước (vd: 'y te', 'machine learning').
    """
    q = normalize(query)
    if not q:
        return []
    words = q.split(" ")
    concepts = []
    i = 0
    while i < len(words):
        matched = False
        for size in (4, 3, 2):
            if i + size <= len(words):
                phrase = " ".join(words[i:i + size])
                if phrase in _SYN_INDEX:
                    concepts.append(list(_SYN_INDEX[phrase]))
                    i += size
                    matched = True
                    break
        if matched:
            continue
        w = words[i]
        if w in _SYN_INDEX:
            concepts.append(list(_SYN_INDEX[w]))
        elif len(w) >= 2 or w.isdigit():
            concepts.append([w])
        i += 1
    return concepts


def _contains(haystack, needle):
    """Khớp theo ranh giới từ để 'ai' không khớp nhầm 'tai'."""
    return re.search(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])", haystack) is not None


def score_use_case(uc_index, concepts, raw_query):
    """uc_index: dict trường -> văn bản đã normalize. Trả về (điểm, danh sách trường khớp)."""
    if not concepts:
        return 1, []
    total = 0
    matched_fields = set()
    for variants in concepts:
        best = 0
        for field, weight in FIELD_WEIGHTS.items():
            text = uc_index.get(field, "")
            if not text:
                continue
            if any(_contains(text, v) for v in variants):
                if weight > best:
                    best = weight
                matched_fields.add(field)
        if best == 0:
            # Mọi khái niệm phải xuất hiện (AND) để kết quả không bị loãng.
            return 0, []
        total += best
    phrase = normalize(raw_query)
    if len(concepts) > 1 and phrase:
        if _contains(uc_index.get("title", ""), phrase) or _contains(uc_index.get("summary", ""), phrase):
            total += 5
    return total, sorted(matched_fields)


def build_index(uc):
    idx = {}
    for field in FIELD_WEIGHTS:
        value = uc.get(field)
        if isinstance(value, str) and field in ("technologies", "tags", "services"):
            try:
                value = json.loads(value)
            except ValueError:
                pass
        idx[field] = normalize(value)
    return idx
