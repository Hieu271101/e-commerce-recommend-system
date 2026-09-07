# -*- coding: utf-8 -*-
"""Cấu hình chung của dự án.

Các đường dẫn, tham số tiền xử lý, trọng số hành vi... dùng chung cho
toàn bộ pipeline (B1 -> B12).
"""
from pathlib import Path

# ---------------------------------------------------------------- Đường dẫn
ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
ARTIFACTS = ROOT / "models_artifacts"

EVENTS_CSV = DATA_RAW / "events.csv"
ITEM_PROPERTIES_CSVS = [
    DATA_RAW / "item_properties_part1.csv",
    DATA_RAW / "item_properties_part2.csv",
]
CATEGORY_TREE_CSV = DATA_RAW / "category_tree.csv"

# ---------------------------------------------------- Tiền xử lý (B2 - B4)
SESSION_GAP_MINUTES = 30            # ngưỡng ngắt phiên (phút)
MIN_SESSION_LENGTH = 2              # session phải có ít nhất 2 event
MIN_ITEM_INTERACTIONS = 5           # item ít tương tác sẽ bị lọc
MIN_VISITOR_INTERACTIONS = 0        # visitor ít tương tác sẽ bị lọc (tùy chọn; 0 = tắt, giữ đặc trưng session ngắn)

# Chia tập theo thời gian (B4): 7 ngày cuối = test, 7 ngày trước đó = validation
TEST_DAYS = 7
VAL_DAYS = 7

# --------------------------------------------------------- Mô hình (B5-B8)
EVENT_WEIGHTS = {"view": 1, "addtocart": 3, "transaction": 5}
CF_NEIGHBORS = [50, 100, 200]       # số lân cận thử cho KNN
SESSION_TAIL = [1, 3, 5]            # số item cuối session cho Session Item-KNN

# GRU4Rec
GRU_EMBEDDING_DIM = 128
GRU_HIDDEN_DIM = 100
GRU_N_LAYERS = 1
GRU_EPOCHS = 10
GRU_BATCH_SIZE = 512
GRU_LEARNING_RATE = 0.001
GRU_DROPOUT = 0.3
GRU_MAX_TRAIN_SESSIONS = 300_000    # giới hạn số session train khi chạy CPU
GRU_NEG_SAMPLES = 2048              # số mẫu âm cho sampled softmax
GRU_MAX_SEQ = 50                    # cắt session dài về 50 item

# --------------------------------------------------------- Đánh giá (B9)
EVAL_K = [5, 10, 20]
RANDOM_SEED = 42
