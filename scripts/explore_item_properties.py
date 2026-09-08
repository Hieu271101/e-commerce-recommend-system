# -*- coding: utf-8 -*-
"""B9.5 — Khảo sát item_properties (content) cho cold-start.

Đọc chunked 2 file item_properties (~900MB), chỉ giữ item trong mappings,
với mỗi (item, property) lấy bản ghi mới nhất theo timestamp.
Lưu data/processed/item_content_raw.parquet + in thống kê.
"""
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.config import DATA_PROCESSED, DATA_RAW

t0 = time.time()
with open(DATA_PROCESSED / "mappings.pkl", "rb") as f:
    mappings = pickle.load(f)
KEPT = set(mappings["item2idx"].keys())          # 71,632 item sau lọc
TRAIN_ITEMS = set(mappings["train_items"])       # 69,925 item train
COLD_ITEMS = KEPT - TRAIN_ITEMS
print(f"kept={len(KEPT):,} | train_items={len(TRAIN_ITEMS):,} | cold={len(COLD_ITEMS):,}")

# (itemid, property) -> (ts, value)
latest: dict = {}
rows_total = 0
rows_kept = 0
for part in ["item_properties_part1.csv", "item_properties_part2.csv"]:
    t1 = time.time()
    for chunk in pd.read_csv(
        DATA_RAW / part, chunksize=1_000_000,
        dtype={"itemid": "uint32", "property": "category", "value": "string"},
        usecols=["timestamp", "itemid", "property", "value"],
    ):
        rows_total += len(chunk)
        sub = chunk[chunk["itemid"].isin(KEPT)]
        if len(sub) == 0:
            continue
        rows_kept += len(sub)
        for ts, it, pr, vl in zip(
            sub["timestamp"].to_numpy(), sub["itemid"].to_numpy(),
            sub["property"].to_numpy(), sub["value"].to_numpy(),
        ):
            key = (int(it), pr)
            cur = latest.get(key)
            if cur is None or ts > cur[0]:
                # làm sạch: tách token, bỏ tiền tố 'n'
                toks = " ".join(
                    x.lstrip("n").strip() for x in str(vl).split() if x.strip()
                )
                latest[key] = (int(ts), toks)
    print(f"{part}: {time.time() - t1:.0f}s")

rows = [(it, pr, ts, vl) for (it, pr), (ts, vl) in latest.items()]
print(f"rows_total={rows_total:,} | rows_kept={rows_kept:,} | latest_pairs={len(rows):,}")

df = pd.DataFrame(rows, columns=["itemid", "property", "timestamp", "value"])
df = df.sort_values(["itemid", "property"]).reset_index(drop=True)
df.to_parquet(DATA_PROCESSED / "item_content_raw.parquet", index=False)
print(f"luu item_content_raw.parquet: {len(df):,} dong ({time.time() - t0:.0f}s)")

# ---------------- thống kê theo property
print()
print("| property | #items | #unique-token | ví dụ token phổ biến |")
print("|---|---|---|---|")
for pr, g in df.groupby("property", observed=True):
    tok = Counter()
    for v in g["value"]:
        tok.update(v.split())
    top = ", ".join(f"{k}({c})" for k, c in tok.most_common(5))
    cold_cov = len(set(g["itemid"]) & COLD_ITEMS)
    print(f"| {pr} | {g['itemid'].nunique():,} | {len(tok):,} | {top} | cold_items={cold_cov:,} |")

# mỗi item có bao nhiêu property
nprop = df.groupby("itemid")["property"].nunique()
print(f"\n#property/item: min={nprop.min()} median={nprop.median()} max={nprop.max()}")
cold_df = df[df["itemid"].isin(COLD_ITEMS)]
print(f"cold items có property: {cold_df['itemid'].nunique():,}/{len(COLD_ITEMS):,}")
print(f"cold items có 'categoryid': {cold_df[cold_df['property']=='categoryid']['itemid'].nunique():,}")
print(f"train items có 'categoryid': {df[(df['property']=='categoryid')]['itemid'].nunique():,}/{len(TRAIN_ITEMS):,}")
print(f"\nTONG {time.time() - t0:.0f}s")
