# -*- coding: utf-8 -*-
"""Unit test cho 3 mô hình baseline (B5–B7) và chỉ số đánh giá."""
import numpy as np
import pandas as pd
import pytest

from src.evaluation.metrics import mrr_at_k, recall_at_k
from src.models.cf_knn import CFKNNModel
from src.models.popularity import PopularityModel
from src.models.session_knn import SessionKNNModel


def test_recall_mrr():
    targets = [10, 20, 30]
    ranked = [[1, 10, 2], [5, 6, 7], [30, 40, 20]]
    assert recall_at_k(targets, ranked, 3) == pytest.approx(2 / 3)
    assert mrr_at_k(targets, ranked, 3) == pytest.approx((0.5 + 0.0 + 1.0) / 3)
    assert recall_at_k(targets, ranked, 1) == pytest.approx(1 / 3)
    assert mrr_at_k([10], [[10, 9, 8]], 2) == pytest.approx(1.0)


def test_popularity_ranking_and_rank():
    sess = pd.DataFrame(
        {
            "items": [[1, 2], [2, 3], [2, 1, 3]],
            "events": [["view", "view"], ["view", "transaction"], ["view", "addtocart", "view"]],
        }
    )
    item2idx = {1: 0, 2: 1, 3: 2}
    m = PopularityModel()
    m.fit(sess, item2idx, {1, 2, 3})
    # item1: 1+1+3=5, item2: 1+1+1=3, item3: 5+1=6 -> thứ tự idx 2, 0, 1
    assert list(m.ranking) == [2, 0, 1]
    assert m.rank([1], k=2) == [2, 0]  # bỏ item1 trong context


def test_cf_knn_rank_and_fallback():
    cf = pd.DataFrame(
        {
            "visitor_idx": [0, 0, 1, 1, 2],
            "item_idx": [0, 1, 1, 2, 2],
            "weight": [1, 5, 1, 5, 1],
        }
    )
    m = CFKNNModel(popularity_ranking=np.array([2, 0, 1], dtype=np.int32))
    m.fit(cf, n_users=4, n_items=3, visitor2idx={10: 0, 11: 1, 12: 2, 13: 3}, max_neighbors=3)
    m.set_neighbors(3)
    r = m.rank([], visitor_id=10, k=3)
    assert r, "user warm phải có gợi ý"
    assert 0 not in r and 1 not in r, "không gợi ý lại item đã tương tác"
    assert r[0] == 2, "item2 phải đứng đầu (sim gần nhất với profile)"
    # user lạ -> popularity fallback
    assert m.rank([], visitor_id=13, k=3) == [2, 0, 1]
    # context chứa item phổ biến -> bị loại khỏi kết quả
    r3 = m.rank([], visitor_id=13, k=3)
    assert 2 not in m.rank([2], visitor_id=13, k=3)


def test_session_knn_rank():
    train = pd.DataFrame({"items": [[1, 2, 3], [1, 4], [5, 6]]})
    item2idx = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}
    m = SessionKNNModel(tail=2, popularity_ranking=np.array([0, 1, 2, 3, 4, 5], dtype=np.int32))
    m.fit(train, item2idx, n_items=6)
    # context [idx1] = item2: item3 (idx2) cùng session 1 -> sim 1.0, đứng đầu
    r = m.rank([1], k=3)
    assert r[0] == 2, "item3 đồng xuất hiện trong session 1 phải đứng đầu"
    assert 1 not in r, "bỏ item trong context"
    # context rỗng / OOV -> fallback popularity
    assert m.rank([9, 8], k=2) == [0, 1]


def test_cf_knn_matrix_values():
    """Kiểm tra cosine similarity giữa item0 và item1 trong ví dụ đơn giản."""
    cf = pd.DataFrame(
        {
            "visitor_idx": [0, 0, 1],
            "item_idx": [0, 1, 1],
            "weight": [1, 1, 1],
        }
    )
    m = CFKNNModel()
    m.fit(cf, n_users=2, n_items=2, visitor2idx={}, max_neighbors=2)
    s = m.S.toarray()
    # user0: item0=1, item1=1; user1: item1=1 -> chuẩn hóa: item0 norm=1, item1 norm=sqrt2
    assert s[0, 1] == pytest.approx(1 / np.sqrt(2), abs=1e-6)
    assert s[1, 1] == 0.0  # đường chéo đã bỏ
