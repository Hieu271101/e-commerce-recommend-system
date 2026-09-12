# -*- coding: utf-8 -*-
"""B10 — Cache LRU + TTL trong RAM (cachetools) cho kết quả gợi ý.

Demo dùng in-memory cache; luận văn mô tả thêm khả năng thay bằng Redis
trong môi trường production (mục 3.3.4 target.md).
"""
import threading

import cachetools


class RecommendCache:
    def __init__(self, maxsize=2048, ttl=300):
        self._cache = cachetools.TTLCache(maxsize=maxsize, ttl=ttl)
        self.maxsize = maxsize
        self.ttl = ttl
        self.hits = 0
        self.misses = 0
        self._lock = threading.Lock()

    @staticmethod
    def make_key(model, session_items, visitor_id, k):
        items = ",".join(str(int(i)) for i in session_items)
        return f"{model}|{visitor_id}|{k}|{items}"

    def get(self, key):
        with self._lock:
            try:
                v = self._cache[key]
                self.hits += 1
                return v
            except KeyError:
                self.misses += 1
                return None

    def set(self, key, value):
        with self._lock:
            self._cache[key] = value

    def stats(self):
        with self._lock:
            return {
                "hits": self.hits,
                "misses": self.misses,
                "size": len(self._cache),
                "maxsize": self.maxsize,
                "ttl_s": self.ttl,
            }
