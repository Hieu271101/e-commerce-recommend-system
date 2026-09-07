# -*- coding: utf-8 -*-
"""B1 — Phân tích dữ liệu khám phá (EDA) trên dataset RetailRocket.

Đầu ra:
  - reports/eda_summary.md  : báo cáo số liệu (dùng cho mục 1.2, 3.1 của luận văn)
  - reports/figures/*.png   : biểu đồ

Cách chạy (từ thư mục gốc dự án):
  .venv\\Scripts\\python.exe scripts/eda.py
"""
import sys
import time
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.config import (EVENTS_CSV, FIGURES, ITEM_PROPERTIES_CSVS,
                              REPORTS, SESSION_GAP_MINUTES)

FIGURES.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

lines: list = []


def log(text: str = "") -> None:
    print(text)
    lines.append(text)


def savefig(fig, name: str) -> None:
    path = FIGURES / name
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
    log(f"  (đã lưu {name})")


t_start = time.time()
log("# BÁO CÁO PHÂN TÍCH DỮ LIỆU KHÁM PHÁ (EDA) — Dataset RetailRocket")

# ========================================================== 1. Đọc dữ liệu
log()
log("## 1. Tổng quan `events.csv`")
t = time.time()
events = pd.read_csv(
    EVENTS_CSV,
    dtype={
        "timestamp": "int64",
        "visitorid": "int64",
        "event": "category",
        "itemid": "int64",
        "transactionid": "float64",
    },
)
log(f"(Đọc dữ liệu mất {time.time() - t:.1f}s)")
n_events = len(events)
n_visitors = events["visitorid"].nunique()
n_items = events["itemid"].nunique()
n_transactions = int((events["event"] == "transaction").sum())
n_visitors_buy = int(events.loc[events["event"] == "transaction", "visitorid"].nunique())

log(f"- Tổng số event: {n_events:,}")
log(f"- Số visitor duy nhất: {n_visitors:,}")
log(f"- Số item duy nhất: {n_items:,}")
log(f"- Số transaction: {n_transactions:,} ({n_transactions / n_events:.2%} tổng event)")
log(f"- Số visitor có giao dịch: {n_visitors_buy:,} ({n_visitors_buy / n_visitors:.2%} số visitor)")

# ================================================== 2. Phân bố loại hành vi
log()
log("## 2. Phân bố loại hành vi")
vc = events["event"].value_counts()
log("| Hành vi | Số lượng | Tỷ lệ |")
log("|---|---|---|")
for ev, cnt in vc.items():
    log(f"| {ev} | {cnt:,} | {cnt / n_events:.2%} |")

fig, ax = plt.subplots(figsize=(7, 4.8))
colors = {"view": "#4C72B0", "addtocart": "#DD8452", "transaction": "#55A868"}
vc.plot.bar(ax=ax, color=[colors.get(i, "#999999") for i in vc.index])
ax.set_title("Phân bố loại hành vi (event type)")
ax.set_xlabel("")
ax.set_ylabel("Số lượng (thang log)")
ax.set_yscale("log")
for i, cnt in enumerate(vc.values):
    ax.text(i, cnt, f"{cnt:,}", ha="center", va="bottom", fontsize=9)
savefig(fig, "01_event_distribution.png")

# ======================================== 3. Thời gian & hoạt động theo ngày
log()
log("## 3. Khoảng thời gian dữ liệu")
events["dt"] = pd.to_datetime(events["timestamp"], unit="ms")
dt_min, dt_max = events["dt"].min(), events["dt"].max()
n_days = (dt_max - dt_min).days
log(f"- Từ **{dt_min}** đến **{dt_max}** (khoảng {n_days} ngày)")

per_day = events.groupby(pd.Grouper(key="dt", freq="1D")).size()
per_hour = events.groupby(events["dt"].dt.hour).size()
per_dow = events.groupby(events["dt"].dt.day_of_week).size()

fig, ax = plt.subplots(figsize=(10, 4))
per_day.plot(ax=ax, color="#4C72B0", lw=1)
ax.set_title("Số event theo ngày")
ax.set_xlabel("")
ax.set_ylabel("Số event")
savefig(fig, "02_events_per_day.png")

log("Số event theo giờ trong ngày:")
for h, c in per_hour.items():
    log(f"- Giờ {h}: {c:,}")
log("Số event theo thứ trong tuần (0 = Thứ Hai):")
for d, c in per_dow.items():
    log(f"- Thứ {d}: {c:,}")

# =============================================== 4. Item phổ biến nhất
log()
log("## 4. Top-20 item có nhiều tương tác nhất")
top_items = events["itemid"].value_counts().head(20)
fig, ax = plt.subplots(figsize=(8, 5))
top_items.sort_values().plot.barh(ax=ax, color="#4C72B0")
ax.set_title("Top-20 item có nhiều tương tác nhất")
ax.set_xlabel("Số tương tác")
savefig(fig, "03_top20_items.png")
for item, cnt in top_items.items():
    log(f"- item {item}: {cnt:,}")

# ========================================== 5. Phân bố tương tác mỗi visitor
log()
log("## 5. Phân bố số event mỗi visitor")
per_visitor = events.groupby("visitorid").size()
n_one_event_visitors = int((per_visitor == 1).sum())
log(f"- Visitor chỉ có 1 event: {n_one_event_visitors:,} ({n_one_event_visitors / n_visitors:.2%})")
desc = per_visitor.describe(percentiles=[.25, .5, .75, .9, .99])
log(
    f"- min={desc['min']:,.0f} | 25%={desc['25%']:,.0f} | median={desc['50%']:,.0f}"
    f" | 75%={desc['75%']:,.0f} | 90%={desc['90%']:,.0f} | 99%={desc['99%']:,.0f} | max={desc['max']:,.0f}"
)

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
axes[0].hist(per_visitor.values, bins=60, color="#4C72B0")
axes[0].set_yscale("log")
axes[0].set_title("Histogram số event mỗi visitor")
axes[0].set_xlabel("Số event")
axes[0].set_ylabel("Số visitor (log)")
sorted_pv = np.sort(per_visitor.values)[::-1]
axes[1].loglog(np.arange(1, len(sorted_pv) + 1), sorted_pv, color="#DD8452", lw=1.2)
axes[1].set_title("Long-tail: số event theo thứ hạng visitor")
axes[1].set_xlabel("Thứ hạng visitor (log)")
axes[1].set_ylabel("Số event (log)")
savefig(fig, "04_visitor_longtail.png")


# ============================================================ 6. Sparsity
log()
log("## 6. Độ thưa thớt (sparsity)")
sparsity = 1 - n_events / (n_visitors * n_items)
log(f"- Ma trận user–item: {n_visitors:,} × {n_items:,} = {n_visitors * n_items:,} ô")
log(f"- Sparsity = {sparsity:.6%} (độ dày đặc chỉ {n_events / (n_visitors * n_items):.6%})")
log(f"- Trung bình mỗi item có {n_events / n_items:.1f} tương tác, mỗi visitor có {n_events / n_visitors:.1f} tương tác")

# ============================================ 7. Session sơ bộ (ngắt 30 phút)
log()
log(f"## 7. Session sơ bộ (ngưỡng ngắt phiên {SESSION_GAP_MINUTES} phút)")
t = time.time()
tmp = events[["visitorid", "timestamp", "event"]].sort_values(
    ["visitorid", "timestamp"], kind="stable"
)
gap = tmp.groupby("visitorid")["timestamp"].diff()
new_session = gap.isna() | (gap > SESSION_GAP_MINUTES * 60_000)
tmp["session_id"] = new_session.cumsum()
tmp["is_tx"] = (tmp["event"] == "transaction").astype("int8")
sess_len = tmp.groupby("session_id").size()
n_sessions = len(sess_len)
n_single = int((sess_len == 1).sum())
tx_sessions = int(tmp.groupby("session_id")["is_tx"].max().sum())
log(f"- Số session: {n_sessions:,}")
log(
    f"- Độ dài session: min={sess_len.min()}, median={sess_len.median():.0f}, "
    f"mean={sess_len.mean():.2f}, 90%={sess_len.quantile(0.9):.0f}, max={sess_len.max()}"
)
log(f"- Session chỉ có 1 event: {n_single:,} ({n_single / n_sessions:.2%})")
log(f"- Session có transaction: {tx_sessions:,} ({tx_sessions / n_sessions:.2%})")
log(f"(thời gian tính: {time.time() - t:.1f}s)")

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(
    sess_len.values,
    bins=np.logspace(0, np.log10(max(sess_len.max(), 2)), 50),
    color="#4C72B0",
)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_title("Phân bố độ dài session (log-log)")
ax.set_xlabel("Độ dài session")
ax.set_ylabel("Số session")
savefig(fig, "05_session_length.png")

# ========================================= 8. Khảo sát item_properties
log()
log("## 8. Khảo sát `item_properties_part1/2.csv` (thuộc tính sản phẩm)")
try:
    keep_items = set(map(int, events["itemid"].unique()))
    prop_counter = Counter()
    covered_items = set()
    total_rows = 0
    for path in ITEM_PROPERTIES_CSVS:
        reader = pd.read_csv(
            path,
            usecols=["itemid", "property"],
            dtype={"itemid": "int64", "property": "str"},
            chunksize=1_000_000,
        )
        for chunk in reader:
            total_rows += len(chunk)
            sub = chunk[chunk["itemid"].isin(keep_items)]
            if len(sub):
                vc = sub["property"].value_counts()
                for k, v in vc.items():
                    prop_counter[k] += int(v)
                covered_items.update(map(int, sub["itemid"].unique()))
    log(f"- Tổng số dòng trong 2 file: {total_rows:,}")
    log(
        f"- Số item thuộc events.csv có property: {len(covered_items):,} / {n_items:,}"
        f" ({len(covered_items) / n_items:.2%})"
    )
    log(f"- Số property khác nhau: {len(prop_counter):,}")
    log("| Property | Số dòng |")
    log("|---|---|")
    for k, v in prop_counter.most_common(15):
        log(f"| {k} | {v:,} |")
except Exception as exc:  # noqa: BLE001
    log(f"(Lỗi khi đọc item_properties: {exc})")

# ===================================================== 9. Lưu báo cáo
log()
log("## 9. Kết luận sơ bộ")
log(
    f"- Dữ liệu {n_events:,} tương tác của {n_visitors:,} visitor "
    f"trên {n_items:,} item trong khoảng {n_days} ngày."
)
view_share = int((events["event"] == "view").sum()) / n_events
log(f"- View chiếm {view_share:.1%} — implicit feedback lệch mạnh về view.")
log(f"- Sparsity {sparsity:.4%} → cần lọc item ít tương tác và cơ chế fallback cho cold-start.")
log(
    f"- {n_single / n_sessions:.0%} session chỉ có 1 event → session ngắn, "
    "mất ngữ cảnh (đúng thách thức 1.2.3)."
)

(REPORTS / "eda_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
log()
log(f"✅ Đã lưu báo cáo: reports/eda_summary.md (tổng thời gian {time.time() - t_start:.0f}s)")
