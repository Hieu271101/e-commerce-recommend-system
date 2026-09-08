# -*- coding: utf-8 -*-
"""B9.5 — Hybrid: kết hợp Session Item-KNN + Content-KNN (xử lý cold-start).

Điểm cuối = alpha * session_score_norm + (1 - alpha) * content_score_norm.
Item mới (cold) không có điểm session nên được đưa lên hoàn toàn bằng
điểm nội dung — đây là mô hình chính phục vụ demo (B10).
"""
from src.models.base import BaseModel, rank_by_popularity


class HybridModel(BaseModel):
    name = "Hybrid"

    def __init__(self, session_model, content_model, alpha=0.7):
        self.session_model = session_model
        self.content_model = content_model
        self.alpha = alpha  # trọng số session; 1-alpha cho content

    def rank(self, context_items, visitor_id=None, k=20):
        n = self.content_model.n_items
        ctx = [int(x) for x in context_items if 0 <= int(x) < n]
        banned = set(ctx)
        scores = {}
        agg = self.session_model._aggregate(ctx)
        if agg is not None and agg[1].size:
            m = float(agg[1].max())
            if m > 0:
                for i, v in zip(agg[0], agg[1]):
                    scores[int(i)] = self.alpha * (float(v) / m)
        pool, s = self.content_model._pool_scores(ctx)
        if pool is not None and s.size:
            mm = float(s.max())
            if mm > 0:
                for i, v in zip(pool, s):
                    scores[int(i)] = scores.get(int(i), 0.0) + (1.0 - self.alpha) * (float(v) / mm)
        if not scores:
            return rank_by_popularity(self.content_model.popularity_ranking, ctx, k)
        cand = sorted(
            ((i, v) for i, v in scores.items() if i not in banned),
            key=lambda x: (-x[1], x[0]),
        )
        return [i for i, _ in cand[:k]]
