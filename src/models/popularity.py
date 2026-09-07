# -*- coding: utf-8 -*-
"""B5 — Popularity baseline: gợi ý item phổ biến nhất theo trọng số hành vi."""
import numpy as np
import pandas as pd

from src.models.base import BaseModel, rank_by_popularity


class PopularityModel(BaseModel):
    name = "Popularity"

    def __init__(self, event_weights=None):
        self.event_weights = event_weights or {"view": 1, "addtocart": 3, "transaction": 5}
        self.ranking = None  # np.ndarray item-idx giảm dần theo điểm

    def fit(self, train_sessions, item2idx, train_items):
        """train_sessions: session-level trong khoảng train (cột items, events là list)."""
        ex = train_sessions[["items", "events"]].explode(["items", "events"])
        w = ex["events"].map(self.event_weights).to_numpy(dtype=np.float64)
        scores = pd.Series(w, index=ex["items"].to_numpy()).groupby(level=0).sum()
        scores = scores[scores.index.isin(train_items)]
        idx = np.array([item2idx[int(i)] for i in scores.index], dtype=np.int32)
        order = np.argsort(-scores.to_numpy(), kind="stable")
        self.ranking = idx[order]
        return self

    def rank(self, context_items, visitor_id=None, k=20):
        return rank_by_popularity(self.ranking, context_items, k)
