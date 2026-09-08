# -*- coding: utf-8 -*-
"""Test ContentKNNModel + HybridModel (B9.5)."""
import numpy as np
import pandas as pd
from scipy import sparse

from src.models.base import rank_by_popularity  # noqa: F401
from src.models.content_knn import ContentKNNModel
from src.models.hybrid import HybridModel
from src.models.session_knn import SessionKNNModel


def make_content():
    # 6 item: idx 0..5; danh mục lá 10 (0,1,2), 20 (3,4), 30 (5); parent 1 cho 10,20
    rows = []
    for it, cat, price, avail in [
        (100, "10", "100", "1"), (101, "10", "110", "1"),
        (102, "10", "200", "0"), (103, "20", "500", "1"),
        (104, "20", "550", "1"), (105, "30", "999", "1"),
    ]:
        rows.append((it, "categoryid", cat))
        rows.append((it, "888", price))
        rows.append((it, "available", avail))
    df = pd.DataFrame(rows, columns=["itemid", "property", "value"])
    item2idx = {100: 0, 101: 1, 102: 2, 103: 3, 104: 4, 105: 5}
    tree = pd.DataFrame({"categoryid": [10, 20, 30], "parentid": [1, 1, None]})
    return df, item2idx, tree


def test_fit_and_same_leaf_rank():
    df, item2idx, tree = make_content()
    m = ContentKNNModel().fit(df, item2idx, tree)
    assert m.leaf[0] == 10 and m.parent[0] == 1
    assert m.parent[5] == -1
    # ngữ cảnh item 0 (cat 10, giá 100): item 1 (giá 110) gần nhất
    r = m.rank([0], k=3)
    assert r[0] == 1
    # cùng parent (cat 20) cũng được gợi ý
    assert 3 in r or 4 in r


def test_cold_item_included():
    df, item2idx, tree = make_content()
    m = ContentKNNModel().fit(df, item2idx, tree)
    r = m.rank([3], k=5)          # ngữ cảnh thuộc danh mục 20
    assert 4 in r                 # cùng danh mục
    assert 0 in r or 1 in r       # cùng parent
    assert 5 not in r             # khác parent, khác danh mục


def test_empty_context_fallback():
    df, item2idx, tree = make_content()
    pop = np.array([5, 4, 3, 2, 1, 0], dtype=np.int64)
    m = ContentKNNModel(popularity_ranking=pop).fit(df, item2idx, tree)
    assert m.rank([]) == [5, 4, 3, 2, 1, 0]
    # item ngoài tập được bỏ qua
    assert m.rank([999]) == m.rank([])


def test_hybrid_combines():
    df, item2idx, tree = make_content()
    cont = ContentKNNModel().fit(df, item2idx, tree)
    sk = SessionKNNModel(tail=1)
    sk.n_items = 6
    S = sparse.lil_matrix((6, 6), dtype=np.float32)
    S[0, 2] = 5.0  # theo session, item 0 -> item 2 rất mạnh
    sk.S = S.tocsr()

    hy = HybridModel(sk, cont, alpha=0.9)
    r = hy.rank([0], k=3)
    assert r[0] == 2          # session áp đảo
    assert 1 in r             # content vẫn đưa item cùng danh mục vào

    hy2 = HybridModel(sk, cont, alpha=0.1)
    r2 = hy2.rank([0], k=3)
    assert r2[0] == 1         # content áp đảo khi alpha nhỏ
