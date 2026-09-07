# Hướng dẫn chạy GRU4Rec trên Kaggle GPU (fallback khi máy local quá chậm)

> Dùng khi local không kịp: chạy đúng 2 script này trên Kaggle, tải file kết quả về,
> sau đó báo cho AI tiếp tục B9 (đánh giá test cho cả 4 mô hình).

Code đã được viết chung cho cả CPU/GPU qua flag `--device` (auto/cpu/cuda) —
**không cần script riêng**, chỉ khác câu lệnh chạy.

---

## 1. Tạo Notebook trên Kaggle

- **New Notebook** → bên phải chọn **Accelerator: GPU P100** (hoặc T4 x2).
- Bật **Internet**: Settings → Internet → On.

## 2. Gắn dataset RetailRocket gốc

- Thanh bên phải → **Add Input** → Search: `retailrocket-recommender-system-dataset` → Add.
- Đường dẫn dataset sẽ là: `/kaggle/input/retailrocket-recommender-system-dataset/`
  (chỉ cần file `events.csv`).

## 3. Clone repo + cài thư viện

```python
!git clone https://github.com/Hieu271101/e-commerce-recommend-system.git
%cd e-commerce-recommend-system
!pip install -q pandas==3.0.5 numpy==2.5.3 scipy==1.18.1 scikit-learn==1.9.0
```

> ⚠️ **KHÔNG** chạy `pip install -r requirements.txt` — trong đó có `torch==2.14.0+cpu`,
> sẽ cài đè lên torch CUDA sẵn có của Kaggle. Dùng torch có sẵn (đã hỗ trợ GPU).

## 4. Đưa dữ liệu vào đúng chỗ

```python
!mkdir -p data/raw
!cp /kaggle/input/retailrocket-recommender-system-dataset/events.csv data/raw/
```

## 5. Sinh dữ liệu đã xử lý (~3-5 phút)

```python
!python scripts/preprocess.py
```

Kiểm tra kết quả:

```python
!ls data/processed/   # sessions.parquet, train.parquet, val.parquet, mappings.pkl, ...
```

## 6. Huấn luyện GRU4Rec trên GPU

```python
!python scripts/train_gru.py --device cuda --epochs 10 --max-sessions 300000
```

**Lưu kết quả theo mốc (tự động, sau mỗi epoch):**

| File | Ý nghĩa |
|---|---|
| `models_artifacts/gru_results.json` | Loss + Recall@K + MRR@20 từng epoch (cập nhật dần) |
| `models_artifacts/gru_checkpoint_epoch{N}.pt` | Checkpoint từng epoch |
| `models_artifacts/gru_checkpoint_latest.pt` | Checkpoint mới nhất (dùng để resume) |
| `models_artifacts/gru_best.pt` | Model tốt nhất theo MRR@20 trên val |
| `reports/gru_training_report.md` | Báo cáo tổng hợp (khi chạy xong) |

**Nếu bị gián đoạn giữa chừng** (hết giờ session, mất kết nối):
chạy lại cell, clone lại repo, gắn lại dataset, chạy bước 4-5, sau đó resume:

```python
!python scripts/train_gru.py --device cuda --resume models_artifacts/gru_checkpoint_latest.pt --epochs 10
```

## 7. Tải kết quả về máy

```python
!rm -f models_artifacts/gru_checkpoint_epoch*.pt models_artifacts/gru_checkpoint_latest.pt
!zip -r gru_outputs.zip models_artifacts/gru_best.pt models_artifacts/gru_results.json reports/gru_training_report.md
```

- Mở tab **Output** của notebook (bên phải) → tải file `gru_outputs.zip`.
- (Nếu muốn resume sau này thì giữ luôn `gru_checkpoint_latest.pt` trong zip.)

## 8. Về máy local

```powershell
# Giải nén gru_outputs.zip vào đúng chỗ:
#   gru_best.pt            -> models_artifacts\
#   gru_results.json       -> models_artifacts\
#   gru_training_report.md -> reports\
```

Sau đó báo AI: **"chạy B9"** — AI sẽ dùng `gru_best.pt` cùng 3 baseline đã có để
đánh giá trên `test.parquet` + `test_cold.parquet` và tổng hợp báo cáo luận văn.

---

## Lệnh chạy local (đối chiếu)

```powershell
# Kiểm tra nhanh code chạy đúng (smoke test, ~2 phút):
.venv\Scripts\python.exe scripts\train_gru.py --quick

# Chạy đầy đủ trên CPU (chậm, ước tính 1-3 giờ):
.venv\Scripts\python.exe scripts\train_gru.py --device cpu
```
