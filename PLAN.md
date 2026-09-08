# 📋 KẾ HOẠCH TRIỂN KHAI ĐỀ TÀI
## "Xây dựng hệ thống gợi ý sản phẩm dựa trên hành vi người dùng trong dữ liệu e-commerce"

> File này là bản kế hoạch chi tiết từng bước (step-by-step) để hoàn thành **TOÀN BỘ** mục tiêu trong `target.md`.
> Mỗi bước ghi rõ: việc cần làm, cách thực hiện, đầu ra (deliverable), và mục tương ứng trong `target.md`.

---

## 1. KHẢO SÁT DỮ LIỆU HIỆN CÓ (đã kiểm tra thực tế)

Thư mục làm việc chứa **2 bộ dữ liệu Kaggle**:

| File | Nguồn | Kích thước | Cấu trúc | Vai trò trong đề tài |
|---|---|---|---|---|
| `events.csv` | RetailRocket | ~94 MB | timestamp, visitorid, event, itemid, transactionid | ⭐ Dữ liệu CHÍNH |
| `item_properties_part1.csv` | RetailRocket | ~484 MB | timestamp, itemid, property, value | Đặc trưng nội dung sản phẩm (tùy chọn, hỗ trợ cold-start) |
| `item_properties_part2.csv` | RetailRocket | ~409 MB | timestamp, itemid, property, value | như trên |
| `category_tree.csv` | RetailRocket | ~14 KB | categoryid, parentid | Cây danh mục sản phẩm (tùy chọn) |
| `orders.csv` | Instacart | ~109 MB | order_id, user_id, eval_set, ... | ❌ Ngoài phạm vi target.md → KHÔNG dùng |
| `order_products__prior.csv` | Instacart | ~577 MB | order_id, product_id, ... | ❌ không dùng |
| `order_products__train.csv` | Instacart | ~25 MB | order_id, product_id, ... | ❌ không dùng |
| `products.csv` | Instacart | ~2 MB | product_id, product_name, ... | ❌ không dùng |
| `aisles.csv` / `departments.csv` | Instacart | nhỏ | ... | ❌ không dùng |

**Kết luận:** Đề tài dùng dataset **RetailRocket** (đúng target.md): `events.csv` là dữ liệu tương tác (view / addtocart / transaction), các file `item_properties` + `category_tree` dùng bổ trợ nếu cần.

## 2. MÔI TRƯỜNG HIỆN TẠI (đã kiểm tra thực tế)

- OS: Windows (win32)
- Python: **3.12.3** (⚠️ chưa cài pandas/thư viện nào → cần tạo venv và cài)
- pip: 24.0
- Node.js: **22.15.0** (dùng cho React frontend)
- Git: 2.33.0

## 3. CẤU TRÚC THƯ MỤC DỰ KIẾN

```
archive (2)/
├── PLAN.md                        ← file kế hoạch này
├── target.md                      ← đề cương mục tiêu
├── data/
│   ├── raw/                       ← CSV gốc (giữ nguyên, không sửa)
│   └── processed/                 ← sessions.parquet, train/val/test.parquet, mappings.pkl
├── src/
│   ├── preprocessing/             ← build_sessions.py, filter.py, split.py
│   ├── models/                    ← popularity.py, cf_knn.py, session_knn.py, gru4rec.py
│   ├── evaluation/                ← metrics.py, evaluate.py
│   ├── serving/                   ← main.py (FastAPI), cache.py, model_registry.py
│   └── utils/                     ← io.py, config.py
├── scripts/                       ← lệnh chạy từng bước (train_*.py, eval_*.py)
├── notebooks/                     ← 01_eda.ipynb, 02_preprocessing.ipynb, ...
├── reports/                       ← eda_summary.md, evaluation_report.md, testing_report.md + hình
├── frontend/                      ← React app (Vite)
├── models_artifacts/              ← mô hình đã huấn luyện (.pkl, .pt)
├── tests/                         ← test API, test metrics
└── requirements.txt
```

## 4. TỔNG QUAN QUY TRÌNH — 13 BƯỚC LỚN

```
[B0] Thiết lập môi trường ──► [B1] EDA ──► [B2] Xây session ──► [B3] Lọc dữ liệu
──► [B4] Chia train/val/test theo thời gian ──► [B5] Mô hình Popularity (baseline)
──► [B6] CF: User-KNN & Item-KNN ──► [B7] Session Item-KNN (sequence-aware)
──► [B8] GRU4Rec (deep learning) ──► [B9] Đánh giá Recall@K & MRR@K, so sánh
──► [B10] Hệ thống FastAPI + cache + React demo ──► [B11] Kiểm thử hệ thống
──► [B12] Viết luận văn 3 chương theo target.md
```

---

## BƯỚC 0 — THIẾT LẬP MÔI TRƯỜNG

**Mục tiêu:** môi trường Python + Node sẵn sàng cho toàn bộ đề tài.

**0.1** Tạo virtualenv và cài thư viện Python:
```powershell
cd "c:\Users\Hieu\Downloads\archive (2)"
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install pandas numpy scipy scikit-learn tqdm matplotlib seaborn pyarrow
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install fastapi "uvicorn[standard]" pydantic
pip install pytest httpx
pip freeze > requirements.txt
```

**0.2** Khởi tạo React app:
```powershell
mkdir frontend
cd frontend
npm create vite@latest . -- --template react
npm install
npm install axios
```

**0.3** Khởi tạo git repo (tùy chọn): `git init` + `.gitignore` (loại trừ `.venv/`, `data/raw/`, `node_modules/`, `models_artifacts/`).

**Kiểm tra:** `python -c "import pandas, torch, fastapi"` không báo lỗi; `cd frontend && npm run dev` mở được trang mặc định.

**Đầu ra:** `requirements.txt`, môi trường OK. ✔️

---

## BƯỚC 1 — PHÂN TÍCH DỮ LIỆU KHÁM PHÁ (EDA)

**Tương ứng target.md:** 3.1 (giới thiệu dữ liệu), 1.2 (thách thức dữ liệu).

**Mục tiêu:** hiểu dữ liệu và thu được toàn bộ số liệu dùng cho luận văn.

**1.1** Tạo notebook `notebooks/01_eda.ipynb` thực hiện:
- Đọc `events.csv` bằng pandas với dtype tối ưu (uint32/int64 để tiết kiệm RAM)
- Các số liệu chính:
  - Tổng số event (~2.75 triệu dòng); số visitor; số item; số transaction
  - Phân bố loại hành vi: view / addtocart / transaction (view chiếm ~87% → dẫn chứng mục 1.2.3)
  - Khoảng thời gian dữ liệu: chuyển timestamp (epoch ms → datetime), vẽ số event theo ngày
  - Top-20 item phổ biến; phân bố số event mỗi visitor (long-tail)
- Ma trận user–item: tính **sparsity** = 1 − #tương_tác/(#user × #item) (~99.9x%) → dẫn chứng mục 1.2.1
- Khảo sát `item_properties_part1/2.csv`: chỉ xét itemid nằm trong `events.csv` (đọc theo chunk vì file ~900MB), thống kê các property phổ biến → dữ liệu cho content-based (tùy chọn)

**1.2** Xuất báo cáo `reports/eda_summary.md` + các biểu đồ PNG (lưu `reports/figures/`).

**Đầu ra:** `eda_summary.md`, thư mục hình → dùng viết Chương 1 (mục 1.2) và Chương 3 (mục 3.1). ✔️

---

## BƯỚC 2 — XÂY DỰNG SESSION TỪ DỮ LIỆU THÔ

**Tương ứng target.md:** 3.2.1 (xây dựng session từ timestamp và visitorid).

**Mục tiêu:** chuyển `events.csv` → các phiên mua sắm (session).

**2.1** Viết `src/preprocessing/build_sessions.py`:
- Đọc `events.csv`, sắp xếp theo (visitorid, timestamp)
- Ngắt phiên: nếu 2 event liên tiếp của cùng visitor cách nhau **> 30 phút** → bắt đầu session mới (thử nghiệm thêm ngưỡng 15/60 phút để phân tích độ nhạy)
- Sinh `session_id`; lưu `data/processed/sessions.parquet` với cột: `session_id, visitor_id, item_sequence (list itemid), event_types, timestamps, session_length, has_transaction`
- Xuất cấu hình tham số (ngưỡng thời gian) vào `reports/preprocessing_log.md`

**2.2** Thống kê: tổng số session, phân bố độ dài session (vẽ histogram), tỷ lệ session có transaction, tỷ lệ session chỉ có 1 event → số liệu cho mục 3.1.3 và 1.2.3.

**Đầu ra:** `sessions.parquet`, bảng thống kê → dùng viết mục 3.2.1. ✔️

---

## BƯỚC 3 — LỌC DỮ LIỆU

**Tương ứng target.md:** 3.2.2 (xóa session trống, item ít tương tác...).

**Mục tiêu:** giảm nhiễu, giảm sparsity trước khi huấn luyện.

**3.1** Viết `src/preprocessing/filter.py`:
- Loại session có **< 2 event** (không đủ ngữ cảnh để gợi ý)
- Loại item có **< 5 tương tác** trong train (ngưỡng là tham số trong `config.py`, dễ thử nghiệm)
- Loại visitor có < 3 tương tác (tùy chọn)
- Sau khi lọc, tạo ánh xạ `item_id ↔ index` và `visitor_id ↔ index`, lưu `data/processed/mappings.pkl`

**3.2** Ghi log số liệu trước/sau lọc (#session, #item, #visitor còn lại) → bảng số liệu cho mục 3.2.2.

**Đầu ra:** `sessions_filtered.parquet`, `mappings.pkl`, bảng trước/sau lọc. ✔️

---

## BƯỚC 4 — CHIA TẬP TRAIN / VALIDATION / TEST THEO THỜI GIAN

**Tương ứng target.md:** 3.2.3.

**Mục tiêu:** tạo 3 tập dữ liệu không rò rỉ thời gian (tránh data leakage).

**4.1** Viết `src/preprocessing/split.py`:
- Sắp session theo thời gian của event đầu tiên; chia theo mốc thời gian, ví dụ: **7 ngày cuối = test**, **7 ngày trước đó = validation**, phần còn lại = **train** (tỷ lệ 80/10/10 là phương án dự phòng)
- Chỉ giữ item đã xuất hiện trong train (item chưa từng thấy → tách ra tập `coldstart_test.parquet` để đánh giá cold-start riêng — phục vụ mục 1.2.2 và 3.5)
- Tạo cặp (context, target) cho từng session: **target = item cuối cùng** của session (view/addtocart cuối, hoặc item mua); **context = các item phía trước**
- Lưu `train.parquet`, `val.parquet`, `test.parquet`, `coldstart_test.parquet`

**4.2** Xuất bảng mô tả 3 tập (số session, số item, khoảng thời gian) → dùng cho mục 3.2.3.

**Đầu ra:** 4 file parquet + bảng mô tả. ✔️

---

## BƯỚC 5 — MÔ HÌNH BASELINE: POPULARITY-BASED

**Tương ứng target.md:** 2.1 (ý tưởng, cách thực hiện, ưu nhược điểm).

**Mục tiêu:** có baseline đơn giản để đối chiếu mọi mô hình sau.

**5.1** Viết `src/models/popularity.py` + `scripts/train_popularity.py`:
- Trọng số hành vi: **view = 1, addtocart = 3, transaction = 5** (phản ánh mức độ quan tâm)
- Score(item) = Σ(trọng số × số lần xuất hiện); xếp hạng toàn cục
- Biến thể (tùy chọn): popularity theo danh mục dùng `category_tree.csv`
- Lưu top-N vào `models_artifacts/popularity.pkl`

**5.2** Quy tắc gợi ý: trả top-k item phổ biến, **loại trừ** item đã có trong session hiện tại.

**5.3** Ghi phân tích ưu/nhược điểm trong bối cảnh e-commerce (không cá nhân hóa, nhưng xử lý tốt cold-start) → nội dung mục 2.1.2.

**Đầu ra:** `popularity.pkl` + kết quả đánh giá baseline. ✔️

---

## BƯỚC 6 — COLLABORATIVE FILTERING: USER-KNN & ITEM-KNN

**Tương ứng target.md:** 2.2 (User/Item KNN, cosine, Jaccard, hạn chế sparsity/cold-start).

**Mục tiêu:** cài đặt 2 biến thể CF cổ điển, đánh giá trên dữ liệu thưa thực tế.

**6.1** Viết `src/models/cf_knn.py` + `scripts/train_cf_knn.py`:
- Xây ma trận user–item (implicit, có trọng số hành vi) dạng `scipy.sparse.csr_matrix`
- Độ tương tự: cài đặt **cosine** và **Jaccard** (so sánh cả hai → số liệu cho 2.2.2)
- **User-based KNN**: tìm k user tương tự nhất → gợi ý item họ tương tác nhiều
- **Item-based KNN**: với item đang xem → tìm k item tương tự nhất
- Thử k = 50/100/200; chọn tham số theo Recall@20 trên tập validation
- **Xử lý cold-start**: user/item mới không có lịch sử → fallback về popularity
- Lưu ma trận similarity (dạng sparse) vào `models_artifacts/`

**6.2** Ghi nhận hạn chế quan sát được: thời gian tính, ảnh hưởng của sparsity ~99.9%, hành vi view chiếm đa số → nội dung mục 2.2.3.

**Đầu ra:** `user_knn.pkl`, `item_knn.pkl`, bảng so sánh cosine vs Jaccard. ✔️

---

## BƯỚC 7 — SESSION-BASED: SEQUENCE-AWARE ITEM-KNN

**Tương ứng target.md:** 2.3.1 (khái niệm), 2.3.2 (Item-KNN trên chuỗi).

**Mục tiêu:** mô hình thứ nhất khai thác thông tin chuỗi trong phiên.

**7.1** Viết `src/models/session_knn.py` + `scripts/train_session_knn.py`:
- Mỗi session là chuỗi item; độ tương tự giữa 2 item tính theo **đồng xuất hiện trong cùng session** (cosine/Jaccard trên ma trận item–item)
- Điểm gợi ý: `score(candidate) = Σ_{i ∈ tail} w_i × sim(i, candidate)`, trong đó tail = k item cuối session, trọng số `w_i` giảm dần theo vị trí (item càng gần hiện tại càng quan trọng)
- Thử tail = 1/3/5; chọn tham số theo Recall@20 trên validation
- Lưu `models_artifacts/session_item_knn.pkl` (ma trận tương tự + tham số tốt nhất)

**7.2** Ghi nhận tầm quan trọng của gợi ý dựa trên phiên trong e-commerce (session ngắn, visitor ẩn danh) → nội dung mục 2.3.1.

**Đầu ra:** `session_item_knn.pkl` + bảng tham số thử nghiệm → dùng cho 2.3.2, 2.4. ✔️

---

## BƯỚC 8 — MÔ HÌNH HỌC SÂU: GRU4Rec

**Tương ứng target.md:** 2.3.3 (GRU4Rec và các biến thể).

**Mục tiêu:** mô hình học sâu dựa trên phiên (điểm nhấn của đề tài).

**8.1** Viết `src/models/gru4rec.py` + `scripts/train_gru4rec.py` (PyTorch):
- Kiến trúc: **Embedding(item, dim 64–256) → GRU (hidden 100–200, 1–3 lớp) → đầu ra dự đoán item tiếp theo** (softmax đầy đủ hoặc sampled softmax)
- Hàm mất mát: **BPR-max** và **TOP1-max** (theo paper GRU4Rec, 2016); thử thêm cross-entropy để so sánh
- Kỹ thuật quan trọng:
  - Mini-batch song song theo session (session-parallel minibatch) để tận dụng dữ liệu session có độ dài khác nhau
  - Negative sampling cho mỗi item đúng
  - Dropout trên embedding (cải tiến GRU4Rec+)
- Huấn luyện: 5–10 epoch, **early stopping theo Recall@20 trên validation**; lưu checkpoint `models_artifacts/gru4rec.pt` + config
- ⚠️ Chạy CPU: nếu quá chậm → lấy mẫu 200k–500k session để train; ghi rõ trong luận văn

**8.2** Gợi ý: encode session hiện tại → lấy top-k theo điểm dự đoán; fallback popularity khi session rỗng.

**8.3** Vẽ đồ thị loss/Recall theo epoch → minh họa mục 2.3.3 và 3.5.3.

**Đầu ra:** `gru4rec.pt`, config huấn luyện, đồ thị → dùng cho 2.3.3. ✔️

---

## BƯỚC 9 — ĐÁNH GIÁ: RECALL@K & MRR@K, SO SÁNH CÁC MÔ HÌNH

**Tương ứng target.md:** 3.5 (Recall@K, MRR@K, phân tích kết quả), phần I.5 (phương pháp nghiên cứu), 2.4 (đánh giá & lựa chọn phương pháp).

**Mục tiêu:** đo lường khách quan mọi mô hình và chọn phương pháp tốt nhất.

**9.1** Viết `src/evaluation/metrics.py`:
- **Recall@K** = 1 nếu item đúng nằm trong top-K gợi ý (trung bình trên tập test)
- **MRR@K** = 1/rank(item đúng) nếu rank ≤ K, ngược lại = 0
- Cài đặt K = 5, 10, 20
- Protocol chuẩn (next-item prediction): với mỗi session test, cho **context** (các item đầu) → mô hình trả top-K → đối chiếu với **target** (item cuối session)

**9.2** Viết `scripts/evaluate.py` chạy toàn bộ 5 mô hình trên tập test:
- Popularity, User-KNN, Item-KNN, Session Item-KNN, GRU4Rec
- Đánh giá riêng 3 nhóm: (a) toàn bộ test, (b) session chứa item lạnh → **cold-start**, (c) visitor có ít tương tác
- Xuất bảng tổng hợp `reports/evaluation_report.md` + biểu đồ cột so sánh (lưu `reports/figures/`)

**9.3** Phân tích kết quả:
- Mô hình nào tốt nhất theo từng chỉ số; lý giải dựa trên đặc điểm dữ liệu (sparsity cao, view chiếm đa số, session ngắn) → nội dung mục 2.4.1, 2.4.2, 3.5.3
- Kết luận: phương pháp được chọn (**Item-KNN + GRU4Rec**) như đề cương → mục 2.4.2

**Đầu ra:** `evaluation_report.md`, bảng số liệu, biểu đồ → dùng viết mục 3.5.1–3.5.3 và 2.4. ✔️

**Mở rộng B9.5 — Content-based cho cold-start (đã hoàn thành):**
- Khảo sát `item_properties` (~900MB, đọc chunked): `categoryid` + giá (`888`) + `available` phủ 93.6% item giữ lại; cold-target có danh mục 85–87%.
- `src/models/content_knn.py`: gợi ý theo danh mục lá + cha + log giá + trạng thái bán → **Recall@20 = 0.1327 trên test_cold** (các mô hình B5–B8 đều = 0).
- `src/models/hybrid.py`: α·Session-KNN + (1−α)·Content-KNN, α = 0.5 tune trên val union → test_union Recall@20 = 0.3316 (Session-KNN một mình: 0.3273).
- Đầu ra: `reports/content_report.md`, `models_artifacts/content_model.pkl`, `content_results.json`. ✔️
- Lý do làm trước B10: demo (registry + API) sẽ dùng **Hybrid** làm mô hình chính → cần thiết kế xong trước khi viết serving, train lại GRU sau chỉ thay artifact.

---

## BƯỚC 10 — XÂY DỰNG HỆ THỐNG MINH HỌA (BACKEND + CACHE + FRONTEND)

**Tương ứng target.md:** 3.3 (kiến trúc, pipeline huấn luyện, API, cache), 3.4.1–3.4.2 (FastAPI, React).

**Mục tiêu:** đóng gói mô hình thành hệ thống gợi ý hoạt động được end-to-end.

**10.1** Kiến trúc tổng thể (vẽ sơ đồ → dùng cho mục 3.3.1):
```
React UI ──► FastAPI (/api/v1/recommend) ──► Model Registry
                                              ├─ Popularity  (fallback, cold-start)
                                              ├─ Item-KNN (CF + session KNN)
                                              └─ GRU4Rec
                                    ──► Cache (LRU + TTL)
                                    ──► data/processed (items, metadata)
```

**10.2** Backend FastAPI — viết `src/serving/main.py` + `src/serving/model_registry.py`:
- `GET /health` — kiểm tra trạng thái
- `GET /api/v1/items/popular?k=10` — gợi ý trang chủ (popularity)
- `POST /api/v1/recommend` — body `{visitor_id, session_items[], model, k}` → top-k item kèm metadata
- `GET /api/v1/items/{item_id}` — thông tin item (từ `item_properties` nếu có)
- Model Registry: nạp mô hình 1 lần giữ trong RAM, chọn mô hình theo tham số `model` (phục vụ mục 3.4.1 "quản lý model")

**10.3** Cache — viết `src/serving/cache.py`:
- In-memory **LRU + TTL** (dùng `cachetools` hoặc tự cài): cache kết quả popular và kết quả gợi ý theo hash(session_items + model + k)
- (Nâng cao, tùy chọn) mô tả Redis trong luận văn; demo dùng LRU
- Ghi log cache hit/miss → số liệu cho mục 3.3.4

**10.4** Frontend React — viết trong `frontend/`:
- Màn hình danh sách sản phẩm (gọi `/api/v1/items/popular`)
- Khi user click sản phẩm → cập nhật "session" phía client → gọi `/api/v1/recommend` → hiển thị khối **"Có thể bạn quan tâm"**
- Mô phỏng thêm nút add-to-cart → session thay đổi → gợi ý thay đổi (minh chứng session-based hoạt động)
- Chụp màn hình demo → ảnh cho mục 3.4.2

**Đầu ra:** API chạy trên :8000, UI chạy trên :5173, ảnh demo. ✔️

---

## BƯỚC 11 — KIỂM THỬ & TRIỂN KHAI THỬ NGHIỆM

**Tương ứng target.md:** 3.4.3 (triển khai thử nghiệm và kiểm thử).

**Mục tiêu:** chứng minh hệ thống chạy đúng, ổn định.

**11.1** Viết `tests/test_api.py` (pytest + `httpx`/TestClient của FastAPI):
- Kiểm tra các endpoint trả mã 200 và đúng cấu trúc JSON
- Kiểm tra `k` hợp lệ (số item trả về đúng k, loại trừ item đã có trong session)
- Kiểm tra **session rỗng** → nhận popular (xử lý cold-start)
- Kiểm tra **item/user lạ** → không crash, có fallback
- Kiểm tra cache: gọi 2 lần giống nhau → cache hit (log)

**11.2** Chạy thử nghiệm:
```powershell
# Terminal 1 - backend
.venv\Scripts\Activate.ps1
uvicorn src.serving.main:app --reload --port 8000

# Terminal 2 - frontend
cd frontend
npm run dev
```

**11.3** Kiểm thử thủ công theo kịch bản:
1. Người dùng mới (session rỗng) → nhận top popular
2. Click 3 sản phẩm → nhận gợi ý liên quan (so với popular đã khác)
3. Thêm add-to-cart → gợi ý thay đổi (minh chứng session-based)
4. Gửi request lặp lại → cache hit (log xác nhận)
5. Đổi `model` (itemknn ↔ gru4rec) → kết quả khác nhau

**11.4** Ghi biên bản `reports/testing_report.md` (kết quả từng kịch bản + ảnh chụp).

**Đầu ra:** `testing_report.md`, toàn bộ test xanh. ✔️

---

## BƯỚC 12 — TỔNG HỢP & VIẾT LUẬN VĂN 3 CHƯƠNG THEO target.md

**Mục tiêu:** hoàn thành báo cáo/luận văn với đầy đủ số liệu thật từ các bước trên.

**12.1** Tổng hợp toàn bộ số liệu, hình ảnh, bảng so sánh (từ `reports/` và `models_artifacts/`)
**12.2** Viết luận văn đúng cấu trúc `target.md` — bảng ánh xạ tư liệu:

| Mục trong target.md | Nguồn tư liệu |
|---|---|
| I.1 – I.5 (Mở đầu: cấp thiết, tổng quan, mục đích, phạm vi, phương pháp) | B1 (số liệu EDA), B9 (độ đo), lý thuyết tổng hợp |
| 1.1 Phát biểu bài toán | target.md + B1 |
| 1.2 Phân tích thách thức (sparsity, cold-start, session ngắn) | B1, B2 |
| 1.3 Tổng quan phương pháp (CF, Content, Session) | lý thuyết + B5–B8 |
| 1.4 Đề xuất hướng giải quyết (dataset, pipeline, mô hình, đánh giá) | thiết kế tổng thể B2–B9 |
| 1.5 Kết luận chương 1 | tổng hợp |
| 2.1 Popularity-based | B5 |
| 2.2 Collaborative Filtering (User/Item KNN, cosine, Jaccard, hạn chế) | B6 |
| 2.3 Session-based (khái niệm, Item-KNN chuỗi, GRU4Rec) | B7, B8 |
| 2.4 Đánh giá & lựa chọn phương pháp | B9 |
| 2.5 Kết luận chương 2 | tổng hợp |
| 3.1 Giới thiệu dữ liệu RetailRocket | B1 |
| 3.2 Tiền xử lý (session, lọc, chia tập) | B2, B3, B4 |
| 3.3 Thiết kế hệ thống (kiến trúc, pipeline, API, cache) | B10 |
| 3.4 Triển khai minh họa (FastAPI, React, kiểm thử) | B10, B11 |
| 3.5 Đánh giá hiệu quả (Recall@K, MRR@K, so sánh) | B9 |
| 3.6 Kết luận chương 3 | tổng hợp B9–B11 |

**Đầu ra:** file luận văn (Word/Markdown/LaTeX) hoàn chỉnh 3 chương theo đúng đề cương. ✔️

---

## 5. LỊCH TRÌNH GỢI Ý

| Tuần | Nội dung | Bước |
|---|---|---|
| 1 | Môi trường + EDA + tiền xử lý (session, lọc, chia tập) | B0 – B4 |
| 2 | Các mô hình: Popularity, CF KNN, Session Item-KNN | B5 – B7 |
| 3 | GRU4Rec + đánh giá + so sánh | B8 – B9 |
| 4 | Hệ thống FastAPI + React + kiểm thử | B10 – B11 |
| 5 | Viết luận văn 3 chương | B12 |

## 6. RỦI RO & LƯU Ý KỸ THUẬT

- ⚠️ `events.csv` ~2.75M dòng: pandas đọc được trên RAM ≥ 8GB; nếu chậm → đọc theo chunk hoặc ép dtype uint32.
- ⚠️ `item_properties_part1/2.csv` ~900MB (2 file): **luôn đọc theo chunk và lọc trước itemid ∈ events.csv**; chỉ khai thác khi cần (content-based/cold-start).
- ⚠️ GRU4Rec trên CPU: giới hạn epoch, lấy mẫu session train nếu cần; có thể chạy Google Colab (GPU) nếu máy yếu.
- ⚠️ Timestamp là **epoch millisecond** → chuyển datetime trước khi chia tập theo thời gian.
- ⚠️ Cột `transactionid` rỗng với event ≠ transaction → xử lý riêng khi nhóm "phiên mua hàng".
- ⚠️ Sparsity rất cao (~99.9%) → mọi mô hình cần cơ chế **fallback popularity**.
- ⚠️ GRU4Rec có thể không vượt trội mạnh so với Item-KNN trên dữ liệu session ngắn → ghi nhận **trung thực** và phân tích nguyên nhân (đây chính là nội dung mục 2.4 và 3.5.3).
- Bộ dữ liệu **Instacart** có sẵn trong thư mục nhưng KHÔNG thuộc phạm vi target.md → không dùng (chỉ nhắc như hướng mở rộng).
- Nếu dùng git: commit sau mỗi bước hoàn thành.

## 7. ĐỊNH NGHĨA HOÀN THÀNH (Definition of Done)

✅ Toàn bộ 13 bước (B0–B12) chạy thành công với đầu ra cụ thể:
- `reports/`: `eda_summary.md`, `evaluation_report.md`, `testing_report.md` + hình vẽ
- `models_artifacts/`: 5 mô hình đã huấn luyện (popularity, user-KNN, item-KNN, session-KNN, GRU4Rec)
- Hệ thống demo chạy: FastAPI :8000 + React :5173, gợi ý theo session hoạt động
- Luận văn hoàn chỉnh đúng cấu trúc target.md với số liệu thật từ các bước trên
