# -*- coding: utf-8 -*-
"""Các chỉ số đánh giá: Recall@K, MRR@K."""


def recall_at_k(targets, ranked_lists, k):
    """Tỷ lệ target nằm trong top-k của danh sách xếp hạng."""
    hits = 0
    for t, rl in zip(targets, ranked_lists):
        if rl is not None and t in rl[:k]:
            hits += 1
    return hits / len(targets) if len(targets) else 0.0


def mrr_at_k(targets, ranked_lists, k):
    """MRR@K: trung bình nghịch đảo vị trí của target trong top-k (0 nếu ngoài top-k)."""
    rr = 0.0
    for t, rl in zip(targets, ranked_lists):
        if rl is None:
            continue
        for pos, x in enumerate(rl[:k], start=1):
            if x == t:
                rr += 1.0 / pos
                break
    return rr / len(targets) if len(targets) else 0.0
