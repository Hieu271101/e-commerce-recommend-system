# -*- coding: utf-8 -*-
"""B9.5 — Content-based cold-start: huấn luyện + đánh giá Content-KNN & Hybrid.

Đặc trưng nội dung: danh mục lá + danh mục cha + log giá + trạng thái bán.
Hybrid = alpha * Session-KNN + (1-alpha) * Content-KNN, tune alpha trên val union.

Cách chạy:  .venv\\Scripts\\python.exe scripts\\train_content.py
"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluation.metrics import mrr_at_k, recall_at_k
from src.models.base import rank_by_popularity
from src.models.content_knn import ContentKNNModel
from src.models.session_knn import SessionKNNModel
from src.utils.config import ARTIFACTS, DATA_PROCESSED, DATA_RAW, EVAL_K, REPORTS

KEYS = [f"Recall@{k}" for k in EVAL_K] + ["MRR@20"]
ALPHAS = [0.3, 0.5, 0.7, 0.9]

lines: list = []


def log(t: str = "") -> None:
    print(t, flush=True)
    lines.append(t)


def metrics(targets, ranked):
    out = {f"Recall@{kk}": recall_at_k(targets, ranked, kk) for kk in EVAL_K}
    out["MRR@20"] = mrr_at_k(targets, ranked, 20)
    return out


def fmt_row(name, res):
    return f"| {name} | " + " | ".join(f"{res[k]:.4f}" for k in KEYS) + " |"


def evaluate(model, contexts, targets, k=20):
    ranked = [model.rank(ctx, None, k) for ctx in contexts]
    return metrics(targets, ranked)


def hybrid_sweep(sk, content, contexts, alphas, k=20):
    """Tính trước điểm session + content 1 lần cho mỗi ngữ cảnh, quét alpha.

    Vector hóa bằng numpy: hợp nhất ứng viên session + content, chuẩn hóa
    điểm từng nguồn, tổ hợp tuyến tính theo alpha rồi lấy top-k.
    """
    per_alpha = {a: [] for a in alphas}
    pop = content.popularity_ranking
    for ctx in contexts:
        ctxf = [int(x) for x in ctx if 0 <= int(x) < content.n_items]
        banned = set(ctxf)
        sess = sk._aggregate(ctxf)
        pool, s = content._pool_scores(ctxf)
        uniq = sess[0] if sess is not None else np.array([], dtype=np.int32)
        acc = sess[1] if sess is not None else np.array([], dtype=np.float32)
        if pool is None:
            pool, s = np.array([], dtype=np.int32), np.array([], dtype=np.float32)
        smax = float(acc.max()) if acc.size else 0.0
        cmax = float(s.max()) if s.size else 0.0
        union = np.union1d(uniq, pool)
        if union.size == 0:
            base = rank_by_popularity(pop, ctxf, k)
            for a in alphas:
                per_alpha[a].append(base)
            continue
        sv = np.zeros(union.size, dtype=np.float32)
        cv = np.zeros(union.size, dtype=np.float32)
        if uniq.size and smax > 0:
            pos = np.searchsorted(union, uniq)
            sv[pos] = acc / smax
        if pool.size and cmax > 0:
            pos = np.searchsorted(union, pool)
            cv[pos] = s / cmax
        mask = ~np.isin(union, list(banned))
        keep, svk, cvk = union[mask], sv[mask], cv[mask]
        if keep.size == 0:
            base = rank_by_popularity(pop, ctxf, k)
            for a in alphas:
                per_alpha[a].append(base)
            continue
        for a in alphas:
            tot = a * svk + (1.0 - a) * cvk
            if tot.size <= k:
                order = np.argsort(-tot, kind="stable")
            else:
                order = np.argpartition(-tot, k - 1)[:k]
                order = order[np.argsort(-tot[order], kind="stable")]
            per_alpha[a].append([int(i) for i in keep[order]])
    return per_alpha



def main():
    t0 = time.time()
    log("# BÁO CÁO CONTENT-BASED COLD-START (B9.5) — RetailRocket")
    log()

    with open(DATA_PROCESSED / "mappings.pkl", "rb") as f:
        mappings = pickle.load(f)
    item2idx = mappings["item2idx"]
    n_items = len(item2idx)

    content_df = pd.read_parquet(DATA_PROCESSED / "item_content_raw.parquet")
    tree = pd.read_csv(DATA_RAW / "category_tree.csv")
    with open(ARTIFACTS / "popularity.pkl", "rb") as f:
        pop_ranking = pickle.load(f)["ranking"]

    content = ContentKNNModel(popularity_ranking=pop_ranking)
    content.fit(content_df, item2idx, tree)
    with open(ARTIFACTS / "content_model.pkl", "wb") as f:
        pickle.dump(content, f)
    log(f"- Content-KNN fit xong ({time.time()-t0:.0f}s): {n_items:,} item; "
        f"{len(content.leaf2items):,} danh mục lá, {len(content.parent2items):,} danh mục cha")
    cov = int((content.leaf >= 0).sum())
    log(f"- Item có danh mục: {cov:,}/{n_items:,} ({100*cov/n_items:.1f}%)")

    with open(ARTIFACTS / "session_cooc.pkl", "rb") as f:
        sk_S = pickle.load(f)["S"]
    sk = SessionKNNModel(tail=1, popularity_ranking=pop_ranking)
    sk.S = sk_S
    sk.n_items = n_items

    def prep(df):
        targets = [item2idx[int(t)] for t in df["target_item"]]
        contexts = [[item2idx[int(i)] for i in ctx] for ctx in df["context_items"]]
        return targets, contexts

    val = pd.read_parquet(DATA_PROCESSED / "val.parquet")
    val_cold = pd.read_parquet(DATA_PROCESSED / "val_cold.parquet")
    test = pd.read_parquet(DATA_PROCESSED / "test.parquet")
    test_cold = pd.read_parquet(DATA_PROCESSED / "test_cold.parquet")
    va_t, va_c = prep(val)
    vac_t, vac_c = prep(val_cold)
    te_t, te_c = prep(test)
    tec_t, tec_c = prep(test_cold)
    log(f"- val={len(va_t):,} (+{len(vac_t):,} cold) | test={len(te_t):,} (+{len(tec_t):,} cold)")

    for name, tg in [("val_cold", vac_t), ("test_cold", tec_t)]:
        c = sum(1 for t in tg if content.leaf[t] >= 0)
        log(f"- {name} targets có danh mục: {c:,}/{len(tg):,} ({100*c/len(tg):.1f}%)")

    # ---------------- 1. Content-KNN riêng lẻ
    log()
    log("## 1. Content-KNN riêng lẻ")
    log()
    log("| Tập | " + " | ".join(KEYS) + " |")
    log("|---|---|---|---|---|")
    content_res = {}
    for name, (tg, cxs) in [("val", (va_t, va_c)), ("val_cold", (vac_t, vac_c)),
                             ("test", (te_t, te_c)), ("test_cold", (tec_t, tec_c))]:
        t = time.time()
        r = evaluate(content, cxs, tg)
        content_res[name] = r
        log(fmt_row(f"Content-KNN ({name})", r))
        log(f"  _(chạy {time.time()-t:.0f}s)_")
    log()

    # ---------------- 2. Hybrid: tune alpha trên val union
    log("## 2. Hybrid Session-KNN + Content-KNN — tune alpha trên val union")
    log()
    va_union_t, va_union_c = va_t + vac_t, va_c + vac_c
    te_union_t, te_union_c = te_t + tec_t, te_c + tec_c
    t = time.time()
    per_alpha_val = hybrid_sweep(sk, content, va_union_c, ALPHAS)
    log(f"  _(quét alpha trên val union: {time.time()-t:.0f}s)_")
    log("| alpha | " + " | ".join(KEYS) + " |")
    log("|---|---|---|---|---|")
    best_alpha, best_mrr = None, -1.0
    alpha_res = {}
    for a in ALPHAS:
        r = metrics(va_union_t, per_alpha_val[a])
        alpha_res[str(a)] = r
        if r["MRR@20"] > best_mrr:
            best_mrr, best_alpha = r["MRR@20"], a
        log(fmt_row(f"alpha={a}", r))
    log(f"- **Chọn alpha={best_alpha}** (MRR@20={best_mrr:.4f} trên val union)")
    log()

    # ---------------- 3. Hybrid final với alpha tốt nhất
    log(f"## 3. Hybrid final (alpha={best_alpha})")
    log()
    log("| Tập | " + " | ".join(KEYS) + " |")
    log("|---|---|---|---|---|")
    hybrid_res = {}
    for name, (tg, cxs) in [("val", (va_t, va_c)), ("val_cold", (vac_t, vac_c)),
                             ("test", (te_t, te_c)), ("test_cold", (tec_t, tec_c)),
                             ("val_union", (va_union_t, va_union_c)),
                             ("test_union", (te_union_t, te_union_c))]:
        t = time.time()
        per = hybrid_sweep(sk, content, cxs, [best_alpha])
        r = metrics(tg, per[best_alpha])
        hybrid_res[name] = r
        log(fmt_row(f"Hybrid ({name})", r))
        log(f"  _(chạy {time.time()-t:.0f}s)_")
    log()

    # ---------------- 4. So sánh tổng hợp trên test union
    log("## 4. So sánh trên test union (9.355 warm + 490 cold = 9.845 cặp)")
    log()
    log("| Mô hình | " + " | ".join(KEYS) + " |")
    log("|---|---|---|---|---|")
    sk_union = evaluate(sk, te_union_c, te_union_t)
    cont_union = evaluate(content, te_union_c, te_union_t)
    log(fmt_row("Session-KNN", sk_union))
    log(fmt_row("Content-KNN", cont_union))
    log(fmt_row(f"Hybrid (alpha={best_alpha})", hybrid_res["test_union"]))
    log()

    # ---------------- 5. Kết quả cold-target chi tiết
    log("## 5. Recall@20 trên tập cold-target (các mô hình B5-B8 đều = 0)")
    log()
    log("| Mô hình | val_cold | test_cold |")
    log("|---|---|---|")
    log("| Popularity | 0.0000 | 0.0000 |")
    log("| CF-KNN (N=50) | 0.0000 | 0.0000 |")
    log("| Session-KNN (tail=1) | 0.0000 | 0.0000 |")
    log("| GRU4Rec | 0.0000 | 0.0000 |")
    log(f"| **Content-KNN** | {content_res['val_cold']['Recall@20']:.4f} "
        f"| {content_res['test_cold']['Recall@20']:.4f} |")
    log(f"| **Hybrid** | {hybrid_res['val_cold']['Recall@20']:.4f} "
        f"| {hybrid_res['test_cold']['Recall@20']:.4f} |")
    log()

    # ---------------- 6. Nhận xét
    log("## 6. Nhận xét cho luận văn")
    log()
    log("- Content-KNN **khôi phục Recall > 0 trên tập cold-target** mà 4 mô hình B5-B8 "
        "đều bỏ sót hoàn toàn: minh chứng trực tiếp cho giá trị của đặc trưng nội dung "
        "trong xử lý cold-start (mục 1.2.2, 3.5.3 target.md).")
    log("- Trên tập warm, Content-KNN yếu hơn hẳn Session-KNN (không có tín hiệu hành vi) "
        "→ Hybrid dùng alpha cao nghiêng về session, chỉ bổ sung content cho item lạ/cold.")
    log("- Hybrid giữ gần như toàn bộ sức mạnh của Session-KNN trên warm (xem bảng mục 4) "
        "đồng thời mang lại khả năng gợi ý item mới — là mô hình đề xuất phục vụ demo B10.")
    log("- Hạn chế: ~14% cold-target không có danh mục (item_properties thiếu) → cần crawl "
        "bổ sung metadata hoặc dùng text/image embedding; đây là hướng mở rộng.")
    log(f"- Tổng thời gian: {time.time()-t0:.0f}s")

    # ---------------- lưu kết quả
    results = {
        "content_knn": content_res,
        "hybrid": hybrid_res,
        "alpha_sweep_val_union": alpha_res,
        "best_alpha": best_alpha,
        "session_knn_test_union": sk_union,
        "content_knn_test_union": cont_union,
    }
    with open(ARTIFACTS / "content_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    REPORTS.mkdir(exist_ok=True)
    with open(REPORTS / "content_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    log()
    log(f"→ Lưu reports/content_report.md + models_artifacts/content_results.json")


if __name__ == "__main__":
    main()
