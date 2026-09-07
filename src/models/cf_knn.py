# -*- coding: utf-8 -*-
"""B6 — CF-KNN (ItemKNN): cosine similarity giữa các item trên ma trận user–item có trọng số."""
import numpy as np
from scipy import sparse

from src.models.base import BaseModel, rank_by_popularity, top_k_by_scores


class CFKNNModel(BaseModel):
    name = "CF-KNN"

    def __init__(self, popularity_ranking=None):
        self.popularity_ranking = popularity_ranking
        self.X = None          # csr user x item (trọng số hành vi)
        self.S = None          # csr item x item (cosine, bỏ đường chéo)
        self.neigh_full = None
        self.sims_full = None
        self.neigh = None
        self.sims = None
        self.n_items = 0
        self._v2idx = {}

    def fit(self, cf_df, n_users, n_items, visitor2idx, max_neighbors=200):
        """cf_df: (visitor_idx, item_idx, weight) từ train. Xây ma trận + top-N lân cận."""
        self.n_items = n_items
        self._v2idx = visitor2idx
        rows = cf_df["visitor_idx"].to_numpy()
        cols = cf_df["item_idx"].to_numpy()
        vals = cf_df["weight"].to_numpy(dtype=np.float32)
        self.X = sparse.csr_matrix((vals, (rows, cols)), shape=(n_users, n_items), dtype=np.float32)
        norms = np.sqrt(np.asarray(self.X.multiply(self.X).sum(axis=0)).ravel())
        norms[norms == 0] = 1.0
        Xn = self.X @ sparse.diags(1.0 / norms)
        S = (Xn.T @ Xn).tocsr()
        S.setdiag(0.0)  # bỏ self-similarity khỏi lân cận
        S.eliminate_zeros()
        self.S = S
        self._build_neighbors_full(max_neighbors)
        return self

    def _build_neighbors_full(self, N):
        n = self.S.shape[0]
        neigh = np.full((n, N), -1, dtype=np.int32)
        sims = np.zeros((n, N), dtype=np.float32)
        for i in range(n):
            row = self.S.getrow(i)
            d, idx = row.data, row.indices
            if d.size == 0:
                continue
            m = min(N, d.size)
            order = np.argpartition(d, -m)[-m:]
            order = order[np.argsort(-d[order])]
            neigh[i, :m] = idx[order]
            sims[i, :m] = d[order]
        self.neigh_full = neigh
        self.sims_full = sims

    def set_neighbors(self, N):
        """Dùng top-N lân cận (N <= số cột đã tính)."""
        self.neigh = self.neigh_full[:, :N]
        self.sims = self.sims_full[:, :N]
        return self

    def _score_for(self, visitor_id, excluded):
        vid = self._v2idx.get(visitor_id)
        if vid is None:
            return None
        r = self.X.getrow(vid)
        if r.nnz == 0:
            return None
        prof_idx = r.indices
        prof_w = r.data
        acc = np.zeros(self.n_items, dtype=np.float32)
        for j, w in zip(prof_idx, prof_w):
            nb = self.neigh[j]
            sims = self.sims[j]
            valid = nb >= 0
            np.add.at(acc, nb[valid], sims[valid] * w)
        pos = np.nonzero(acc > 0)[0]
        if pos.size == 0:
            return None
        banned = excluded | set(int(x) for x in prof_idx)
        keep = [int(i) for i in pos if i not in banned]
        if not keep:
            return None
        idx = np.array(keep, dtype=np.int32)
        return idx, acc[idx]

    def rank(self, context_items, visitor_id=None, k=20):
        if self.neigh is None:
            self.set_neighbors(self.neigh_full.shape[1])
        excluded = set(int(x) for x in context_items)
        if visitor_id is None:
            return rank_by_popularity(self.popularity_ranking, excluded, k)
        res = self._score_for(visitor_id, excluded)
        if res is None:  # user lạ / không có lịch sử -> popularity
            return rank_by_popularity(self.popularity_ranking, excluded, k)
        idx, val = res
        return top_k_by_scores(idx, val, k)
