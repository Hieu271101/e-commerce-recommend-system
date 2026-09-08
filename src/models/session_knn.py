# -*- coding: utf-8 -*-
"""B7 — Session Item-KNN: item đồng xuất hiện trong các session train (cosine)."""
import numpy as np
from scipy import sparse

from src.models.base import BaseModel, rank_by_popularity, top_k_by_scores


class SessionKNNModel(BaseModel):
    name = "Session-KNN"

    def __init__(self, tail=3, popularity_ranking=None):
        self.tail = tail  # số item cuối session dùng làm ngữ cảnh
        self.popularity_ranking = popularity_ranking
        self.S = None
        self.n_items = 0

    def fit(self, train_sessions, item2idx, n_items):
        """train_sessions: train.parquet (cột items là list item-id)."""
        self.n_items = n_items
        rows, cols = [], []
        for i, r in train_sessions.iterrows():
            idxs = [item2idx.get(int(x)) for x in r["items"]]
            idxs = sorted({x for x in idxs if x is not None})
            if len(idxs) < 2:
                continue
            rows.extend([i] * len(idxs))
            cols.extend(idxs)
        X = sparse.csr_matrix(
            (np.ones(len(rows), dtype=np.float32), (rows, cols)),
            shape=(len(train_sessions), n_items),
            dtype=np.float32,
        )
        norms = np.sqrt(np.asarray(X.multiply(X).sum(axis=0)).ravel())
        norms[norms == 0] = 1.0
        Xn = X @ sparse.diags(1.0 / norms)
        S = (Xn.T @ Xn).tocsr()
        S.setdiag(0.0)
        S.eliminate_zeros()
        self.S = S
        return self

    def _aggregate(self, context_items):
        """Tổng điểm đồng xuất hiện cho các item ứng viên (chưa loại trừ context)."""
        ctx = [int(x) for x in context_items[-self.tail:]]
        idxs, vals = [], []
        for j in ctx:
            if j < 0 or j >= self.n_items:
                continue
            row = self.S.getrow(j)
            if row.nnz == 0:
                continue
            idxs.append(row.indices)
            vals.append(row.data)
        if not idxs:
            return None
        all_idx = np.concatenate(idxs)
        all_val = np.concatenate(vals).astype(np.float32)
        uniq, inv = np.unique(all_idx, return_inverse=True)
        acc = np.zeros(len(uniq), dtype=np.float32)
        np.add.at(acc, inv, all_val)
        return uniq, acc

    def rank(self, context_items, visitor_id=None, k=20):
        ctx = [int(x) for x in context_items[-self.tail:]]
        agg = self._aggregate(ctx)
        if agg is None:
            return rank_by_popularity(self.popularity_ranking, ctx, k)
        uniq, acc = agg
        excluded = np.array(list(set(ctx)), dtype=uniq.dtype)
        mask = ~np.isin(uniq, excluded)
        idx, val = uniq[mask], acc[mask]
        if idx.size == 0:
            return rank_by_popularity(self.popularity_ranking, ctx, k)
        return top_k_by_scores(idx, val, k)
