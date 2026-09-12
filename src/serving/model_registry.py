# -*- coding: utf-8 -*-
"""B10 — Model Registry: nạp artifact một lần giữ trong RAM, chọn model theo tên.

Mô hình chính (demo + đề xuất luận văn): Hybrid = α·Session-KNN + (1−α)·Content-KNN,
α lấy từ content_results.json (tune trên val union). Hybrid được ráp từ 2 artifact
gốc (session_cooc.pkl + content_model.pkl) để không nhân bản dữ liệu.

GRU4Rec (gru_best.pt ~193MB) nạp lười ở lần gọi đầu để khởi động nhanh.
"""
import json
import pickle
import time

import numpy as np
import torch

from src.models.content_knn import ContentKNNModel
from src.models.gru4rec import GRU4Rec, GRU4RecModel
from src.models.hybrid import HybridModel
from src.models.popularity import PopularityModel
from src.models.session_knn import SessionKNNModel
from src.utils.config import (
    ARTIFACTS,
    DATA_PROCESSED,
    EVENT_WEIGHTS,
    GRU_DROPOUT,
    GRU_EMBEDDING_DIM,
    GRU_HIDDEN_DIM,
    GRU_N_LAYERS,
)

MODEL_NAMES = ["hybrid", "session-knn", "content-knn", "popularity", "gru4rec"]
MODEL_DESCRIPTIONS = {
    "hybrid": "Hybrid: α·Session-KNN + (1−α)·Content-KNN — mô hình đề xuất, xử lý cold-start",
    "session-knn": "Session Item-KNN (tail=1) — mạnh nhất trên tập warm",
    "content-knn": "Content-KNN — gợi ý theo danh mục + giá, phục vụ item mới",
    "popularity": "Popularity — baseline, item phổ biến theo trọng số hành vi",
    "gru4rec": "GRU4Rec — học chuỗi session bằng GRU (sampled softmax)",
}


class ModelRegistry:
    def __init__(self):
        self.load_times = {}
        t0 = time.time()

        with open(DATA_PROCESSED / "mappings.pkl", "rb") as f:
            mappings = pickle.load(f)
        self.mappings = mappings
        self.item2idx = mappings["item2idx"]
        self.n_items = len(mappings["idx2item"])
        self.train_items = set(mappings["train_items"])

        with open(ARTIFACTS / "popularity.pkl", "rb") as f:
            self.pop_ranking = pickle.load(f)["ranking"]

        pop = PopularityModel(EVENT_WEIGHTS)
        pop.ranking = self.pop_ranking
        self._models = {"popularity": pop}

        with open(ARTIFACTS / "session_cooc.pkl", "rb") as f:
            S = pickle.load(f)["S"]
        sk = SessionKNNModel(tail=1, popularity_ranking=self.pop_ranking)
        sk.S = S
        sk.n_items = self.n_items
        self._models["session-knn"] = sk

        with open(ARTIFACTS / "content_model.pkl", "rb") as f:
            content = pickle.load(f)
        self.content = content
        self._models["content-knn"] = content

        with open(ARTIFACTS / "content_results.json", encoding="utf-8") as f:
            results = json.load(f)
        self.hybrid_alpha = float(results["best_alpha"])
        self._models["hybrid"] = HybridModel(sk, content, alpha=self.hybrid_alpha)

        self._gru = None  # nạp lười khi có yêu cầu đầu tiên
        self.load_times["core"] = round(time.time() - t0, 1)

    # ------------------------------------------------------------ truy cập
    def get(self, name):
        if name not in MODEL_NAMES:
            raise KeyError(f"model '{name}' không tồn tại; chọn trong {MODEL_NAMES}")
        if name == "gru4rec":
            return self._get_gru()
        return self._models[name]

    def _get_gru(self):
        if self._gru is None:
            t0 = time.time()
            ckpt = torch.load(ARTIFACTS / "gru_best.pt", map_location="cpu", weights_only=False)
            net = GRU4Rec(ckpt["n_items"], GRU_EMBEDDING_DIM, GRU_HIDDEN_DIM,
                          GRU_N_LAYERS, GRU_DROPOUT)
            net.load_state_dict(ckpt["model_state"])
            net.eval()
            train_sorted = sorted(self.train_items)
            g2l = {self.item2idx[r]: i for i, r in enumerate(train_sorted)}
            l2g = np.array([self.item2idx[r] for r in train_sorted], dtype=np.int64)
            self._gru = GRU4RecModel(net, g2l, l2g, self.pop_ranking, "cpu")
            self.load_times["gru4rec"] = round(time.time() - t0, 1)
        return self._gru

    def loaded_models(self):
        out = list(self._models.keys())
        if self._gru is not None:
            out.append("gru4rec")
        return sorted(out)

    # ------------------------------------------------------------ gợi ý
    def recommend(self, name, session_items, visitor_id=None, k=20):
        """session_items: list raw item-id (hoặc string/int); trả list item-idx."""
        model = self.get(name)
        ctx = []
        for raw in session_items:
            try:
                i = int(raw)
            except (TypeError, ValueError):
                continue
            j = self.item2idx.get(i)
            if j is not None:
                ctx.append(j)
        return model.rank(ctx, visitor_id, k)
