# -*- coding: utf-8 -*-
"""B2–B4 — Pipeline tiền xử lý dữ liệu RetailRocket.

Xây session -> lọc -> chia train/val/test theo thời gian.
Cách chạy:  .venv\\Scripts\\python.exe scripts\\preprocess.py
"""
import pickle
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.preprocessing.build_sessions import build_sessions
from src.preprocessing.filter import aggregate_sessions, filter_events
from src.preprocessing.split import split_sessions, to_eval_pairs
from src.utils.config import (
    DATA_PROCESSED, EVENTS_CSV, EVENT_WEIGHTS, MIN_ITEM_INTERACTIONS,
    MIN_SESSION_LENGTH, MIN_VISITOR_INTERACTIONS, REPORTS,
    SESSION_GAP_MINUTES, TEST_DAYS, VAL_DAYS,
)

DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

lines: list = []


def log(t: str = "") -> None:
    print(t)
    lines.append(t)


def save_df(df: pd.DataFrame, path: Path) -> None:
    try:
        df.to_parquet(path, index=False)
    except Exception:
        df.to_pickle(path.with_suffix(".pkl"))


t0 = time.time()
log("# BÁO CÁO TIỀN XỬ LÝ DỮ LIỆU (B2–B4) — RetailRocket")
log()
log(
    f"- Ngưỡng ngắt phiên: {SESSION_GAP_MINUTES} phút | min length: {MIN_SESSION_LENGTH}"
    f" | min item interactions: {MIN_ITEM_INTERACTIONS}"
    f" | min visitor interactions: {MIN_VISITOR_INTERACTIONS}"
)

# ============================================================ B2
log()
log("## B2. Xây dựng session")
t = time.time()
events = pd.read_csv(
    EVENTS_CSV,
    usecols=["timestamp", "visitorid", "event", "itemid"],
    dtype={"timestamp": "int64", "visitorid": "int64", "event": "category", "itemid": "int64"},
)
n_events_total = len(events)
support = events.groupby("itemid").size()
log(f"- Đọc events.csv: {n_events_total:,} dòng ({time.time() - t:.1f}s)")
ev, sess_raw = build_sessions(events, SESSION_GAP_MINUTES)
del events
log(f"- Session thô (sau khi bỏ item trùng liên tiếp): {len(sess_raw):,}")
log(
    f"  - Độ dài: min={sess_raw['n_events'].min()}, median={sess_raw['n_events'].median():.0f}, "
    f"mean={sess_raw['n_events'].mean():.2f}, max={sess_raw['n_events'].max()}"
)
log(f"  - Session >= {MIN_SESSION_LENGTH} event: {(sess_raw['n_events'] >= MIN_SESSION_LENGTH).sum():,}")
log(f"  - Session có transaction: {sess_raw['has_tx'].sum():,}")
save_df(sess_raw, DATA_PROCESSED / "sessions.parquet")

# ============================================================ B3
log()
log("## B3. Lọc dữ liệu")
n_before = len(ev)
ev_f = filter_events(ev, support, MIN_ITEM_INTERACTIONS, MIN_SESSION_LENGTH, MIN_VISITOR_INTERACTIONS)
del ev
sess = aggregate_sessions(ev_f)
n_items_raw = len(support)
n_items_kept = ev_f["itemid"].nunique()
log(f"- Item: {n_items_raw:,} → {n_items_kept:,} (giữ {n_items_kept / n_items_raw:.1%})")
log(f"- Tương tác giữ lại: {len(ev_f):,} / {n_before:,} ({len(ev_f) / n_before:.1%})")
log(f"- Session sau lọc: {len(sess):,}")
log(f"- Visitor sau lọc: {ev_f['visitorid'].nunique():,}")
log(
    f"  - Độ dài session: median={sess['n_events'].median():.0f}, "
    f"mean={sess['n_events'].mean():.2f}, max={sess['n_events'].max()}"
)
log(f"  - Session có transaction: {sess['has_tx'].sum():,}")
save_df(sess, DATA_PROCESSED / "sessions_filtered.parquet")

# ============================================================ B4
log()
log("## B4. Chia train/val/test theo thời gian")
train, val, test, cutoffs = split_sessions(sess, TEST_DAYS, VAL_DAYS)
t_max = int(sess["start_ts"].max())
log(f"- Event cuối cùng trong dữ liệu: {pd.to_datetime(t_max, unit='ms')}")
log(f"- test  = từ {pd.to_datetime(cutoffs['test_start'], unit='ms')} ({TEST_DAYS} ngày cuối)")
log(
    f"- val   = từ {pd.to_datetime(cutoffs['val_start'], unit='ms')} "
    f"đến {pd.to_datetime(cutoffs['test_start'], unit='ms')} ({VAL_DAYS} ngày)"
)
log(f"- train = trước {pd.to_datetime(cutoffs['val_start'], unit='ms')}")
log(f"- Số session: train={len(train):,} | val={len(val):,} | test={len(test):,}")

train_items = set(train["items"].explode().unique().tolist())
train_visitors = set(train["visitor_id"].unique().tolist())
log(f"- Số item xuất hiện trong train: {len(train_items):,} / {n_items_kept:,}")


save_df(train[["session_id", "visitor_id", "start_ts", "n_events", "items"]], DATA_PROCESSED / "train.parquet")

val_pairs = to_eval_pairs(val)
test_pairs = to_eval_pairs(test)
val_reg = val_pairs[val_pairs["target_item"].isin(train_items)].reset_index(drop=True)
val_cold = val_pairs[~val_pairs["target_item"].isin(train_items)].reset_index(drop=True)
test_reg = test_pairs[test_pairs["target_item"].isin(train_items)].reset_index(drop=True)
test_cold = test_pairs[~test_pairs["target_item"].isin(train_items)].reset_index(drop=True)

log(f"- Val pairs : {len(val_pairs):,} (regular={len(val_reg):,} | cold-target={len(val_cold):,})")
log(f"- Test pairs: {len(test_pairs):,} (regular={len(test_reg):,} | cold-target={len(test_cold):,})")
cold_user_test = int((~test_pairs["visitor_id"].isin(train_visitors)).sum())
log(f"- Test pairs của visitor lạ (cold-start user): {cold_user_test:,} ({cold_user_test / max(len(test_pairs), 1):.2%})")

for name, df in [("val", val_reg), ("val_cold", val_cold), ("test", test_reg), ("test_cold", test_cold)]:
    save_df(df, DATA_PROCESSED / f"{name}.parquet")

# ============================================ mappings + CF
log()
log("## Mappings + dữ liệu cho CF")
all_items = sorted(ev_f["itemid"].unique().tolist())
all_visitors = sorted(ev_f["visitorid"].unique().tolist())
item2idx = {int(i): k for k, i in enumerate(all_items)}
visitor2idx = {int(v): k for k, v in enumerate(all_visitors)}
mappings = {
    "item2idx": item2idx,
    "idx2item": all_items,
    "visitor2idx": visitor2idx,
    "idx2visitor": all_visitors,
    "train_items": sorted(train_items),
}
with open(DATA_PROCESSED / "mappings.pkl", "wb") as f:
    pickle.dump(mappings, f)
log(f"- mappings.pkl: {len(all_items):,} item | {len(all_visitors):,} visitor | {len(train_items):,} train item")

ev_train = ev_f[ev_f["session_id"].isin(set(train["session_id"].tolist()))]
cf = ev_train[["visitorid", "itemid", "event"]].copy()
cf["weight"] = cf["event"].map(EVENT_WEIGHTS).astype("int16")
cf = cf.groupby(["visitorid", "itemid"], as_index=False)["weight"].max()
cf["visitor_idx"] = cf["visitorid"].map(visitor2idx).astype("int32")
cf["item_idx"] = cf["itemid"].map(item2idx).astype("int32")
cf = cf[["visitor_idx", "item_idx", "weight"]]
cf.to_parquet(DATA_PROCESSED / "cf_train.parquet", index=False)
log(f"- cf_train.parquet: {len(cf):,} cặp (visitor, item) có trọng số")

(REPORTS / "preprocessing_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
log()
log(f"✅ Đã lưu reports/preprocessing_report.md (tổng {time.time() - t0:.0f}s)")
