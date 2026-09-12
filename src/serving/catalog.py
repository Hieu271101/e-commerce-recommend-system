# -*- coding: utf-8 -*-
"""B10 — Item Catalog: metadata sản phẩm cho API/demo.

Metadata lấy từ ContentKNNModel đã fit (danh mục lá + cha, log giá, trạng
thái bán) — tránh đọc lại item_content_raw.parquet; bổ sung thứ hạng
popularity và cờ item mới (cold, chưa từng xuất hiện trong train).
"""
import numpy as np


class ItemCatalog:
    def __init__(self, mappings, pop_ranking, content):
        self.idx2item = mappings["idx2item"]       # list raw item-id theo idx
        self.item2idx = mappings["item2idx"]
        self.train_items = set(mappings["train_items"])
        self.n_items = len(self.idx2item)
        self.leaf = content.leaf                    # danh mục lá (-1 nếu không rõ)
        self.parent = content.parent                # danh mục cha (-1 nếu không rõ)
        self.logprice = content.logprice            # log10(giá), NaN nếu không rõ
        self.avail = content.avail                  # 1 có bán, 0 hết, -1 không rõ
        self.pop_ranking = pop_ranking              # np.array item-idx theo độ phổ biến
        self._pop_rank = {}
        for r, i in enumerate(pop_ranking):
            self._pop_rank[int(i)] = r + 1

    def payload(self, idx):
        raw = int(self.idx2item[idx])
        lp = self.logprice[idx]
        price = None
        if not np.isnan(lp):
            price = round(float(10 ** lp), 2)
        avail = int(self.avail[idx])
        return {
            "item_id": raw,
            "category": int(self.leaf[idx]) if self.leaf[idx] >= 0 else None,
            "parent_category": int(self.parent[idx]) if self.parent[idx] >= 0 else None,
            "price": price,
            "available": True if avail == 1 else (False if avail == 0 else None),
            "popularity_rank": self._pop_rank.get(int(idx)),
            "is_new": raw not in self.train_items,
        }

    def payloads(self, idxs):
        return [self.payload(int(i)) for i in idxs]

    def popular(self, k):
        return self.payloads(self.pop_ranking[:k])
