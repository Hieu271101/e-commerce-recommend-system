# -*- coding: utf-8 -*-
"""Lớp cơ sở cho các mô hình gợi ý + hàm tiện ích xếp hạng."""
import numpy as np


class BaseModel:
    """Giao diện chung: fit() để huấn luyện, rank() để xếp hạng item."""

    name = "base"

    def fit(self, *args, **kwargs):
        raise NotImplementedError

    def rank(self, context_items, visitor_id=None, k=20):
        """Trả về danh sách k item-idx xếp hạng giảm dần."""
        raise NotImplementedError


def rank_by_popularity(ranking, excluded, k):
    """Xếp hạng theo popularity toàn cục, bỏ qua các item trong excluded."""
    excluded = set(int(x) for x in excluded)
    out = []
    for x in ranking:
        xi = int(x)
        if xi in excluded:
            continue
        out.append(xi)
        if len(out) >= k:
            break
    return out


def top_k_by_scores(idx, val, k):
    """Lấy top-k phần tử trong idx theo val giảm dần (idx, val là np.array)."""
    k = min(k, len(idx))
    order = np.argpartition(val, -k)[-k:]
    s = np.argsort(-val[order])
    return [int(i) for i in idx[order][s]]
