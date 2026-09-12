# -*- coding: utf-8 -*-
"""B12-phụ — Xuất slide bảo vệ luận văn (.pptx) từ số liệu thật của dự án.

Cách dùng:
    python scripts/export_ppt.py
Đầu ra:
    reports/defense_slides.pptx   (16:9, 17 slide)
Chỉnh tên sinh viên / GVHD trong hằng số bên dưới trước khi xuất.
"""
import struct
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "reports" / "figures"
OUT = ROOT / "reports" / "defense_slides.pptx"

STUDENT = "[Họ và tên sinh viên]"
STUDENT_ID = "[Mã sinh viên]"
ADVISOR = "[Họ tên giảng viên hướng dẫn]"

NAVY = RGBColor(0x1F, 0x4E, 0x79)
DARK = RGBColor(0x26, 0x26, 0x26)
GRAY = RGBColor(0x59, 0x59, 0x59)
ACCENT = RGBColor(0x2E, 0x74, 0xB5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ROW_ALT = RGBColor(0xF2, 0xF6, 0xFA)

FONT = "Calibri"
MONO = "Consolas"


def new_prs():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def _set(run, size, bold=False, color=DARK, font=FONT, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def add_slide(prs, title, bullets=None, notes=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    tb = s.shapes.add_textbox(Inches(0.55), Inches(0.32), Inches(12.2), Inches(0.95))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = title
    _set(r, 30, bold=True, color=NAVY)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.28),
                             Inches(2.4), Pt(3))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()
    bar.shadow.inherit = False
    if bullets:
        body = s.shapes.add_textbox(Inches(0.75), Inches(1.6), Inches(11.9), Inches(5.6))
        btf = body.text_frame
        btf.word_wrap = True
        for i, b in enumerate(bullets):
            p = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
            p.space_after = Pt(12)
            p.line_spacing = 1.12
            rr = p.add_run()
            rr.text = "•  " + b
            _set(rr, 19)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def add_table(prs, title, header, rows, notes="", top=1.7, font=15):
    s = add_slide(prs, title, notes=notes)
    nrows = len(rows) + 1
    ncols = len(header)
    left, width = Inches(0.9), Inches(11.6)
    height = Inches(0.42 * nrows + 0.15)
    gt = s.shapes.add_table(nrows, ncols, left, Inches(top), width, height)
    tbl = gt.table
    for c, htxt in enumerate(header):
        cell = tbl.cell(0, c)
        cell.text = str(htxt)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        para = cell.text_frame.paragraphs[0]
        para.alignment = PP_ALIGN.CENTER
        for run in para.runs:
            _set(run, font, bold=True, color=WHITE)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = ROW_ALT if ri % 2 else WHITE
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            para = cell.text_frame.paragraphs[0]
            para.alignment = PP_ALIGN.CENTER if ci > 0 else PP_ALIGN.LEFT
            for run in para.runs:
                _set(run, font, color=DARK)
    return s


def add_code(prs, title, code, notes="", size=15):
    s = add_slide(prs, title, notes=notes)
    tb = s.shapes.add_textbox(Inches(0.75), Inches(1.55), Inches(11.9), Inches(5.6))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, ln in enumerate(code.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = ln if ln else " "
        _set(r, size, color=NAVY, font=MONO)
    return s


def _png_size(path):
    w, h = struct.unpack(">II", Path(path).read_bytes()[16:24])
    return w, h


def add_pics(prs, title, bullets, pics, notes=""):
    s = add_slide(prs, title, bullets=bullets, notes=notes)
    gap = 0.3
    target_h = 2.45
    widths = []
    for fname in pics:
        fp = FIG_DIR / fname
        w, h = _png_size(fp) if fp.exists() else (800, 600)
        widths.append(target_h * w / h)
    total = sum(widths) + gap * (len(pics) - 1)
    scale = min(1.0, 11.4 / total)
    x = Inches(0.85 + max(0, (11.6 - total * scale) / 2))
    for fname, w in zip(pics, widths):
        fp = FIG_DIR / fname
        if fp.exists():
            s.shapes.add_picture(str(fp), x, Inches(4.85), width=Inches(w * scale))
            x = x + Inches(w * scale + gap)
    return s


def add_title_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Inches(0.9), Inches(1.9), Inches(11.5), Inches(2.1))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = ("XÂY DỰNG HỆ THỐNG GỢI Ý SẢN PHẨM DỰA TRÊN HÀNH VI "
              "NGƯỜI DÙNG TRONG DỮ LIỆU E-COMMERCE")
    _set(r, 30, bold=True, color=NAVY)
    sub = s.shapes.add_textbox(Inches(0.9), Inches(4.25), Inches(11.5), Inches(2.0))
    stf = sub.text_frame
    stf.word_wrap = True
    for i, line in enumerate([
        "Luận văn tốt nghiệp — Dataset: RetailRocket (Kaggle)",
        "Học viên: %s   |   MSV: %s" % (STUDENT, STUDENT_ID),
        "Giảng viên hướng dẫn: %s" % ADVISOR,
    ]):
        p = stf.paragraphs[0] if i == 0 else stf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.space_after = Pt(8)
        r = p.add_run()
        r.text = line
        _set(r, 19 if i == 0 else 18, color=DARK if i == 0 else GRAY, bold=(i == 0))
    return s


def add_thanks_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Inches(0.9), Inches(2.7), Inches(11.5), Inches(1.4))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "CẢM ƠN THẦY/CÔ VÀ HỘI ĐỒNG ĐÃ LẮNG NGHE!"
    _set(r, 36, bold=True, color=NAVY)
    sub = s.shapes.add_textbox(Inches(0.9), Inches(4.3), Inches(11.5), Inches(1.0))
    p2 = sub.text_frame.paragraphs[0]
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = "Rất mong nhận được ý kiến đóng góp — Q&A"
    _set(r2, 20, color=GRAY)
    return s


prs = new_prs()

# --- S1: Trang bìa
add_title_slide(prs)

# --- S2
add_slide(prs, "Tính cấp thiết của đề tài", [
    "Thương mại điện tử bùng nổ: hàng trăm nghìn sản phẩm — người dùng khó tự tìm đúng nhu cầu",
    "Hệ thống gợi ý giúp tăng doanh thu, tỷ lệ chuyển đổi và giữ chân khách hàng",
    "Dữ liệu tương tác thực (view / add-to-cart / mua) sẵn có nhưng rất thưa và lệch",
    "Đề tài: xây dựng hệ thống gợi ý từ dataset RetailRocket — đầy đủ pipeline đến demo",
], notes="Dẫn dắt: vì sao gợi ý quan trọng với TMĐT; RetailRocket là dữ liệu tương tác thực công khai trên Kaggle.")

# --- S3
add_slide(prs, "Mục tiêu & phạm vi nghiên cứu", [
    "Mục tiêu: hệ thống gợi ý next-item hoàn chỉnh — huấn luyện, đánh giá rồi triển khai demo web",
    "5 mô hình: Popularity · CF Item-KNN · Session Item-KNN · GRU4Rec · Content-KNN/Hybrid",
    "Độ đo: Recall@K và MRR@K (K = 5, 10, 20); chia tập theo thời gian (7 + 7 ngày)",
    "Giải quyết 2 bài toán khó: cold-user (~90% khách lạ) và cold-item (sản phẩm mới)",
    "Sản phẩm: API FastAPI + giao diện React + cache LRU/TTL",
])

# --- S4: Dữ liệu + 2 hình
add_pics(prs, "Dữ liệu RetailRocket (Kaggle)", [
    "2.756.101 sự kiện · 1.407.580 người dùng · 235.061 sản phẩm (03/05–18/09/2015)",
    "Hành vi: view 96,67% · addtocart 2,52% · transaction 0,81% — chỉ 0,83% người dùng từng mua",
    "Sau lọc: 71.632 item · 241.266 session · 198.102 visitor",
    "78,27% session chỉ có 1 sự kiện → tín hiệu chuỗi rất yếu",
], ["01_event_distribution.png", "05_session_length.png"],
notes="Hình trái: phân bố hành vi; hình phải: phân bố độ dài session (median = 1).")

# --- S5
add_slide(prs, "Ba thách thức chính của dữ liệu", [
    "Sparsity 99,999167%: ma trận người dùng–sản phẩm gần như rỗng → CF truyền thống thất bại",
    "Cold-user: 90,72% cặp đánh giá test là khách chưa từng xuất hiện trong train",
    "Session ngắn: median = 1 → mô hình chuỗi khó học; cần khai thác item kế cận",
    "Cold-item: 1.707 item chỉ có ở val/test → hoàn toàn không có tín hiệu tương tác",
], notes="Đây là 3 câu hỏi nghiên cứu được trả lời trong luận văn.")

# --- S6
add_slide(prs, "Quy trình xây dựng hệ thống (pipeline 6 bước)", [
    "1) EDA & khảo sát dữ liệu → 2) Tạo session (gap 30 phút, bỏ trùng liên tiếp)",
    "3) Lọc nhiễu: item < 5 tương tác, session < 2 sự kiện → 4) Chia train/val/test theo thời gian",
    "5) Huấn luyện 5 mô hình (artifact lưu riêng từng mô hình)",
    "6) Đánh giá Recall@K/MRR@K + triển khai API FastAPI & React demo",
])

# --- S7
add_slide(prs, "Mô hình cơ sở: Popularity & CF Item-KNN", [
    "Popularity: trọng số hành vi view/addtocart/transaction = 1/3/5 — baseline và fallback cold-start",
    "CF Item-KNN: cosine trên ma trận user–item có trọng số; N ∈ {50, 100, 200}",
    "Kết quả test: Recall@20 chỉ 0,0122 (Popularity) và 0,0130 (CF-KNN) → sparsity triệt tiêu tín hiệu",
    "Trên tập warm CF-KNN khá hơn (MRR@20 0,0108) nhưng vẫn không đủ dùng",
], notes="Kết luận: cần phương pháp dựa trên phiên thay vì dựa trên người dùng.")

# --- S8
add_slide(prs, "Session Item-KNN — mô hình chính của hệ thống", [
    "Ma trận đồng xuất hiện item trong cùng phiên (sparse ~31 MB, nạp 1 lần vào RAM)",
    "Điểm số = Σ trọng số hành vi × 0,5^khoảng cách; cửa sổ tail ∈ {1, 3, 5}",
    "Với session ngắn, tail = 1 tối ưu: val Recall@20 = 0,3552 · MRR@20 = 0,1516",
    "Test: Recall@20 = 0,3444 · MRR@20 = 0,1482 — gấp 28,3× Popularity",
    "Đánh giá 10.754 cặp val chỉ ~1s → rất nhanh, dễ đưa vào thực tế",
], notes="Session-KNN khai thác đúng ngữ cảnh phiên hiện tại nên thắng áp đảo trên cả val và test.")

# --- S9
add_slide(prs, "GRU4Rec — mô hình học sâu đối chứng", [
    "GRU + sampled softmax; embedding 64, hidden 100, batch 512; chọn epoch theo MRR@20 trên val",
    "Test: Recall@20 = 0,2346 · MRR@20 = 0,1062 — gấp 19,3× Popularity",
    "Thấp hơn Session-KNN do: huấn luyện CPU (10 epochs), session ngắn, sampled softmax",
    "Hướng cải thiện: BPR-max loss, huấn luyện GPU, tăng epochs, tune hidden/dropout",
], notes="Ghi nhận trung thực: GRU4Rec chưa vượt KNN; đây là hướng phát triển của đề tài.")

# --- S10
add_slide(prs, "Content-KNN & Hybrid — giải quyết cold-start", [
    "Đặc trưng nội dung: danh mục lá + danh mục cha + log giá + trạng thái bán (phủ 93,6% item)",
    "Similarity: +1.0 cùng danh mục lá · +0.5 cùng danh mục cha · +0.4·exp(−|Δlog giá|/0.5)",
    "Content-KNN: test_cold Recall@20 = 0,1327 — trong khi 4 mô hình kia đều = 0,0000",
    "Hybrid (α=0,5): test_union 0,3316 ≈ Session-KNN 0,3273 nhưng gợi ý được cả item mới (0,1020)",
    "Quét α ∈ {0,3; 0,5; 0,7; 0,9} → MRR@20 tốt nhất tại α = 0,5 (0,1363)",
], notes="Đây là đóng góp mới: giải quyết cold-item mà CF/session-based không làm được.")

# --- S11
add_code(prs, "Kiến trúc hệ thống", (
    "React UI (Vite :5173)  --HTTP-->  FastAPI (:8000)\n"
    "  |-- Model Registry:  hybrid = 0.5*Session-KNN + 0.5*Content-KNN\n"
    "  |                    session-knn | content-knn | popularity\n"
    "  |                    gru4rec (lazy-load ~193 MB)\n"
    "  |-- Cache LRU+TTL (cachetools): maxsize 2048, TTL 300s\n"
    "  |                    key = model|visitor|k|session_items\n"
    "  `-- Item Catalog: danh mục lá/cha, giá, hạng popular, cờ is_new\n"
    "\n"
    "Session rỗng / item lạ  -->  fallback Popularity (xử lý cold-start)"
), notes="GRU4Rec nạp lười để khởi động nhanh; cache key đầy đủ ngữ cảnh để 2 model không đè nhau.")

# --- S12
add_slide(prs, "Triển khai demo & kiểm thử", [
    "6 endpoint REST: /health · /items/popular · /items/{id} · /recommend · /models · /cache/stats",
    "Kết quả trả về kèm danh mục, giá, hạng popularity, cờ item mới + cache hit + latency",
    "Benchmark 30 request: median 7,1 ms (min 1,7 · max 98,3); request lặp cache 30/30 (100%)",
    "Kiểm thử: 12 ca pytest + 5 kịch bản HTTP thật → 6/6 nhóm PASS",
    "Minh chứng ngữ nghĩa: session [461686] → 8 gợi ý đều cùng danh mục lá 1037",
], notes="Demo: uvicorn :8000 + npm run dev :5173; có thể trình chiếu trực tiếp khi bảo vệ.")

# --- S13: bảng test
add_table(prs, "Kết quả trên tập TEST (9.355 cặp)",
          ["Mô hình", "Recall@5", "Recall@10", "Recall@20", "MRR@20"], [
    ["Popularity", "0.0032", "0.0058", "0.0122", "0.0027"],
    ["CF-KNN N=50", "0.0042", "0.0067", "0.0130", "0.0035"],
    ["Session-KNN tail=1", "0.2191", "0.2813", "0.3444", "0.1482"],
    ["GRU4Rec", "0.1556", "0.1968", "0.2346", "0.1062"],
], notes="Session-KNN gấp 28,3× Popularity về Recall@20 và 54,4× về MRR@20.")

# --- S14: bảng cold
add_table(prs, "Cold-start: Recall@20 trên các tập con",
          ["Mô hình", "val", "test", "val_cold", "test_cold"], [
    ["Session-KNN", "0.3552", "0.3444", "0.0000", "0.0000"],
    ["Content-KNN", "0.1592", "0.1631", "0.0969", "0.1327"],
    ["Hybrid (α=0.5)", "0.3462", "0.3437", "0.0595", "0.1020"],
], notes="4 mô hình Popularity/CF/Session-KNN/GRU4Rec đều 0,0000 trên cold-target; Content-KNN khôi phục 0,1327. α quét: 0,3/0,5/0,7/0,9 → MRR@20 0,1344/0,1363/0,1355/0,1282.")

# --- S15
add_slide(prs, "Kết luận — các đóng góp chính", [
    "Pipeline hoàn chỉnh end-to-end: từ dữ liệu thô đến hệ thống demo hoạt động được",
    "Session-based áp đảo với ~90% khách lạ: Session-KNN gấp 28,3× Popularity (test)",
    "Giải quyết cold-item bằng Content-KNN/Hybrid (Recall@20 0,1327 khi 4 mô hình khác = 0)",
    "Hybrid (α=0,5) giữ 99% sức mạnh Session-KNN đồng thời gợi ý được sản phẩm mới",
    "Hệ thống ổn định: 6/6 nhóm kiểm thử PASS · 7,1 ms/request · cache 100% hit",
])

# --- S16
add_slide(prs, "Hạn chế & hướng phát triển", [
    "Hạn chế: GRU4Rec chưa vượt Session-KNN (CPU, 10 epochs); đánh giá offline, chưa A/B test",
    "Hạn chế: ~14% cold-target thiếu metadata → trần lý thuyết của Content-KNN ≈ 0,853",
    "Phát triển: BPR-max loss, NARM, SR-GNN, Transformer; huấn luyện GPU",
    "Phát triển: làm giàu metadata (text/image embedding); session-to-session KNN",
    "Production: cache Redis, xuất model ONNX, giám sát CTR/conversion online",
])

# --- S17
add_thanks_slide(prs)

prs.save(str(OUT))
print("OK  %s  (%.0f KB, %d slide)"
      % (OUT.name, OUT.stat().st_size / 1024, len(prs.slides._sldIdLst)))



