# BIÊN BẢN KIỂM THỬ & TRIỂN KHAI THỬ NGHIỆM (B11) — RetailRocket

- Ngày chạy: 12/09/2026 14:46 | Môi trường: Windows, Python 3.12, uvicorn :8001

## 1. Kiểm thử tự động (11.1) — pytest

`tests/test_api.py` — 12 ca kiểm thử API (cấu trúc JSON, validation k, loại trừ item phiên, session rỗng → popular, item lạ không crash, cache, GRU4Rec lazy load):

```
............                                                             [100%]
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\Hieu\Downloads\archive (2)\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

.venv\Lib\site-packages\starlette\testclient.py:53
  C:\Users\Hieu\Downloads\archive (2)\.venv\Lib\site-packages\starlette\testclient.py:53: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = Callable[[], AbstractContextManager[anyio.abc.BlockingPortal]]

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
12 passed, 2 warnings in 4.37s
```

## 2. Kiểm thử chức năng theo kịch bản (11.3) — chạy qua HTTP thật

| # | Kịch bản | Kết quả | Chi tiết |
|---|---|---|---|
| 1 | 1. Session rỗng → trả đúng top popular | ✅ PASS | recommend trả 10 item, khớp 100% danh sách popular |
| 2 | 2. Click 3 sản phẩm → gợi ý khác popular, không lặp item phiên | ✅ PASS | top-5 gợi ý: [309778, 360487, 359844, 414410, 88606] | top-5 popular: [461686, 119736, 257040, 219512, 309778] |
| 3 | 3. Thêm add-to-cart → gợi ý thay đổi theo phiên | ✅ PASS | view [461686, 119736]: top-5 [186702, 444931, 157217, 274443, 278732] | +addtocart 219512: top-5 [384302, 301843, 190000, 350103, 110529] |
| 4 | 4. Request lặp lại → cache HIT, kết quả nhất quán | ✅ PASS | lần 1: MISS, lần 2: HIT |
| 5 | 5. Đổi model (hybrid/session-knn/gru4rec) → kết quả khác nhau | ✅ PASS | hybrid: [186702, 444931, 157217, 274443, 278732] | session-knn: [186702, 456056, 338395, 146613, 235559] | gru4rec: [35608, 276402, 286718, 380494, 431940] |

- Popular top-10: 461686, 119736, 257040, 219512, 309778, 384302, 234255, 9877, 445351, 241555

- Session: [461686, 119736, 257040] → top-10: 309778, 360487, 359844, 414410, 88606, 258608, 367664, 432152, 347414, 450455
- Item phiên có bị lặp lại trong gợi ý? KHÔNG ✓

- Trước add-to-cart (session [461686, 119736]): 186702, 444931, 157217, 274443, 278732, 442863, 3227, 449435, 62275, 105823
- Sau add-to-cart (session [461686, 119736, 219512, 219512]): 384302, 301843, 190000, 350103, 110529, 260093, 190536, 206880, 187132, 19752

- Cache stats sau kịch bản: hits=1, misses=5

- hybrid: 186702, 444931, 157217, 274443, 278732
- session-knn: 186702, 456056, 338395, 146613, 235559
- gru4rec: 35608, 276402, 286718, 380494, 431940

## 3. Kết luận kiểm thử

- Kết quả: **6/6 nhóm kịch bản PASS** (5 kịch bản chức năng + pytest).
- Hệ thống đáp ứng đầy đủ các yêu cầu: cold-start fallback, gợi ý theo phiên, cache hoạt động, nhiều model chạy song song, không crash với dữ liệu lạ.
- Phần kiểm thử thủ công trên UI (người dùng thao tác trực tiếp) được mô phỏng tương đương qua HTTP ở trên; ảnh chụp màn hình demo bổ sung trong quá trình bảo vệ.
