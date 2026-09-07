# -*- coding: utf-8 -*-
"""B4 — Chia train/val/test theo thời gian + tạo cặp (context, target)."""
import pandas as pd

MS_PER_DAY = 86_400_000


def split_sessions(sess: pd.DataFrame, test_days: int, val_days: int):
    """Chia session theo thời gian bắt đầu (start_ts).

    Trả về (train, val, test, cutoffs).
    """
    t_max = int(sess["start_ts"].max())
    test_start = t_max - test_days * MS_PER_DAY
    val_start = test_start - val_days * MS_PER_DAY
    train = sess[sess["start_ts"] < val_start].copy()
    val = sess[(sess["start_ts"] >= val_start) & (sess["start_ts"] < test_start)].copy()
    test = sess[sess["start_ts"] >= test_start].copy()
    return train, val, test, {"val_start": val_start, "test_start": test_start}


def to_eval_pairs(sess: pd.DataFrame) -> pd.DataFrame:
    """Chuyển session-level sang cặp đánh giá next-item.

    context_items = các item phía trước; target_item = item cuối cùng.
    """
    rows = []
    for _, r in sess.iterrows():
        items = r["items"]
        if len(items) < 2:
            continue
        rows.append(
            {
                "session_id": int(r["session_id"]),
                "visitor_id": int(r["visitor_id"]),
                "context_items": items[:-1],
                "target_item": int(items[-1]),
                "target_event": r["events"][-1],
                "start_ts": int(r["start_ts"]),
            }
        )
    return pd.DataFrame(rows)
