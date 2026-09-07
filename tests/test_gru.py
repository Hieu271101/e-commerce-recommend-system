# -*- coding: utf-8 -*-
"""Unit test cho GRU4Rec (B8)."""
import numpy as np
import pandas as pd
import torch

from src.models.gru4rec import GRU4Rec, GRU4RecModel, build_sequences


def test_build_sequences():
    train = pd.DataFrame({"items": [[1, 2, 3], [4, 5], [6]]})
    item2idx = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}
    g2l = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}  # item 6 (idx 5) không thuộc train universe
    X, T, L = build_sequences(train, item2idx, g2l, max_seq=5)
    assert X.shape[1] == 5
    assert list(L) == [2, 1]  # session 3 item -> 2 cặp; session 2 item -> 1 cặp; session 1 item -> loại
    assert list(T[0, :2]) == [1, 2]  # target = item kế tiếp (idx local)
    assert T[0, 2] == -1
    assert T[1, 1] == -1
    assert X[0, 0] == 0 and X[0, 1] == 1


def test_forward_shape():
    m = GRU4Rec(n_items=7, emb_dim=8, hidden_dim=4)
    x = torch.tensor([[0, 1, 2], [3, 4, 0]])
    lengths = torch.tensor([3, 2])
    h = m(x, lengths)
    assert h.shape == (2, 3, 4)  # [B, Tmax, hidden]
    assert m.logits(h).shape == (2, 3, 7)


def test_model_rank_excludes_context():
    torch.manual_seed(0)
    m = GRU4Rec(n_items=5, emb_dim=8, hidden_dim=4)
    g2l = {g: g for g in range(5)}
    l2g = np.arange(5, dtype=np.int64)
    gm = GRU4RecModel(m, g2l, l2g, popularity_ranking=np.array([4, 3, 2, 1, 0]), device="cpu")
    r = gm.rank([0, 1], k=3)
    assert len(r) == 3
    assert 0 not in r and 1 not in r  # loại item context
    r2 = gm.rank([9, 8], k=2)  # context OOV -> fallback popularity
    assert r2 == [4, 3]


def test_checkpoint_roundtrip(tmp_path):
    m = GRU4Rec(n_items=10, emb_dim=8, hidden_dim=4)
    ckpt = {"epoch": 2, "model_state": m.state_dict(), "opt_state": {}, "args": {}, "n_items": 10}
    p = tmp_path / "ck.pt"
    torch.save(ckpt, p)
    m2 = GRU4Rec(n_items=10, emb_dim=8, hidden_dim=4)
    m2.load_state_dict(torch.load(p, weights_only=False)["model_state"])
    assert all(torch.equal(a, b) for a, b in zip(m.parameters(), m2.parameters()))
