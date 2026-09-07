# -*- coding: utf-8 -*-
"""B8 — Huấn luyện GRU4Rec với checkpoint theo mốc (mỗi epoch).

Chạy local (CPU):  .venv\\Scripts\\python.exe scripts\\train_gru.py
Kiểm tra nhanh:     python scripts/train_gru.py --quick
Kaggle (GPU):       python scripts/train_gru.py --device cuda
Resume:             python scripts/train_gru.py --resume models_artifacts/gru_checkpoint_latest.pt

Sau mỗi epoch script ghi gru_results.json (kết quả theo mốc) + checkpoint,
nên nếu bị gián đoạn vẫn giữ được toàn bộ tiến trình.
"""
import argparse
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluation.metrics import mrr_at_k, recall_at_k
from src.models.gru4rec import GRU4Rec, GRU4RecModel, build_sequences
from src.utils.config import (
    ARTIFACTS,
    DATA_PROCESSED,
    EVAL_K,
    GRU_BATCH_SIZE,
    GRU_DROPOUT,
    GRU_EMBEDDING_DIM,
    GRU_EPOCHS,
    GRU_HIDDEN_DIM,
    GRU_LEARNING_RATE,
    GRU_MAX_SEQ,
    GRU_MAX_TRAIN_SESSIONS,
    GRU_N_LAYERS,
    GRU_NEG_SAMPLES,
    RANDOM_SEED,
    REPORTS,
)


def get_args(argv=None):
    p = argparse.ArgumentParser(description="GRU4Rec trainer")
    p.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    p.add_argument("--epochs", type=int, default=GRU_EPOCHS)
    p.add_argument("--max-sessions", type=int, default=GRU_MAX_TRAIN_SESSIONS)
    p.add_argument("--batch-size", type=int, default=GRU_BATCH_SIZE)
    p.add_argument("--lr", type=float, default=GRU_LEARNING_RATE)
    p.add_argument("--neg", type=int, default=GRU_NEG_SAMPLES)
    p.add_argument("--val-limit", type=int, default=0, help="0 = đánh giá toàn bộ val")
    p.add_argument("--resume", default=None)
    p.add_argument("--quick", action="store_true", help="chạy smoke test nhanh (1 epoch, ít session)")
    p.add_argument("--seed", type=int, default=RANDOM_SEED)
    p.add_argument("--out-dir", default=str(ARTIFACTS))
    return p.parse_args(argv)


def evaluate(model, contexts, visitors, targets, k=20):
    ranked = [model.rank(c, v, k) for c, v in zip(contexts, visitors)]
    out = {f"Recall@{kk}": recall_at_k(targets, ranked, kk) for kk in EVAL_K}
    out["MRR@20"] = mrr_at_k(targets, ranked, 20)
    return out


def main(argv=None):
    args = get_args(argv)
    if args.quick:
        args.epochs = 1
        args.max_sessions = 5000
        args.batch_size = 64
        args.neg = 256
        args.val_limit = 200
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    if args.device == "auto":
        args.device = "cuda" if torch.cuda.is_available() else "cpu"
    device = torch.device(args.device)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / "gru_results.json"
    print(f"[GRU4Rec] device={device} epochs={args.epochs} "
          f"max_sessions={args.max_sessions} batch={args.batch_size} neg={args.neg}")

    # ---------- 1. Dữ liệu
    with open(DATA_PROCESSED / "mappings.pkl", "rb") as f:
        mappings = pickle.load(f)
    item2idx = mappings["item2idx"]
    train_items = set(mappings["train_items"])  # raw item id (domain = key của item2idx)
    train_sorted = sorted(train_items)
    global2local = {item2idx[r]: i for i, r in enumerate(train_sorted)}  # idx -> local
    local2global = np.array([item2idx[r] for r in train_sorted], dtype=np.int64)  # local -> idx
    n_items = len(train_sorted)
    print(f"[GRU4Rec] train items (softmax): {n_items:,}")

    train_df = pd.read_parquet(DATA_PROCESSED / "train.parquet")
    if args.max_sessions and len(train_df) > args.max_sessions:
        rng = np.random.default_rng(args.seed)
        idx = rng.choice(len(train_df), size=args.max_sessions, replace=False)
        train_df = train_df.iloc[np.sort(idx)].reset_index(drop=True)
    val = pd.read_parquet(DATA_PROCESSED / "val.parquet")
    val_targets = [item2idx[int(t)] for t in val["target_item"]]
    val_contexts = [[item2idx[int(i)] for i in c] for c in val["context_items"]]
    val_visitors = [int(v) for v in val["visitor_id"]]
    if args.val_limit and args.val_limit < len(val):
        val_targets = val_targets[: args.val_limit]
        val_contexts = val_contexts[: args.val_limit]
        val_visitors = val_visitors[: args.val_limit]
    with open(ARTIFACTS / "popularity.pkl", "rb") as f:
        pop_ranking = pickle.load(f)["ranking"]

    t = time.time()
    X, T, L = build_sequences(train_df, item2idx, global2local, GRU_MAX_SEQ)
    n_trans = len(X)
    print(f"[GRU4Rec] {len(train_df):,} session -> {n_trans:,} pairs ({time.time() - t:.0f}s)")
    counts = np.bincount(T[T >= 0], minlength=n_items).astype(np.float64)
    counts[counts == 0] = 1e-6
    weights = torch.tensor(counts ** 0.75, dtype=torch.float64)

    # ---------- 2. Mô hình
    model = GRU4Rec(n_items, GRU_EMBEDDING_DIM, GRU_HIDDEN_DIM, GRU_N_LAYERS, GRU_DROPOUT).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)
    lossfn = nn.CrossEntropyLoss()

    # ---------- 3. Resume (nếu có)
    start_epoch = 1
    history = {"device": str(device), "args": vars(args), "epochs": []}
    best = {"epoch": 0, "MRR@20": 0.0}
    if args.resume:
        ckpt = torch.load(args.resume, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model_state"])
        opt.load_state_dict(ckpt["opt_state"])
        start_epoch = ckpt["epoch"] + 1
        if results_path.exists():
            with open(results_path, encoding="utf-8") as f:
                history = json.load(f)
        for e in history["epochs"]:
            if e["val"]["MRR@20"] > best["MRR@20"]:
                best = {"epoch": e["epoch"], "MRR@20": e["val"]["MRR@20"]}
        print(f"[GRU4Rec] resume sau epoch {ckpt['epoch']} -> tiep epoch {start_epoch}")

    # ---------- 4. Vòng lặp huấn luyện
    steps = (n_trans + args.batch_size - 1) // args.batch_size
    for epoch in range(start_epoch, args.epochs + 1):
        t0 = time.time()
        model.train()
        perm = np.random.permutation(n_trans)
        total_loss, nb = 0.0, 0
        for s in range(steps):
            b = perm[s * args.batch_size : (s + 1) * args.batch_size]
            Xb = torch.tensor(X[b], dtype=torch.long, device=device)
            Tb = torch.tensor(T[b], dtype=torch.long, device=device)
            Lb = torch.tensor(L[b], dtype=torch.long)
            h = model(Xb, Lb)
            hmax = h.size(1)
            mask = Tb[:, :hmax] >= 0
            h_flat = h[mask]
            tgt = Tb[:, :hmax][mask]
            logits = model.logits(h_flat)  # [V, n_items]
            neg = (
                torch.multinomial(weights, tgt.numel() * args.neg, replacement=True)
                .view(tgt.numel(), args.neg)
                .to(device)
            )
            pos = logits.gather(1, tgt.unsqueeze(1))
            neg_logits = logits.gather(1, neg)
            all_logits = torch.cat([pos, neg_logits], dim=1)
            loss = lossfn(all_logits, torch.zeros(tgt.numel(), dtype=torch.long, device=device))
            opt.zero_grad()
            loss.backward()
            opt.step()
            total_loss += float(loss.item()) * int(tgt.numel())
            nb += int(tgt.numel())
            if s % max(steps // 5, 1) == 0:
                print(f"  epoch {epoch} | step {s}/{steps} | loss {loss.item():.3f}")
        avg_loss = total_loss / max(nb, 1)

        # ---------- 5. Đánh giá val + lưu mốc
        model.eval()
        gm = GRU4RecModel(model, global2local, local2global, pop_ranking, device)
        res = evaluate(gm, val_contexts, val_visitors, val_targets)
        history["epochs"].append(
            {
                "epoch": epoch,
                "train_loss": round(avg_loss, 6),
                "val": res,
                "minutes": round((time.time() - t0) / 60, 2),
            }
        )
        with open(results_path, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        print(
            f"epoch {epoch}/{args.epochs} | loss {avg_loss:.4f} | "
            f"MRR@20 {res['MRR@20']:.4f} | Recall@20 {res['Recall@20']:.4f} | "
            f"{(time.time() - t0):.0f}s"
        )
        ckpt = {
            "epoch": epoch,
            "model_state": model.state_dict(),
            "opt_state": opt.state_dict(),
            "args": vars(args),
            "n_items": n_items,
        }
        torch.save(ckpt, out_dir / "gru_checkpoint_latest.pt")
        torch.save(ckpt, out_dir / f"gru_checkpoint_epoch{epoch}.pt")
        if res["MRR@20"] > best["MRR@20"]:
            best = {"epoch": epoch, "MRR@20": res["MRR@20"]}
            torch.save(ckpt, out_dir / "gru_best.pt")
            print(f"  -> best moi tai epoch {epoch} (MRR@20={res['MRR@20']:.4f})")


    # ---------- 6. Báo cáo huấn luyện
    header = " | ".join([f"Recall@{k}" for k in EVAL_K])
    report = [
        "# BÁO CÁO HUẤN LUYỆN GRU4Rec (B8) — RetailRocket",
        "",
        f"- Device: `{device}` | epochs: {args.epochs} | batch: {args.batch_size} | neg: {args.neg} | lr: {args.lr}",
        f"- Tham số: emb={GRU_EMBEDDING_DIM}, hidden={GRU_HIDDEN_DIM}, layers={GRU_N_LAYERS}, dropout={GRU_DROPOUT}, max_seq={GRU_MAX_SEQ}",
        f"- Số session train: {len(train_df):,} -> {n_trans:,} cặp huấn luyện | item trong softmax: {n_items:,}",
        "",
        "| Epoch | Train loss | " + header + " | MRR@20 | Phút |",
        "|---|---|---" + "|---" * len(EVAL_K) + "|---|---|",
    ]
    for e in history["epochs"]:
        v = e["val"]
        report.append(
            f"| {e['epoch']} | {e['train_loss']:.4f} | "
            + " | ".join(f"{v[f'Recall@{k}']:.4f}" for k in EVAL_K)
            + f" | {v['MRR@20']:.4f} | {e['minutes']} |"
        )
    report += [
        "",
        f"- **Best: epoch {best['epoch']} (MRR@20={best['MRR@20']:.4f})** -> `gru_best.pt`",
        "",
        "- Lưu ý: cold-target luôn = 0 vì softmax chỉ gồm item train (đánh giá cold riêng ở B9).",
        "- Checkpoint từng epoch: `gru_checkpoint_epoch*.pt`; resume: `--resume gru_checkpoint_latest.pt`.",
    ]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "gru_training_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("Xong. Bao cao: reports/gru_training_report.md")


if __name__ == "__main__":
    main()
