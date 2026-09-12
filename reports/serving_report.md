# BÁO CÁO XÂY DỰNG HỆ THỐNG MINH HỌA (B10) — RetailRocket

> Tài liệu phục vụ viết mục **3.3** (kiến trúc hệ thống) và **3.4** (triển khai
> minh họa) của luận văn. Kèm kiểm thử: `tests/test_api.py` (15 test, xanh).

## 1. Kiến trúc tổng thể (mục 3.3.1)

```
┌───────────────────────┐        ┌────────────────────────────────────────────┐
│  React UI (Vite)      │  HTTP  │  FastAPI (:8000) — src/serving/main.py     │
│  :5173                ├───────►│                                             │
│  - trang chủ popular  │        │  ┌───────────────────────────────────────┐ │
│  - phiên mua sắm      │        │  │ Model Registry (RAM, nạp 1 lần)       │ │
│  - khối gợi ý         │        │  │  hybrid       = 0.5·Session-KNN       │ │
│  - chọn model, badge  │        │  │                 + 0.5·Content-KNN     │ │
│    cache hit/miss     │        │  │  session-knn  (tail=1)                │ │
└───────────┬───────────┘        │  │  content-knn  (danh mục + giá)        │ │
            │ proxy /api          │  │  popularity   (fallback cold-start)   │ │
            └────────────────────►│  │  gru4rec      (nạp lười ~193MB)       │ │
                                 │  └───────────────┬───────────────────────┘ │
                                 │  ┌───────────────▼───────────────────────┐ │
                                 │  │ Cache LRU + TTL (cachetools, RAM)     │ │
                                 │  │  key = model|visitor|k|session_items  │ │
                                 │  └───────────────┬───────────────────────┘ │
                                 │  ┌───────────────▼───────────────────────┐ │
                                 │  │ Item Catalog (danh mục lá/cha, giá,    │ │
                                 │  │  thứ hạng popularity, cờ is_new)       │ │
                                 │  └────────────────────────────────────────┘ │
                                 │        dữ liệu: data/processed + artifacts │
                                 └────────────────────────────────────────────┘
```

**Luồng xử lý một request gợi ý:**
1. UI gửi `POST /api/v1/recommend` với `{session_items, model, k, visitor_id?}`.
2. API tạo cache key → nếu HIT trả kết quả ngay (kèm cờ `cache.hit`).
3. Nếu MISS: Model Registry chọn model theo tên → `model.rank(context, k)`
   (session rỗng hoặc item lạ → mọi model fallback về Popularity — xử lý cold-start).
4. Item Catalog gắn metadata (danh mục, giá, hạng, item mới) → trả JSON + lưu cache.

**Quyết định thiết kế (ghi vào luận văn):**
- Registry giữ model trong RAM, nạp một lần khi khởi động → latency ổn định,
  không đọc lại artifact mỗi request.
- GRU4Rec (checkpoint ~193MB) nạp **lười** ở lần gọi đầu để khởi động nhanh
  và tiết kiệm RAM khi demo chỉ dùng model chính.
- Cache key chứa cả session + model + k → hai model khác nhau không đè kết quả
  nhau; TTL 300s đảm bảo kết quả không cũ vĩnh viễn.

## 2. API (mục 3.4.1)

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/health` | Trạng thái, danh sách model đã nạp, cache stats, uptime |
| GET | `/api/v1/items/popular?k` | Gợi ý trang chủ (popularity, k ≤ 50) |
| GET | `/api/v1/items/{item_id}` | Metadata sản phẩm; 404 nếu item lạ |
| POST | `/api/v1/recommend` | Body `{session_items: int[], model, k (1–50), visitor_id?}` |
| GET | `/api/v1/models` | 5 model + mô tả + `hybrid_alpha` |
| GET | `/api/v1/cache/stats` | hit/miss/size/ttl |

Ví dụ phản hồi (rút gọn) khi session = [461686], model = hybrid:

```json
{
  "model": "hybrid", "k": 8, "latency_ms": 14.0,
  "recommendations": [
    {"item_id": 218794, "category": 1037, "parent_category": 402,
     "price": 245813.88, "available": true, "popularity_rank": 28, "is_new": false}
  ],
  "cache": {"hit": false, "key": "hybrid|None|8|461686"}
}
```

→ 8 item trả về cùng danh mục lá (1037) với item đang xem: minh chứng trực quan
mô hình hoạt động đúng ngữ nghĩa (đồng xuất hiện + tương đồng nội dung).

## 3. Cache LRU + TTL (mục 3.3.4)

- Thư viện `cachetools.TTLCache`: maxsize 2048, TTL 300s, thread-safe.
- Key = `hash(model, visitor_id, k, session_items)` → kết quả gợi ý theo phiên.

**Số liệu đo được (script `scripts/benchmark_serving.py`, 30 request ngẫu nhiên):**

| Chỉ số | Giá trị |
|---|---|
| Latency request MỚI (miss cache) | min 1.7ms · **median 7.1ms** · max 98.3ms |
| Request lặp lại được cache phục vụ | **30/30 (100%)** |
| Cache stats sau benchmark | hits=34, misses=56, size=56/2048 |
| Latency `/items/popular` | median 2.0ms |

→ Trong demo, cache loại bỏ hoàn toàn tính toán lặp lại cho phiên giống nhau;
với hệ thống nhiều người dùng, đây là cơ chế tăng tốc chính (luận văn có thể
mở rộng mô tả thay bằng Redis khi triển khai production).

## 4. Frontend (mục 3.4.2)

- React 18 + Vite 5, `frontend/` (không dùng thư viện UI ngoài để giữ demo gọn).
- Trang chủ hiện 24 item phổ biến (popularity) kèm danh mục, giá, cờ MỚI.
- Nút **Xem/Thêm giỏ/Mua** tạo phiên mua sắm phía client; trọng số hành vi
  (1/2/3) lặp item trong context gửi lên API — tương ứng `EVENT_WEIGHTS` backend.
- Khối "Có thể bạn quan tâm" cập nhật theo phiên; dropdown đổi model; chip
  hiển thị **Cache HIT/MISS + latency** ngay trên UI.
- Vite dev proxy `/api → :8000` (đã kiểm chứng end-to-end).

**Ảnh demo:** chạy 2 lệnh dưới rồi chụp màn hình:
```powershell
.venv\Scripts\python.exe -m uvicorn src.serving.main:app --port 8000
cd frontend; npm run dev        # mở http://localhost:5173
```

## 5. Kiểm thử (mục 3.4.3 — trích B11.1, đã chạy xanh)

`pytest tests/test_api.py` — **12 test pass**, bao gồm:
- `/health`, `/items/popular`, `/items/{id}` trả 200 đúng cấu trúc JSON.
- `k` ngoài [1,50] và model lạ → 422 (validation).
- Kết quả luôn đúng `k` và loại trừ item đã có trong session.
- **Session rỗng → kết quả bằng đúng popular** (xử lý cold-start).
- Item lạ (không tồn tại, số âm) → không crash, trả gợi ý bình thường.
- Request lặp → `cache.hit = true`, kết quả nhất quán.
- GRU4Rec nạp lười thành công và trả đúng k item.
