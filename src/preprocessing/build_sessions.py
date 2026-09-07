# -*- coding: utf-8 -*-
"""B2 — Xây dựng session từ events.csv (ngắt phiên theo khoảng thời gian)."""
import pandas as pd


def assign_session_ids(df: pd.DataFrame, gap_minutes: int) -> pd.Series:
    """Gán session_id cho các event đã sắp theo (visitorid, timestamp).

    Ngắt phiên khi 2 event liên tiếp của cùng visitor cách nhau > gap_minutes.
    """
    gap = df.groupby("visitorid")["timestamp"].diff()
    new_session = gap.isna() | (gap > gap_minutes * 60_000)
    return new_session.cumsum()


def build_sessions(events: pd.DataFrame, gap_minutes: int):
    """Trả về (event-level df có session_id, session-level df).

    event-level: đã bỏ item trùng LIÊN TIẾP trong cùng session
    (vd: view item X 2 lần liên tiếp chỉ giữ 1) — chuẩn cho session-based rec.
    """
    df = events.sort_values(["visitorid", "timestamp"], kind="stable").reset_index(drop=True)
    df["session_id"] = assign_session_ids(df, gap_minutes)
    keep = (df["session_id"] != df["session_id"].shift(1)) | (df["itemid"] != df["itemid"].shift(1))
    df = df[keep].reset_index(drop=True)
    return df, aggregate(df)


def aggregate(df: pd.DataFrame) -> pd.DataFrame:
    """Gộp event-level (có session_id) về session-level."""
    df = df.copy()
    # Ép sang object để agg(list) không bị cast ngược về dtype gốc (pandas 3)
    df["itemid"] = df["itemid"].astype(object)
    df["event"] = df["event"].astype(object)
    g = df.groupby("session_id")
    sess = pd.DataFrame(
        {
            "visitor_id": g["visitorid"].first(),
            "start_ts": g["timestamp"].min(),
            "end_ts": g["timestamp"].max(),
            "n_events": g["timestamp"].size(),
            "items": g["itemid"].agg(list),
            "events": g["event"].agg(list),
            "has_tx": g["event"].agg(lambda s: int((s == "transaction").any())),
        }
    ).reset_index()
    sess["visitor_id"] = sess["visitor_id"].astype("int64")
    return sess
