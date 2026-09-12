# 🛍️ RetailRocket Recommender — Demo B10

Hệ thống gợi ý sản phẩm end-to-end phục vụ mục 3.3/3.4 luận văn:

```
React UI (:5173) ──► FastAPI (:8000) /api/v1/*
                     ├─ Model Registry (RAM): hybrid / session-knn / content-knn / popularity / gru4rec
                     ├─ Cache LRU + TTL (cachetools, in-memory)
                     └─ Item Catalog (danh mục, giá, thứ hạng popularity, cờ item mới)
```

## Cách chạy (Windows, từ thư mục gốc dự án)

### 1. Backend — FastAPI (:8000)

```powershell
.venv\Scripts\python.exe -m uvicorn src.serving.main:app --port 8000
```

Khởi động ~8–15s (nạp artifact vào RAM; GRU4Rec nạp lười ở lần gọi đầu).

- Swagger UI: http://localhost:8000/docs
- Health: http://localhost:8000/health

### 2. Frontend — React + Vite (:5173)

```powershell
cd frontend
npm install     # lần đầu
npm run dev
```

Mở http://localhost:5173 — Vite proxy `/api` sang :8000.

## Trải nghiệm demo

1. Trang chủ hiện 24 item phổ biến (gọi `/api/v1/items/popular`).
2. Nhấn **👁 Xem / 🛒 Thêm giỏ / 💳 Mua** trên sản phẩm → tạo phiên (session).
3. Khối **"Có thể bạn quan tâm"** gọi `/api/v1/recommend` → gợi ý thay đổi theo phiên
   (chọn model khác ở dropdown để so sánh Hybrid vs GRU4Rec vs Popularity...).
4. Chip **⚡ Cache HIT / 💾 Cache MISS** minh họa cache LRU+TTL hoạt động.
5. Xóa phiên → gợi ý fallback về danh sách phổ biến (xử lý cold-start).

## Endpoint API

| Method | Path | Mô tả |
|---|---|---|
| GET | `/health` | Trạng thái, model đã nạp, cache stats, uptime |
| GET | `/api/v1/items/popular?k=24` | Gợi ý trang chủ (popularity) |
| GET | `/api/v1/items/{item_id}` | Thông tin sản phẩm (danh mục, giá, trạng thái) |
| POST | `/api/v1/recommend` | Body `{session_items, model, k, visitor_id?}` → top-k + metadata |
| GET | `/api/v1/models` | Danh sách model + mô tả + alpha hybrid |
| GET | `/api/v1/cache/stats` | Hit/miss/size cache |

## Các file chính

| File | Vai trò |
|---|---|
| `src/serving/main.py` | FastAPI app, routes, CORS, lifespan |
| `src/serving/model_registry.py` | Nạp artifact 1 lần vào RAM, chọn model theo tên |
| `src/serving/cache.py` | Cache LRU + TTL (cachetools) |
| `src/serving/catalog.py` | Metadata item (danh mục, giá, popularity, is_new) |
| `frontend/src/App.jsx` | UI demo (phiên mua sắm mô phỏng) |
| `tests/test_api.py` | 15 test API (pytest) |
