# -*- coding: utf-8 -*-
"""B11.1 — Test API serving (FastAPI TestClient).

Checks:
  - endpoint trả 200 + đúng cấu trúc JSON
  - k hợp lệ (số item đúng k, loại trừ item đã có trong session)
  - session rỗng → fallback popular (xử lý cold-start)
  - item/user lạ → không crash
  - cache hoạt động (request lặp lại → HIT)
"""
import pytest
from fastapi.testclient import TestClient

from src.serving.main import app


@pytest.fixture(scope="module")
def client():
    # lifespan nạp registry 1 lần cho cả module
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def popular_ids(client):
    d = client.get("/api/v1/items/popular", params={"k": 4}).json()
    return [x["item_id"] for x in d["items"]]


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    d = r.json()
    assert d["status"] == "ok"
    assert "hybrid" in d["models_loaded"]
    assert "cache" in d


def test_items_popular(client):
    r = client.get("/api/v1/items/popular", params={"k": 5})
    assert r.status_code == 200
    d = r.json()
    assert d["count"] == 5
    assert len(d["items"]) == 5
    it = d["items"][0]
    for key in ("item_id", "category", "price", "available", "popularity_rank", "is_new"):
        assert key in it


def test_recommend_default_hybrid(client, popular_ids):
    ctx = [popular_ids[0]]
    r = client.post("/api/v1/recommend", json={"session_items": ctx, "k": 8})
    assert r.status_code == 200
    d = r.json()
    assert d["model"] == "hybrid"
    recs = d["recommendations"]
    assert len(recs) == 8
    assert popular_ids[0] not in [x["item_id"] for x in recs]
    assert d["cache"]["hit"] is False
    for key in ("item_id", "category", "parent_category", "price", "available",
                "popularity_rank", "is_new"):
        assert key in recs[0]


def test_recommend_k_validation(client):
    assert client.post("/api/v1/recommend", json={"k": 0}).status_code == 422
    assert client.post("/api/v1/recommend", json={"k": 51}).status_code == 422
    assert client.post("/api/v1/recommend", json={"model": "not-a-model"}).status_code == 422


def test_empty_session_falls_back_to_popular(client):
    k = 10
    r = client.post("/api/v1/recommend", json={"session_items": [], "model": "hybrid", "k": k})
    assert r.status_code == 200
    d = r.json()
    assert len(d["recommendations"]) == k
    pop = client.get("/api/v1/items/popular", params={"k": k}).json()["items"]
    got = [x["item_id"] for x in d["recommendations"]]
    want = [x["item_id"] for x in pop]
    assert got == want


def test_unknown_items_do_not_crash(client):
    r = client.post("/api/v1/recommend",
                    json={"session_items": [999999999, -5], "model": "session-knn"})
    assert r.status_code == 200
    assert len(r.json()["recommendations"]) == 12


def test_unknown_item_detail_404(client):
    assert client.get("/api/v1/items/999999999").status_code == 404


def test_item_detail(client, popular_ids):
    item_id = popular_ids[0]
    r = client.get(f"/api/v1/items/{item_id}")
    assert r.status_code == 200
    assert r.json()["item_id"] == item_id


def test_models_endpoint(client):
    r = client.get("/api/v1/models")
    assert r.status_code == 200
    d = r.json()
    assert d["default"] == "hybrid"
    names = [m["name"] for m in d["models"]]
    assert set(names) == {"hybrid", "session-knn", "content-knn", "popularity", "gru4rec"}
    assert d["hybrid_alpha"] == 0.5


def test_cache_hit_on_repeat_request(client, popular_ids):
    body = {"session_items": popular_ids[:2], "model": "hybrid", "k": 6}
    first = client.post("/api/v1/recommend", json=body).json()
    second = client.post("/api/v1/recommend", json=body).json()
    assert first["cache"]["hit"] is False
    assert second["cache"]["hit"] is True
    assert second["recommendations"] == first["recommendations"]
    stats = client.get("/api/v1/cache/stats").json()
    assert stats["hits"] >= 1


def test_session_knn_and_content_knn(client, popular_ids):
    for m in ("session-knn", "content-knn", "popularity"):
        r = client.post("/api/v1/recommend", json={"session_items": [popular_ids[0]], "model": m})
        assert r.status_code == 200
        assert r.json()["model"] == m


def test_gru4rec_lazy_load_and_rank(client, popular_ids):
    # lần gọi đầu nạp gru_best.pt (~193MB) — chậm nhưng chỉ 1 lần
    r = client.post("/api/v1/recommend",
                    json={"session_items": [popular_ids[0]], "model": "gru4rec", "k": 5})
    assert r.status_code == 200
    d = r.json()
    assert d["model"] == "gru4rec"
    assert len(d["recommendations"]) == 5
