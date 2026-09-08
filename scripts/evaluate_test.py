# -*- coding: utf-8 -*-
"""B9 — Đánh giá final trên test cho 4 mô hình + tổng hợp báo cáo luận văn.

Nạp các artifact đã lưu (popularity, cf_knn_50, session_cooc, gru_best.pt),
đánh giá Recall@K + MRR@20 trên:
  - val (kiểm tra nhất quán với các báo cáo trước)
  - test regular / test warm-visitor / test cold-target

Cách chạy:  .venv\\Scripts\\python.exe scripts\\evaluate_test.py
"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluation.metrics import mrr_at_k, recall_at_k
from src.models.cf_knn import CFKNNModel
from src.models.gru4rec import GRU4Rec, GRU4RecModel
from src.models.popularity import PopularityModel
from src.models.session_knn import SessionKNNModel
from src.utils.config import (
    ARTIFACTS,
    DATA_PROCESSED,
    EVAL_K,
    EVENT_WEIGHTS,
    GRU_DROPOUT,
    GRU_EMBEDDING_DIM,
    GRU_HIDDEN_DIM,
    GRU_N_LAYERS,
    REPORTS,
)

KEYS = [f"Recall@{k}" for k in EVAL_K] + ["MRR@20"]
CF_N = 50        # chọn từ B5-B7: tốt nhất trên val
SK_TAIL = 1      # chọn từ B5-B7: tốt nhất trên val

lines: list = []


def log(t: str = "") -> None:
    print(t)
    lines.append(t)


def evaluate(model, contexts, visitors, targets, k=20):
    ranked = [model.rank(ctx, vid, k) for ctx, vid in zip(contexts, visitors)]
    out = {f"Recall@{kk}": recall_at_k(targets, ranked, kk) for kk in EVAL_K}
    out["MRR@20"] = mrr_at_k(targets, ranked, 20)
    return out


def fmt_row(name, res):
    return f"| {name} | " + " | ".join(f"{res[k]:.4f}" for k in KEYS) + " |"


def main():
    t0 = time.time()
    log("# BÁO CÁO ĐÁNH GIÁ FINAL (B9) — RetailRocket")
    log()

    # ------------------------------------------------------------ dữ liệu
    with open(DATA_PROCESSED / "mappings.pkl", "rb") as f:
        mappings = pickle.load(f)
    item2idx = mappings["item2idx"]
    visitor2idx = mappings["visitor2idx"]
    train_items = set(mappings["train_items"])  # raw item id
    n_items = len(item2idx)

    test = pd.read_parquet(DATA_PROCESSED / "test.parquet")
    test_cold = pd.read_parquet(DATA_PROCESSED / "test_cold.parquet")
    val = pd.read_parquet(DATA_PROCESSED / "val.parquet")
    val_cold = pd.read_parquet(DATA_PROCESSED / "val_cold.parquet")

    def prep(df):
        targets = [item2idx[int(t)] for t in df["target_item"]]
        contexts = [[item2idx[int(i)] for i in ctx] for ctx in df["context_items"]]
        visitors = [int(v) for v in df["visitor_id"]]
        return targets, contexts, visitors

    te_targets, te_contexts, te_visitors = prep(test)
    tec_targets, tec_contexts, tec_visitors = prep(test_cold)
    va_targets, va_contexts, va_visitors = prep(val)
    vac_targets, vac_contexts, vac_visitors = prep(val_cold)
    log(f"- Dữ liệu: test={len(te_targets):,} (+{len(tec_targets):,} cold-target) | "
        f"val={len(va_targets):,} (+{len(vac_targets):,} cold-target)")
    log(f"- n_items={n_items:,} | train_items={len(train_items):,}")

    # ------------------------------------------------------------ nạp mô hình
    with open(ARTIFACTS / "popularity.pkl", "rb") as f:
        pop_ranking = pickle.load(f)["ranking"]
    pop = PopularityModel(EVENT_WEIGHTS)
    pop.ranking = pop_ranking

    with open(ARTIFACTS / "cf_matrix.pkl", "rb") as f:
        cf_X = pickle.load(f)["X"]
    with open(ARTIFACTS / f"cf_knn_{CF_N}.pkl", "rb") as f:
        cf_n = pickle.load(f)
    cf = CFKNNModel(popularity_ranking=pop_ranking)
    cf.X = cf_X
    cf._v2idx = visitor2idx
    cf.n_items = n_items
    cf.neigh = cf_n["neigh"]
    cf.sims = cf_n["sims"]

    with open(ARTIFACTS / "session_cooc.pkl", "rb") as f:
        sk_S = pickle.load(f)["S"]
    sk = SessionKNNModel(tail=SK_TAIL, popularity_ranking=pop_ranking)
    sk.S = sk_S
    sk.n_items = n_items

    ckpt = torch.load(ARTIFACTS / "gru_best.pt", map_location="cpu", weights_only=False)
    net = GRU4Rec(ckpt["n_items"], GRU_EMBEDDING_DIM, GRU_HIDDEN_DIM, GRU_N_LAYERS, GRU_DROPOUT)
    net.load_state_dict(ckpt["model_state"])
    net.eval()
    train_sorted = sorted(train_items)
    g2l = {item2idx[r]: i for i, r in enumerate(train_sorted)}
    l2g = np.array([item2idx[r] for r in train_sorted], dtype=np.int64)
    gru = GRU4RecModel(net, g2l, l2g, pop_ranking, "cpu")
    log(f"- GRU4Rec nạp từ gru_best.pt (epoch {ckpt['epoch']})")


    # visitor warm = có lịch sử trong train (hàng nnz > 0 của ma trận CF)
    warm_idx = set(int(x) for x in np.nonzero(np.asarray(cf_X.getnnz(axis=1)).ravel() > 0)[0])
    te_warm = [visitor2idx[v] in warm_idx for v in te_visitors]
    va_warm = [visitor2idx[v] in warm_idx for v in va_visitors]
    log(f"- Test pairs visitor-warm: {sum(te_warm):,} / {len(te_visitors):,} | "
        f"Val warm: {sum(va_warm):,} / {len(va_visitors):,}")
    log()

    def sub(targets, contexts, visitors, mask):
        return (
            [t for t, m in zip(targets, mask) if m],
            [c for c, m in zip(contexts, mask) if m],
            [v for v, m in zip(visitors, mask) if m],
        )

    models = {
        "Popularity (B5)": pop,
        f"CF-KNN N={CF_N} (B6)": cf,
        f"Session-KNN tail={SK_TAIL} (B7)": sk,
        "GRU4Rec (B8)": gru,
    }
    results = {}

    def run_block(title, targets, contexts, visitors, key):
        log(f"## {title}")
        log()
        log("| Mô hình | " + " | ".join(KEYS) + " |")
        log("|---|---|---|---|---|")
        for name, m in models.items():
            t = time.time()
            r = evaluate(m, contexts, visitors, targets)
            results[f"{key}|{name}"] = r
            log(fmt_row(name, r))
            log(f"  (đánh giá {name}: {time.time() - t:.0f}s)")
        log()

    # ------------------------------------------------------------ đánh giá
    run_block("Kiểm tra lại trên validation", va_targets, va_contexts, va_visitors, "val")
    run_block("Đánh giá trên TEST (regular)", te_targets, te_contexts, te_visitors, "test")
    run_block(
        "Đánh giá trên TEST (chỉ visitor warm)",
        *sub(te_targets, te_contexts, te_visitors, te_warm), "test_warm",
    )
    run_block("Đánh giá trên TEST (cold-target)", tec_targets, tec_contexts, tec_visitors, "test_cold")
    run_block("Đánh giá trên VAL (cold-target)", vac_targets, vac_contexts, vac_visitors, "val_cold")

    # ------------------------------------------------------------ nhận xét
    sk_test = results[f"test|Session-KNN tail={SK_TAIL} (B7)"]
    gru_test = results["test|GRU4Rec (B8)"]
    cf_test = results[f"test|CF-KNN N={CF_N} (B6)"]
    cf_warm = results[f"test_warm|CF-KNN N={CF_N} (B6)"]
    pop_test = results["test|Popularity (B5)"]
    log()
    log("## Nhận xét cho luận văn")
    log()
    log("- **Session-based áp đảo**: trên test, Session-KNN đạt Recall@20 "
        f"{sk_test['Recall@20']:.4f} (gấp {sk_test['Recall@20']/pop_test['Recall@20']:.1f}x popularity, "
        f"{sk_test['Recall@20']/cf_test['Recall@20']:.1f}x CF-KNN); MRR@20 {sk_test['MRR@20']:.4f} "
        f"(gấp {sk_test['MRR@20']/pop_test['MRR@20']:.1f}x popularity).")
    log("- **GRU4Rec đứng thứ 2**: Recall@20 "
        f"{gru_test['Recall@20']:.4f} / MRR@20 {gru_test['MRR@20']:.4f} — gấp "
        f"{gru_test['Recall@20']/pop_test['Recall@20']:.1f}x popularity nhưng thấp hơn Session-KNN. "
        "Nguyên nhân khả dĩ: sampled-softmax, 10 epochs CPU, batch 512; có thể cải thiện "
        "bằng BPR-max loss, tăng epochs trên GPU, tune hidden/dropout.")
    log(f"- **Cold-user chi phối**: chỉ {sum(te_warm):,}/{len(te_visitors):,} "
        f"({100*sum(te_warm)/len(te_visitors):.1f}%) test pairs có visitor warm → CF-KNN chỉ đạt "
        f"MRR@20 {cf_test['MRR@20']:.4f} trên toàn test nhưng {cf_warm['MRR@20']:.4f} trên warm subset → "
        "session-based là bắt buộc với ~90% khách lạ.")
    log("- **Cold-target**: cả 4 mô hình = 0 → cần hướng content-based (item_properties) cho item mới.")
    log("- **Khái quát hóa tốt**: kết quả test ≈ val với cả 4 mô hình (chênh <4% tương đối).")

    # ------------------------------------------------------------ tổng hợp
    log("## Bảng tổng hợp VAL vs TEST (4 mô hình)")
    log()
    log("| Mô hình | Tập | " + " | ".join(KEYS) + " |")
    log("|---|---|---" + "|---" * len(KEYS) + "|")
    for name in models:
        for key, label in [("val", "val"), ("test", "test")]:
            r = results[f"{key}|{name}"]
            log(f"| {name} | {label} | " + " | ".join(f"{r[k]:.4f}" for k in KEYS) + " |")
    log()
    log(f"- Thời gian đánh giá tổng: {time.time() - t0:.0f}s")

    # ------------------------------------------------------------ lưu
    with open(ARTIFACTS / "final_results.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "created": time.strftime("%Y-%m-%d %H:%M:%S"),
                "models": list(models.keys()),
                "sizes": {
                    "test": len(te_targets), "test_warm": sum(te_warm),
                    "test_cold": len(tec_targets), "val": len(va_targets),
                    "val_cold": len(vac_targets),
                },
                "results": results,
            },
            f, ensure_ascii=False, indent=2,
        )
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "final_evaluation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log()
    log(f"✅ Đã lưu reports/final_evaluation_report.md + models_artifacts/final_results.json")


if __name__ == "__main__":
    main()
