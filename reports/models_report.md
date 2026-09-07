# BÁO CÁO MÔ HÌNH BASELINE (B5–B7) — RetailRocket

- Trọng số hành vi: {'view': 1, 'addtocart': 3, 'transaction': 5} | EVAL_K = [5, 10, 20]

- Dữ liệu val: 10,754 regular + 454 cold-target
- n_items=71,632 | n_visitors=198,102 | train_items=69,925

## B5. Popularity (trọng số view=1, addtocart=3, transaction=5)
- Top-10 item phổ biến (id): [461686, 119736, 257040, 219512, 309778, 384302, 234255, 9877, 445351, 241555]
- Lưu popularity.pkl (1.4s)
- Kết quả val regular:
| Popularity | 0.0030 | 0.0057 | 0.0114 | 0.0019 |
- Kết quả val cold-target:
| Popularity | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## B6. CF-KNN (ItemKNN cosine trên ma trận user–item)
- Val pairs có visitor 'warm' (có lịch sử train): 1,292 / 10,754
- Ma trận user–item (198102, 71632), nnz=659,050 + top-200 lân cận (6s)
| CF-KNN (N=50, toàn bộ val) | 0.0034 | 0.0064 | 0.0126 | 0.0023 |
| CF-KNN (N=50, chỉ warm user) | 0.0070 | 0.0124 | 0.0186 | 0.0055 |
| CF-KNN (N=100, toàn bộ val) | 0.0034 | 0.0064 | 0.0126 | 0.0022 |
| CF-KNN (N=100, chỉ warm user) | 0.0070 | 0.0124 | 0.0178 | 0.0050 |
| CF-KNN (N=200, toàn bộ val) | 0.0033 | 0.0065 | 0.0127 | 0.0021 |
| CF-KNN (N=200, chỉ warm user) | 0.0062 | 0.0132 | 0.0193 | 0.0040 |
| CF-KNN (N=200, cold-target) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## B7. Session Item-KNN (đồng xuất hiện trong session)
- Ma trận item–item đồng xuất hiện (71632, 71632), nnz=4,033,278 (9s)
| Session-KNN (tail=1) | 0.2249 | 0.2885 | 0.3552 | 0.1516 |
  (đánh giá tail=1: 1s)
| Session-KNN (tail=3) | 0.1971 | 0.2535 | 0.3062 | 0.1332 |
  (đánh giá tail=3: 2s)
| Session-KNN (tail=5) | 0.1945 | 0.2485 | 0.3007 | 0.1305 |
  (đánh giá tail=5: 2s)
| Session-KNN (cold-target) | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## So sánh trên validation

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity (B5) | 0.0030 | 0.0057 | 0.0114 | 0.0019 |
| CF-KNN N=50 (B6) | 0.0034 | 0.0064 | 0.0126 | 0.0023 |
| Session-KNN tail=1 (B7) | 0.2249 | 0.2885 | 0.3552 | 0.1516 |

### Nhận xét
- CF-KNN đạt tốt nhất tại N=50 (MRR@20=0.0023);
  do ~90% session thuộc cold-user nên phần lớn rơi về popularity fallback.
- Session-KNN đạt tốt nhất tại tail=1 (MRR@20=0.1516).
- Cả 3 mô hình đều không gợi ý được item lạ (cold-target) — cần hướng content-based.

## Tham số chọn (dùng cho B9 – đánh giá test)
- CF_NEIGHBORS chọn: 50
- SESSION_TAIL chọn: 1

## Artifacts
- models_artifacts/popularity.pkl | cf_matrix.pkl | cf_knn_{50,100,200}.pkl | session_cooc.pkl
