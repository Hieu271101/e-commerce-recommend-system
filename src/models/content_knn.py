# -*- coding: utf-8 -*-
"""B9.5 — Content-KNN: gợi ý theo nội dung (danh mục + giá + trạng thái bán).

Dùng cho cold-start: item mới không có tương tác trong tập train vẫn được
gợi ý nếu tương đồng nội dung với item trong phiên hiện tại.

Điểm tương đồng giữa item j (ngữ cảnh) và item i (ứng viên):
  + 1.0  nếu cùng danh mục lá
  + 0.5  nếu cùng danh mục cha (khác lá)
  + 0.4 * exp(-|log10(giá_j) - log10(giá_i)| / 0.5)
  + 0.05 nếu cả hai đều đang bán (available = 1)
"""
import math

import numpy as np
import pandas as pd

from src.models.base import BaseModel, rank_by_popularity


class ContentKNNModel(BaseModel):
    name = "Content-KNN"

    def __init__(self, popularity_ranking=None, w_parent=0.5, w_price=0.4,
                 price_scale=0.5, w_avail=0.05):
        self.popularity_ranking = popularity_ranking
        self.w_parent = w_parent
        self.w_price = w_price
        self.price_scale = price_scale
        self.w_avail = w_avail
        self.n_items = 0
        self.leaf = None        # danh mục lá (int, -1 nếu không rõ)
        self.parent = None      # danh mục cha (int, -1 nếu không rõ)
        self.logprice = None    # log10(giá), NaN nếu không rõ
        self.avail = None       # 1 có bán, 0 hết, -1 không rõ
        self.leaf2items = {}
        self.parent2items = {}

    # ---------------------------------------------------------------- fit
    def fit(self, content_df, item2idx, category_tree, popularity_ranking=None):
        """content_df: (itemid, property, value) bản ghi mới nhất theo thời gian."""
        if popularity_ranking is not None:
            self.popularity_ranking = popularity_ranking
        if self.popularity_ranking is not None:
            self._pop_pos = {int(x): r for r, x in enumerate(self.popularity_ranking)}
        else:
            self._pop_pos = None
        self.n_items = len(item2idx)
        leaf = np.full(self.n_items, -1, dtype=np.int32)
        parent = np.full(self.n_items, -1, dtype=np.int32)
        logprice = np.full(self.n_items, np.nan, dtype=np.float32)
        avail = np.full(self.n_items, -1, dtype=np.int8)

        cat = content_df[content_df["property"] == "categoryid"]
        for it, v in zip(cat["itemid"], cat["value"]):
            i = item2idx.get(int(it))
            toks = str(v).split()
            if i is not None and toks:
                leaf[i] = int(toks[0])

        par_map = {
            int(c): int(p) if not pd.isna(p) else -1
            for c, p in zip(category_tree["categoryid"], category_tree["parentid"])
        }
        for i in range(self.n_items):
            if leaf[i] >= 0:
                parent[i] = par_map.get(leaf[i], -1)

        price = content_df[content_df["property"] == "888"]
        for it, v in zip(price["itemid"], price["value"]):
            i = item2idx.get(int(it))
            if i is None:
                continue
            vals = []
            for t in str(v).split():
                try:
                    vals.append(float(t))
                except ValueError:
                    continue
            if vals:
                p = float(np.median(vals))
                if p > 0:
                    logprice[i] = math.log10(p)

        av = content_df[content_df["property"] == "available"]
        for it, v in zip(av["itemid"], av["value"]):
            i = item2idx.get(int(it))
            if i is None:
                continue
            toks = str(v).split()
            if "1" in toks:
                avail[i] = 1
            elif "0" in toks:
                avail[i] = 0

        self.leaf, self.parent = leaf, parent
        self.logprice, self.avail = logprice, avail
        leaf_map, parent_map = {}, {}
        for i in range(self.n_items):
            if leaf[i] >= 0:
                leaf_map.setdefault(int(leaf[i]), []).append(i)
            if parent[i] >= 0:
                parent_map.setdefault(int(parent[i]), []).append(i)
        self.leaf2items = {k: np.array(v, dtype=np.int32) for k, v in leaf_map.items()}
        self.parent2items = {k: np.array(v, dtype=np.int32) for k, v in parent_map.items()}
        return self


    # ---------------------------------------------------------------- score
    def candidate_pool(self, context_items):
        """Nhóm ứng viên = hợp các nhóm danh mục cha của item ngữ cảnh."""
        groups = []
        for j in context_items:
            if j < 0 or j >= self.n_items:
                continue
            p = self.parent[j]
            if p >= 0 and p in self.parent2items:
                groups.append(self.parent2items[p])
            elif self.leaf[j] >= 0 and self.leaf[j] in self.leaf2items:
                groups.append(self.leaf2items[self.leaf[j]])
        if not groups:
            return None
        return np.unique(np.concatenate(groups)).astype(np.int32)

    def _pool_scores(self, context_items):
        """Trả (idx ứng viên, điểm nội dung) cho toàn bộ pool ứng viên."""
        ctx = [int(x) for x in context_items if 0 <= int(x) < self.n_items]
        pool = self.candidate_pool(ctx)
        if pool is None or pool.size == 0:
            return None, None
        scores = np.zeros(pool.size, dtype=np.float32)
        li = self.leaf[pool]
        pi = self.parent[pool]
        lpi = self.logprice[pool]
        for j in ctx:
            lj, pj, lp_j = self.leaf[j], self.parent[j], self.logprice[j]
            s = np.zeros(pool.size, dtype=np.float32)
            if lj >= 0:
                same_leaf = li == lj
                s[same_leaf] = 1.0
                if pj >= 0:
                    same_par = ~same_leaf & (pi == pj)
                    s[same_par] = self.w_parent
            if not math.isnan(lp_j):
                mask = ~np.isnan(lpi)
                s[mask] += self.w_price * np.exp(-np.abs(lp_j - lpi[mask]) / self.price_scale)
            if self.avail[j] == 1:
                s[self.avail[pool] == 1] += self.w_avail
            scores += s
        return pool, scores

    def rank(self, context_items, visitor_id=None, k=20):
        ctx = [int(x) for x in context_items if 0 <= int(x) < self.n_items]
        pool, scores = self._pool_scores(ctx)
        if pool is None:
            return rank_by_popularity(self.popularity_ranking, ctx, k)
        banned = set(ctx)
        pos = [m for m, i in enumerate(pool) if i not in banned]
        if not pos:
            return rank_by_popularity(self.popularity_ranking, ctx, k)
        pos = np.array(pos, dtype=np.int64)
        idx, val = pool[pos], scores[pos]
        if self._pop_pos is not None:
            pr = np.array([self._pop_pos.get(int(i), 10**9) for i in idx], dtype=np.int64)
        else:
            pr = np.full(idx.size, 10**9, dtype=np.int64)
        # sắp xếp: điểm giảm dần, rồi popularity, rồi itemid
        order = np.lexsort((idx, pr, -val))[:k]
        return [int(i) for i in idx[order]]
