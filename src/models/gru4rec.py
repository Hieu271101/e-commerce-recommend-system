# -*- coding: utf-8 -*-
"""B8 — GRU4Rec (Hidasi et al., 2016): GRU session-based + sampled softmax.

Kiến trúc: Embedding -> GRU -> Linear (softmax trên toàn bộ item train).
Huấn luyện bằng sampled softmax (lấy mẫu âm theo phân phối popularity^0.75).
"""
import numpy as np
import torch
import torch.nn as nn

from src.models.base import BaseModel, rank_by_popularity


def build_sequences(train_df, item2idx, global2local, max_seq=50):
    """Chuyển các session train thành cặp (chuỗi đầu vào, chuỗi target).

    Mỗi session [i1..in] sinh n-1 cặp: input [i1..it], target i_{t+1}.
    Trả về X [N, max_seq] int32 (pad=0), T [N, max_seq] int32 (pad=-1), L [N] int32.
    """
    X, T, L = [], [], []
    for items in train_df["items"]:
        ls = []
        for i in items:
            g = item2idx.get(int(i))
            if g is not None and g in global2local:
                ls.append(global2local[g])
        if len(ls) < 2:
            continue
        ls = ls[-max_seq:]
        x, t = ls[:-1], ls[1:]
        pad_x = max_seq - len(x)
        X.append(x + [0] * pad_x)
        T.append(t + [-1] * pad_x)
        L.append(len(x))
    return (
        np.array(X, dtype=np.int32),
        np.array(T, dtype=np.int32),
        np.array(L, dtype=np.int32),
    )


class GRU4Rec(nn.Module):
    """Mạng GRU dự đoán item kế tiếp.

    forward() trả về hidden state ở MỌI vị trí (đã unpack + dropout);
    logits() chiếu hidden sang điểm số item (tách riêng để huấn luyện chỉ
    tính linear trên các vị trí hợp lệ, tiết kiệm bộ nhớ).
    """

    def __init__(self, n_items, emb_dim=128, hidden_dim=100, n_layers=1, dropout=0.3):
        super().__init__()
        self.n_items = n_items
        self.emb = nn.Embedding(n_items, emb_dim)
        self.gru = nn.GRU(
            emb_dim,
            hidden_dim,
            num_layers=n_layers,
            batch_first=True,
            dropout=dropout if n_layers > 1 else 0.0,
        )
        self.drop = nn.Dropout(dropout)
        self.out = nn.Linear(hidden_dim, n_items)

    def forward(self, x, lengths):
        e = self.emb(x)
        packed = nn.utils.rnn.pack_padded_sequence(
            e, lengths.cpu(), batch_first=True, enforce_sorted=False
        )
        h, _ = self.gru(packed)
        h, _ = nn.utils.rnn.pad_packed_sequence(h, batch_first=True)  # [B, Tmax, H]
        return self.drop(h)

    def logits(self, h):
        return self.out(h)  # [*, n_items]


class GRU4RecModel(BaseModel):
    """Wrapper phục vụ đánh giá: rank() trả về item-idx toàn cục."""

    name = "GRU4Rec"

    def __init__(self, model, global2local, local2global, popularity_ranking=None, device="cpu"):
        self.model = model
        self._g2l = global2local
        self.local2global = local2global  # np.array idx toàn cục theo thứ tự local
        self.popularity_ranking = popularity_ranking
        self.device = device

    def rank(self, context_items, visitor_id=None, k=20):
        ctx = [int(x) for x in context_items]
        ls = [self._g2l.get(g) for g in ctx]
        ls = [x for x in ls if x is not None]
        if not ls:  # toàn bộ context OOV -> fallback popularity
            return rank_by_popularity(self.popularity_ranking, ctx, k)
        x = torch.tensor([ls], dtype=torch.long, device=self.device)
        with torch.no_grad():
            h = self.model(x, torch.tensor([len(ls)], dtype=torch.long))
            logits = self.model.logits(h[0, len(ls) - 1 : len(ls)])
        scores = logits[0].detach().cpu().numpy().astype(np.float64)
        for g in ctx:
            li = self._g2l.get(g)
            if li is not None:
                scores[li] = -np.inf
        ctx_set = set(ctx)
        top = np.argsort(-scores)[: k + len(ls)]
        out = []
        for li in top:
            g = int(self.local2global[li])
            if g in ctx_set:
                continue
            out.append(g)
            if len(out) >= k:
                break
        return out
