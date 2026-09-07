# BÁO CÁO HUẤN LUYỆN GRU4Rec (B8) — RetailRocket

- Device: `cpu` | epochs: 1 | batch: 64 | neg: 256 | lr: 0.001
- Tham số: emb=128, hidden=100, layers=1, dropout=0.3, max_seq=50
- Số session train: 5,000 -> 5,000 cặp huấn luyện | item trong softmax: 69,925

| Epoch | Train loss | Recall@5 | Recall@10 | Recall@20 | MRR@20 | Phút |
|---|---|---|---|---|---|---|---|
| 1 | 5.5827 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.35 |

- **Best: epoch 0 (MRR@20=0.0000)** -> `gru_best.pt`

- Lưu ý: cold-target luôn = 0 vì softmax chỉ gồm item train (đánh giá cold riêng ở B9).
- Checkpoint từng epoch: `gru_checkpoint_epoch*.pt`; resume: `--resume gru_checkpoint_latest.pt`.
