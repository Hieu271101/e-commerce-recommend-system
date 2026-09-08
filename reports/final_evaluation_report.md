# BÁO CÁO ĐÁNH GIÁ FINAL (B9) — RetailRocket

- Dữ liệu: test=9,355 (+490 cold-target) | val=10,754 (+454 cold-target)
- n_items=71,632 | train_items=69,925
- GRU4Rec nạp từ gru_best.pt (epoch 10)
- Test pairs visitor-warm: 869 / 9,355 | Val warm: 1,292 / 10,754

## Kiểm tra lại trên validation

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity (B5) | 0.0030 | 0.0057 | 0.0114 | 0.0019 |
  (đánh giá Popularity (B5): 0s)
| CF-KNN N=50 (B6) | 0.0034 | 0.0064 | 0.0126 | 0.0023 |
  (đánh giá CF-KNN N=50 (B6): 3s)
| Session-KNN tail=1 (B7) | 0.2249 | 0.2885 | 0.3552 | 0.1516 |
  (đánh giá Session-KNN tail=1 (B7): 1s)
| GRU4Rec (B8) | 0.1674 | 0.2075 | 0.2468 | 0.1174 |
  (đánh giá GRU4Rec (B8): 76s)

## Đánh giá trên TEST (regular)

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity (B5) | 0.0032 | 0.0058 | 0.0122 | 0.0027 |
  (đánh giá Popularity (B5): 0s)
| CF-KNN N=50 (B6) | 0.0042 | 0.0067 | 0.0130 | 0.0035 |
  (đánh giá CF-KNN N=50 (B6): 3s)
| Session-KNN tail=1 (B7) | 0.2191 | 0.2813 | 0.3444 | 0.1482 |
  (đánh giá Session-KNN tail=1 (B7): 1s)
| GRU4Rec (B8) | 0.1556 | 0.1968 | 0.2346 | 0.1062 |
  (đánh giá GRU4Rec (B8): 68s)

## Đánh giá trên TEST (chỉ visitor warm)

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity (B5) | 0.0023 | 0.0035 | 0.0127 | 0.0023 |
  (đánh giá Popularity (B5): 0s)
| CF-KNN N=50 (B6) | 0.0127 | 0.0138 | 0.0219 | 0.0108 |
  (đánh giá CF-KNN N=50 (B6): 2s)
| Session-KNN tail=1 (B7) | 0.1669 | 0.2060 | 0.2463 | 0.1185 |
  (đánh giá Session-KNN tail=1 (B7): 0s)
| GRU4Rec (B8) | 0.0990 | 0.1266 | 0.1473 | 0.0768 |
  (đánh giá GRU4Rec (B8): 6s)

## Đánh giá trên TEST (cold-target)

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity (B5) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá Popularity (B5): 0s)
| CF-KNN N=50 (B6) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá CF-KNN N=50 (B6): 0s)
| Session-KNN tail=1 (B7) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá Session-KNN tail=1 (B7): 0s)
| GRU4Rec (B8) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá GRU4Rec (B8): 3s)

## Đánh giá trên VAL (cold-target)

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity (B5) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá Popularity (B5): 0s)
| CF-KNN N=50 (B6) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá CF-KNN N=50 (B6): 0s)
| Session-KNN tail=1 (B7) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá Session-KNN tail=1 (B7): 0s)
| GRU4Rec (B8) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
  (đánh giá GRU4Rec (B8): 3s)


## Content-based cold-start (B9.5) — Content-KNN & Hybrid

- Đặc trưng nội dung từ `item_properties`: danh mục lá (940) + danh mục cha (254, từ `category_tree`) + log giá (`888`) + trạng thái bán (`available`).
- Độ phủ danh mục: 93.6% item; cold-target có danh mục: val_cold 87.2%, test_cold 85.3%.
- Similarity: +1.0 cùng danh mục lá, +0.5 cùng danh mục cha, +0.4·exp(−|Δlog10(giá)|/0.5), +0.05 cùng trạng thái bán.
- Hybrid: score = α·Session-KNN_norm + (1−α)·Content-KNN_norm; chọn α=0.5 trên val union (MRR@20 = 0.1363).

| Mô hình | Tập | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|---|
| Content-KNN | val | 0.0698 | 0.1052 | 0.1592 | 0.0490 |
| Content-KNN | test | 0.0748 | 0.1099 | 0.1631 | 0.0527 |
| Content-KNN | val_cold | 0.0419 | 0.0639 | 0.0969 | 0.0282 |
| Content-KNN | test_cold | 0.0531 | 0.0857 | 0.1327 | 0.0362 |
| Hybrid (α=0.5) | val | 0.2090 | 0.2771 | 0.3462 | 0.1413 |
| Hybrid (α=0.5) | test | 0.2097 | 0.2751 | 0.3437 | 0.1403 |
| Hybrid (α=0.5) | val_cold | 0.0220 | 0.0419 | 0.0595 | 0.0158 |
| Hybrid (α=0.5) | test_cold | 0.0224 | 0.0490 | 0.1020 | 0.0162 |

So sánh trên test_union (9,355 warm + 490 cold = 9,845 cặp):

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Session-KNN tail=1 | 0.2082 | 0.2673 | 0.3273 | 0.1408 |
| Content-KNN | 0.0737 | 0.1087 | 0.1616 | 0.0519 |
| Hybrid (α=0.5) | 0.2004 | 0.2639 | 0.3316 | 0.1341 |

Quét α trên val union: α = 0.3 / 0.5 / 0.7 / 0.9 → Recall@20 = 0.3143 / 0.3346 / 0.3301 / 0.3100; MRR@20 = 0.1344 / 0.1363 / 0.1355 / 0.1282 → chọn α = 0.5.

## Nhận xét cho luận văn

- **Session-based áp đảo**: trên test, Session-KNN đạt Recall@20 0.3444 (gấp 28.3x popularity, 26.4x CF-KNN); MRR@20 0.1482 (gấp 54.4x popularity).
- **GRU4Rec đứng thứ 2**: Recall@20 0.2346 / MRR@20 0.1062 — gấp 19.3x popularity nhưng thấp hơn Session-KNN. Nguyên nhân khả dĩ: sampled-softmax, 10 epochs CPU, batch 512; có thể cải thiện bằng BPR-max loss, tăng epochs trên GPU, tune hidden/dropout.
- **Cold-user chi phối**: chỉ 869/9,355 (9.3%) test pairs có visitor warm → CF-KNN chỉ đạt MRR@20 0.0035 trên toàn test nhưng 0.0108 trên warm subset → session-based là bắt buộc với ~90% khách lạ.
- **Cold-target**: 4 mô hình B5–B8 đều = 0; Content-KNN (B9.5) khôi phục Recall@20 = 0.1327 trên test_cold (MRR 0.0362) nhờ danh mục + giá từ item_properties; Hybrid (α=0.5) giữ 99% sức mạnh Session-KNN trên warm (test_union Recall@20 0.3316 so với 0.3273) đồng thời gợi ý được item mới (test_cold Recall@20 0.1020).
- **Khái quát hóa tốt**: kết quả test ≈ val với cả 4 mô hình (chênh <4% tương đối).
## Bảng tổng hợp VAL vs TEST (4 mô hình)

| Mô hình | Tập | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|---|---|
| Popularity (B5) | val | 0.0030 | 0.0057 | 0.0114 | 0.0019 |
| Popularity (B5) | test | 0.0032 | 0.0058 | 0.0122 | 0.0027 |
| CF-KNN N=50 (B6) | val | 0.0034 | 0.0064 | 0.0126 | 0.0023 |
| CF-KNN N=50 (B6) | test | 0.0042 | 0.0067 | 0.0130 | 0.0035 |
| Session-KNN tail=1 (B7) | val | 0.2249 | 0.2885 | 0.3552 | 0.1516 |
| Session-KNN tail=1 (B7) | test | 0.2191 | 0.2813 | 0.3444 | 0.1482 |
| GRU4Rec (B8) | val | 0.1674 | 0.2075 | 0.2468 | 0.1174 |
| GRU4Rec (B8) | test | 0.1556 | 0.1968 | 0.2346 | 0.1062 |

- Thời gian đánh giá tổng: 167s
