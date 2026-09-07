# -*- coding: utf-8 -*-
"""B5–B7 — Huấn luyện 3 mô hình baseline + đánh giá trên validation.

Popularity (trọng số hành vi), CF-KNN (ItemKNN cosine), Session Item-KNN.
Cách chạy:  .venv\\Scripts\\python.exe scripts\\train_models.py
"""
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluation.metrics import mrr_at_k, recall_at_k
from src.models.cf_knn import CFKNNModel
from src.models.popularity import PopularityModel
from src.models.session_knn import SessionKNNModel
from src.utils.config import (
    ARTIFACTS, CF_NEIGHBORS, DATA_PROCESSED, EVAL_K, EVENT_WEIGHTS,
    REPORTS, SESSION_TAIL,
)

ARTIFACTS.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

lines: list = []


def log(t: str = "") -> None:
    print(t)
    lines.append(t)


KEYS = [f"Recall@{k}" for k in EVAL_K] + ["MRR@20"]


def fmt_row(name, res):
    return f"| {name} | " + " | ".join(f"{res[k]:.4f}" for k in KEYS) + " |"


def evaluate(model, contexts, visitors, targets, k=20):
    ranked = []
    for ctx, vid in zip(contexts, visitors):
        ranked.append(model.rank(ctx, vid, k))
    out = {f"Recall@{kk}": recall_at_k(targets, ranked, kk) for kk in EVAL_K}
    out["MRR@20"] = mrr_at_k(targets, ranked, 20)
    return out


t0 = time.time()
log("# BÁO CÁO MÔ HÌNH BASELINE (B5–B7) — RetailRocket")
log()
log(f"- Trọng số hành vi: {EVENT_WEIGHTS} | EVAL_K = {EVAL_K}")
log()

# ---------------------------------------------------------- dữ liệu chung
with open(DATA_PROCESSED / "mappings.pkl", "rb") as f:
    mappings = pickle.load(f)
item2idx = mappings["item2idx"]
idx2item = mappings["idx2item"]
visitor2idx = mappings["visitor2idx"]
train_items = set(mappings["train_items"])
n_items = len(item2idx)
n_visitors = len(visitor2idx)

val = pd.read_parquet(DATA_PROCESSED / "val.parquet")
val_cold = pd.read_parquet(DATA_PROCESSED / "val_cold.parquet")
train_df = pd.read_parquet(DATA_PROCESSED / "train.parquet")
sess_all = pd.read_parquet(DATA_PROCESSED / "sessions_filtered.parquet")
val_start = int(train_df["start_ts"].max()) + 1
sess_train_period = sess_all[sess_all["start_ts"] < val_start].reset_index(drop=True)
del sess_all

val_targets = [item2idx[int(t)] for t in val["target_item"]]
val_contexts = [[item2idx[int(i)] for i in ctx] for ctx in val["context_items"]]
val_visitors = [int(v) for v in val["visitor_id"]]
cold_targets = [item2idx[int(t)] for t in val_cold["target_item"]]
cold_contexts = [[item2idx[int(i)] for i in ctx] for ctx in val_cold["context_items"]]
cold_visitors = [int(v) for v in val_cold["visitor_id"]]
log(f"- Dữ liệu val: {len(val_targets):,} regular + {len(cold_targets):,} cold-target")
log(f"- n_items={n_items:,} | n_visitors={n_visitors:,} | train_items={len(train_items):,}")

# ---------------------------------------------------------- B5: Popularity
log()
log("## B5. Popularity (trọng số view=1, addtocart=3, transaction=5)")
t = time.time()
pop = PopularityModel(EVENT_WEIGHTS)
pop.fit(sess_train_period, item2idx, train_items)
with open(ARTIFACTS / "popularity.pkl", "wb") as f:
    pickle.dump({"ranking": pop.ranking}, f)
top_ids = [idx2item[int(i)] for i in pop.ranking[:10]]
log(f"- Top-10 item phổ biến (id): {top_ids}")
log(f"- Lưu popularity.pkl ({time.time() - t:.1f}s)")
res_pop = evaluate(pop, val_contexts, val_visitors, val_targets)
res_pop_cold = evaluate(pop, cold_contexts, cold_visitors, cold_targets)
log("- Kết quả val regular:")
log(fmt_row("Popularity", res_pop))
log("- Kết quả val cold-target:")
log(fmt_row("Popularity", res_pop_cold))

# ---------------------------------------------------------- B6: CF-KNN
log()
log("## B6. CF-KNN (ItemKNN cosine trên ma trận user–item)")
cf_df = pd.read_parquet(DATA_PROCESSED / "cf_train.parquet")
warm_idx = set(cf_df["visitor_idx"].tolist())
val_warm_mask = [visitor2idx[v] in warm_idx for v in val_visitors]
log(f"- Val pairs có visitor 'warm' (có lịch sử train): {sum(val_warm_mask):,} / {len(val_visitors):,}")

t = time.time()
cf = CFKNNModel(popularity_ranking=pop.ranking)
cf.fit(cf_df, n_visitors, n_items, visitor2idx, max_neighbors=max(CF_NEIGHBORS))
with open(ARTIFACTS / "cf_matrix.pkl", "wb") as f:
    pickle.dump({"X": cf.X}, f)
log(f"- Ma trận user–item {cf.X.shape}, nnz={cf.X.nnz:,} + top-{max(CF_NEIGHBORS)} lân cận ({time.time() - t:.0f}s)")

cf_results = {}
for N in CF_NEIGHBORS:
    cf.set_neighbors(N)
    with open(ARTIFACTS / f"cf_knn_{N}.pkl", "wb") as f:
        pickle.dump({"neigh": cf.neigh, "sims": cf.sims}, f)
    res = evaluate(cf, val_contexts, val_visitors, val_targets)
    res_warm = evaluate(
        cf,
        [c for c, m in zip(val_contexts, val_warm_mask) if m],
        [v for v, m in zip(val_visitors, val_warm_mask) if m],
        [t for t, m in zip(val_targets, val_warm_mask) if m],
    )
    cf_results[N] = res
    log(fmt_row(f"CF-KNN (N={N}, toàn bộ val)", res))
    log(fmt_row(f"CF-KNN (N={N}, chỉ warm user)", res_warm))
res_cf_cold = evaluate(cf, cold_contexts, cold_visitors, cold_targets)
log(fmt_row(f"CF-KNN (N={CF_NEIGHBORS[-1]}, cold-target)", res_cf_cold))

# ---------------------------------------------------------- B7: Session-KNN
log()
log("## B7. Session Item-KNN (đồng xuất hiện trong session)")
t = time.time()
sknn = SessionKNNModel(popularity_ranking=pop.ranking)
sknn.fit(train_df, item2idx, n_items)
with open(ARTIFACTS / "session_cooc.pkl", "wb") as f:
    pickle.dump({"S": sknn.S}, f)
log(f"- Ma trận item–item đồng xuất hiện {sknn.S.shape}, nnz={sknn.S.nnz:,} ({time.time() - t:.0f}s)")

sk_results = {}
for tail in SESSION_TAIL:
    t = time.time()
    sknn.tail = tail
    res = evaluate(sknn, val_contexts, val_visitors, val_targets)
    sk_results[tail] = res
    log(fmt_row(f"Session-KNN (tail={tail})", res))
    log(f"  (đánh giá tail={tail}: {time.time() - t:.0f}s)")
res_sk_cold = evaluate(sknn, cold_contexts, cold_visitors, cold_targets)
log(fmt_row(f"Session-KNN (cold-target)", res_sk_cold))

# ---------------------------------------------------------- so sánh
best_n = max(cf_results, key=lambda n: cf_results[n]["MRR@20"])
best_tail = max(sk_results, key=lambda t: sk_results[t]["MRR@20"])
log()
log("## So sánh trên validation")
log()
log("| Mô hình | " + " | ".join(KEYS) + " |")
log("|---|---|---|---|---|")
log(fmt_row(f"Popularity (B5)", res_pop))
log(fmt_row(f"CF-KNN N={best_n} (B6)", cf_results[best_n]))
log(fmt_row(f"Session-KNN tail={best_tail} (B7)", sk_results[best_tail]))
log()
log("### Nhận xét")
log(f"- CF-KNN đạt tốt nhất tại N={best_n} (MRR@20={cf_results[best_n]['MRR@20']:.4f});")
log("  do ~90% session thuộc cold-user nên phần lớn rơi về popularity fallback.")
log(f"- Session-KNN đạt tốt nhất tại tail={best_tail} (MRR@20={sk_results[best_tail]['MRR@20']:.4f}).")
log("- Cả 3 mô hình đều không gợi ý được item lạ (cold-target) — cần hướng content-based.")
log()
log("## Tham số chọn (dùng cho B9 – đánh giá test)")
log(f"- CF_NEIGHBORS chọn: {best_n}")
log(f"- SESSION_TAIL chọn: {best_tail}")
log()
log("## Artifacts")
log("- models_artifacts/popularity.pkl | cf_matrix.pkl | cf_knn_{50,100,200}.pkl | session_cooc.pkl")

(REPORTS / "models_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
log()
log(f"✅ Đã lưu reports/models_report.md (tổng {time.time() - t0:.0f}s)")

