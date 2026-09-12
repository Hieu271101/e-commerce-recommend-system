# -*- coding: utf-8 -*-
"""B10 — FastAPI serving cho hệ thống gợi ý (demo minh họa).

Chạy:  .venv/Scripts/python.exe -m uvicorn src.serving.main:app --port 8000
       hoặc  .venv/Scripts/python.exe src/serving/main.py

Endpoints:
  GET  /health                     — trạng thái dịch vụ
  GET  /api/v1/items/popular?k    — gợi ý trang chủ (popularity)
  GET  /api/v1/items/{item_id}    — thông tin sản phẩm
  POST /api/v1/recommend          — gợi ý theo session + model
  GET  /api/v1/models             — danh sách model trong registry
  GET  /api/v1/cache/stats        — số liệu cache (hit/miss)
"""
import logging
import pickle
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from src.serving.cache import RecommendCache
from src.serving.catalog import ItemCatalog
from src.serving.model_registry import (
    MODEL_DESCRIPTIONS,
    MODEL_NAMES,
    ModelRegistry,
)

logger = logging.getLogger("uvicorn.error")


class RecommendRequest(BaseModel):
    visitor_id: int | None = None
    session_items: list[int] = Field(default_factory=list, max_length=100)
    model: str = "hybrid"
    k: int = Field(default=12, ge=1, le=50)

    @field_validator("model")
    @classmethod
    def _check_model(cls, v):
        if v not in MODEL_NAMES:
            raise ValueError(f"model phải thuộc {MODEL_NAMES}")
        return v


@asynccontextmanager
async def lifespan(app):
    t0 = time.time()
    registry = ModelRegistry()
    catalog = ItemCatalog(registry.mappings, registry.pop_ranking, registry.content)
    app.state.registry = registry
    app.state.catalog = catalog
    app.state.cache = RecommendCache(maxsize=2048, ttl=300)
    app.state.start_time = t0
    logger.info(
        f"Registry nạp xong trong {registry.load_times['core']}s: "
        f"{', '.join(MODEL_NAMES)} (gru4rec nạp lười ở lần gọi đầu)"
    )
    yield
    logger.info("Shutdown: đóng serving")


app = FastAPI(
    title="RetailRocket Recommender API",
    description="Hệ thống gợi ý sản phẩm dựa trên hành vi người dùng (demo luận văn)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health(request: Request):
    reg = request.app.state.registry
    return {
        "status": "ok",
        "models_loaded": reg.loaded_models(),
        "cache": request.app.state.cache.stats(),
        "uptime_s": round(time.time() - request.app.state.start_time, 1),
    }


@app.get("/api/v1/items/popular")
def items_popular(request: Request, k: int = Query(24, ge=1, le=50)):
    catalog = request.app.state.catalog
    items = catalog.popular(k)
    return {"items": items, "count": len(items)}


@app.get("/api/v1/items/{item_id}")
def item_detail(item_id: int, request: Request):
    catalog = request.app.state.catalog
    idx = catalog.item2idx.get(item_id)
    if idx is None:
        raise HTTPException(status_code=404, detail=f"item {item_id} không tồn tại")
    return catalog.payload(idx)


@app.post("/api/v1/recommend")
def recommend(req: RecommendRequest, request: Request):
    reg = request.app.state.registry
    catalog = request.app.state.catalog
    cache = request.app.state.cache

    key = cache.make_key(req.model, req.session_items, req.visitor_id, req.k)
    cached = cache.get(key)
    if cached is not None:
        resp = dict(cached)
        resp["cache"] = {"hit": True, "key": key}
        return resp

    t0 = time.time()
    idxs = reg.recommend(req.model, req.session_items, req.visitor_id, req.k)
    payload = {
        "model": req.model,
        "request_id": uuid.uuid4().hex[:8],
        "session_items": req.session_items,
        "k": req.k,
        "recommendations": catalog.payloads(idxs),
        "latency_ms": round(1000 * (time.time() - t0), 1),
        "cache": {"hit": False, "key": key},
    }
    cache.set(key, payload)
    return payload


@app.get("/api/v1/models")
def list_models(request: Request):
    reg = request.app.state.registry
    return {
        "default": "hybrid",
        "hybrid_alpha": reg.hybrid_alpha,
        "models": [
            {
                "name": n,
                "loaded": n != "gru4rec" or n in reg.loaded_models(),
                "description": MODEL_DESCRIPTIONS[n],
            }
            for n in MODEL_NAMES
        ],
    }


@app.get("/api/v1/cache/stats")
def cache_stats(request: Request):
    return request.app.state.cache.stats()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.serving.main:app", host="0.0.0.0", port=8000, reload=False)
