# BÁO CÁO HUẤN LUYỆN GRU4Rec (B8) — RetailRocket

- Device: `cpu` | epochs: 10 | batch: 512 | neg: 2048 | lr: 0.001
- Tham số: emb=128, hidden=100, layers=1, dropout=0.3, max_seq=50
- Số session train: 220,213 -> 220,213 cặp huấn luyện | item trong softmax: 69,925

| Epoch | Train loss | Recall@5 | Recall@10 | Recall@20 | MRR@20 | Phút |
|---|---|---|---|---|---|---|---|
| 1 | 7.5084 | 0.0349 | 0.0448 | 0.0600 | 0.0251 | 12.29 |
| 2 | 6.8039 | 0.0759 | 0.0953 | 0.1170 | 0.0545 | 11.18 |
| 3 | 5.9661 | 0.1048 | 0.1305 | 0.1548 | 0.0758 | 11.05 |
| 4 | 5.2567 | 0.1264 | 0.1557 | 0.1811 | 0.0904 | 11.07 |
| 5 | 4.6768 | 0.1393 | 0.1688 | 0.2007 | 0.0995 | 11.11 |
| 6 | 4.2023 | 0.1502 | 0.1841 | 0.2177 | 0.1057 | 11.24 |
| 7 | 3.8062 | 0.1563 | 0.1912 | 0.2273 | 0.1092 | 11.12 |
| 8 | 3.4748 | 0.1635 | 0.1994 | 0.2343 | 0.1149 | 11.13 |
| 9 | 3.1973 | 0.1647 | 0.2047 | 0.2412 | 0.1156 | 11.09 |
| 10 | 2.9655 | 0.1674 | 0.2075 | 0.2468 | 0.1174 | 11.06 |

- **Best: epoch 10 (MRR@20=0.1174)** -> `gru_best.pt`

- Lưu ý: cold-target luôn = 0 vì softmax chỉ gồm item train (đánh giá cold riêng ở B9).
- Checkpoint từng epoch: `gru_checkpoint_epoch*.pt`; resume: `--resume gru_checkpoint_latest.pt`.
