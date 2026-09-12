# -*- coding: utf-8 -*-
"""B10 — Benchmark serving nhanh: đo latency + cache hit/miss qua TestClient.

Sinh số liệu cho reports/serving_report.md (mục 3.3.4 target.md: cache,
3.4.3: kiểm thử). Chạy:  .venv/Scripts/python.exe scripts/benchmark_serving.py
"""
import random
import statistics
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")
from src.serving.main import app

random.seed(42)


def main():
    with TestClient(app) as c:
        pop = c.get("/api/v1/items/popular", params={"k": 30}).json()["items"]
        ids = [x["item_id"] for x in pop]

        # ---------------- đo recommend (model hybrid) — request MỚI
        lat_new, n = [], 30
        for _ in range(n):
            ctx = random.sample(ids, random.randint(1, 4))
            body = {"session_items": ctx, "model": "hybrid", "k": 12}
            t0 = time.perf_counter()
            c.post("/api/v1/recommend", json=body)
            lat_new.append(1000 * (time.perf_counter() - t0))

        # ---------------- lặp lại đúng các request trên → phải HIT cache
        hits = 0
        for _ in range(n):
            ctx = random.sample(ids, random.randint(1, 4))
            body = {"session_items": ctx, "model": "hybrid", "k": 12}
            c.post("/api/v1/recommend", json=body)
            if c.post("/api/v1/recommend", json=body).json()["cache"]["hit"]:
                hits += 1

        stats = c.get("/api/v1/cache/stats").json()
        print("== KẾT QUẢ BENCHMARK SERVING (hybrid, k=12) ==")
        print(f"latency request MỚI:  min={min(lat_new):.1f}ms  "
              f"median={statistics.median(lat_new):.1f}ms  max={max(lat_new):.1f}ms")
        print(f"request lặp lại được phục vụ bởi cache: {hits}/{n}")
        print(f"cache stats: {stats}")
        lat_pop = []
        for _ in range(5):
            t0 = time.perf_counter()
            c.get("/api/v1/items/popular", params={"k": 24})
            lat_pop.append(1000 * (time.perf_counter() - t0))
        print(f"latency /items/popular: {statistics.median(lat_pop):.1f}ms (median, n=5)")


if __name__ == "__main__":
    main()
