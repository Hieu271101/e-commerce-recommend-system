# BÁO CÁO CONTENT-BASED COLD-START (B9.5) — RetailRocket

- Content-KNN fit xong (2s): 71,632 item; 940 danh mục lá, 254 danh mục cha
- Item có danh mục: 67,025/71,632 (93.6%)
- val=10,754 (+454 cold) | test=9,355 (+490 cold)
- val_cold targets có danh mục: 396/454 (87.2%)
- test_cold targets có danh mục: 418/490 (85.3%)

## 1. Content-KNN riêng lẻ

| Tập | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Content-KNN (val) | 0.0698 | 0.1052 | 0.1592 | 0.0490 |
  _(chạy 11s)_
| Content-KNN (val_cold) | 0.0419 | 0.0639 | 0.0969 | 0.0282 |
  _(chạy 0s)_
| Content-KNN (test) | 0.0748 | 0.1099 | 0.1631 | 0.0527 |
  _(chạy 10s)_
| Content-KNN (test_cold) | 0.0531 | 0.0857 | 0.1327 | 0.0362 |
  _(chạy 0s)_

## 2. Hybrid Session-KNN + Content-KNN — tune alpha trên val union

  _(quét alpha trên val union: 8s)_
| alpha | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| alpha=0.3 | 0.1984 | 0.2553 | 0.3143 | 0.1344 |
| alpha=0.5 | 0.2015 | 0.2676 | 0.3346 | 0.1363 |
| alpha=0.7 | 0.2017 | 0.2641 | 0.3301 | 0.1355 |
| alpha=0.9 | 0.1908 | 0.2485 | 0.3100 | 0.1282 |
- **Chọn alpha=0.5** (MRR@20=0.1363 trên val union)

## 3. Hybrid final (alpha=0.5)

| Tập | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Hybrid (val) | 0.2090 | 0.2771 | 0.3462 | 0.1413 |
  _(chạy 7s)_
| Hybrid (val_cold) | 0.0220 | 0.0419 | 0.0595 | 0.0158 |
  _(chạy 0s)_
| Hybrid (test) | 0.2097 | 0.2751 | 0.3437 | 0.1403 |
  _(chạy 6s)_
| Hybrid (test_cold) | 0.0224 | 0.0490 | 0.1020 | 0.0162 |
  _(chạy 0s)_
| Hybrid (val_union) | 0.2015 | 0.2676 | 0.3346 | 0.1363 |
  _(chạy 7s)_
| Hybrid (test_union) | 0.2004 | 0.2639 | 0.3316 | 0.1341 |
  _(chạy 6s)_

## 4. So sánh trên test union (9.355 warm + 490 cold = 9.845 cặp)

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Session-KNN | 0.2082 | 0.2673 | 0.3273 | 0.1408 |
| Content-KNN | 0.0737 | 0.1087 | 0.1616 | 0.0519 |
| Hybrid (alpha=0.5) | 0.2004 | 0.2639 | 0.3316 | 0.1341 |

## 5. Recall@20 trên tập cold-target (các mô hình B5-B8 đều = 0)

| Mô hình | val_cold | test_cold |
|---|---|---|
| Popularity | 0.0000 | 0.0000 |
| CF-KNN (N=50) | 0.0000 | 0.0000 |
| Session-KNN (tail=1) | 0.0000 | 0.0000 |
| GRU4Rec | 0.0000 | 0.0000 |
| **Content-KNN** | 0.0969 | 0.1327 |
| **Hybrid** | 0.0595 | 0.1020 |

## 6. Nhận xét cho luận văn

- Content-KNN **khôi phục Recall > 0 trên tập cold-target** mà 4 mô hình B5-B8 đều bỏ sót hoàn toàn: minh chứng trực tiếp cho giá trị của đặc trưng nội dung trong xử lý cold-start (mục 1.2.2, 3.5.3 target.md).
- Trên tập warm, Content-KNN yếu hơn hẳn Session-KNN (không có tín hiệu hành vi) → Hybrid dùng alpha cao nghiêng về session, chỉ bổ sung content cho item lạ/cold.
- Hybrid giữ gần như toàn bộ sức mạnh của Session-KNN trên warm (xem bảng mục 4) đồng thời mang lại khả năng gợi ý item mới — là mô hình đề xuất phục vụ demo B10.
- Hạn chế: ~14% cold-target không có danh mục (item_properties thiếu) → cần crawl bổ sung metadata hoặc dùng text/image embedding; đây là hướng mở rộng.
- Tổng thời gian: 70s
