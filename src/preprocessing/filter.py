# -*- coding: utf-8 -*-
"""B3 — Lọc dữ liệu: session ngắn, item ít tương tác, (tùy chọn) visitor."""
import pandas as pd

from src.preprocessing.build_sessions import aggregate


def filter_events(
    df: pd.DataFrame,
    support: pd.Series,
    min_support: int,
    min_len: int = 2,
    min_visitor: int = 0,
) -> pd.DataFrame:
    """Lọc event-level df (có session_id).

    Tham số:
      support: Series itemid -> tổng số tương tác toàn cục (tính từ dữ liệu gốc)
      min_support: item có ít hơn ngưỡng này sẽ bị loại
      min_len: loại session có ít hơn ngưỡng này event
      min_visitor: loại visitor có ít hơn ngưỡng này tương tác (0 = không lọc)
    """
    df = df[df["itemid"].map(support) >= min_support].reset_index(drop=True)
    if min_len > 1:
        size = df.groupby("session_id").size()
        keep_sess = size.index[size >= min_len]
        df = df[df["session_id"].isin(keep_sess)].reset_index(drop=True)
    if min_visitor > 0:
        vc = df.groupby("visitorid").size()
        keep_v = vc.index[vc >= min_visitor]
        df = df[df["visitorid"].isin(keep_v)].reset_index(drop=True)
    return df


def aggregate_sessions(df: pd.DataFrame) -> pd.DataFrame:
    """Gộp event-level đã lọc về session-level."""
    return aggregate(df)
