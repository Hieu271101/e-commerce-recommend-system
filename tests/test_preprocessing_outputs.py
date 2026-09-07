# -*- coding: utf-8 -*-
"""Kiểm tra các file đầu ra của pipeline tiền xử lý (B2–B4)."""
import pickle
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DP = ROOT / "data" / "processed"


@pytest.fixture(scope="module")
def processed_files():
    names = ["sessions", "sessions_filtered", "train", "val", "val_cold", "test", "test_cold", "cf_train"]
    return {n: DP / f"{n}.parquet" for n in names}


def test_all_files_exist(processed_files):
    for n, p in processed_files.items():
        assert p.exists(), f"thiếu file {p}"


def test_raw_sessions_schema(processed_files):
    s = pd.read_parquet(processed_files["sessions"])
    assert len(s) > 1_000_000
    cols = {"session_id", "visitor_id", "start_ts", "end_ts", "n_events", "items", "events", "has_tx"}
    assert cols <= set(s.columns)
    assert (s["n_events"] >= 1).all()


def test_filtered_sessions(processed_files):
    s = pd.read_parquet(processed_files["sessions_filtered"])
    raw = pd.read_parquet(processed_files["sessions"])
    assert (s["n_events"] >= 2).all()
    assert len(s) < len(raw)
    assert s["items"].map(len).equals(s["n_events"])


def test_train_sequences(processed_files):
    t = pd.read_parquet(processed_files["train"])
    assert (t["n_events"] >= 2).all()
    assert t["items"].map(len).equals(t["n_events"])


def test_eval_pairs(processed_files):
    for name in ["val", "val_cold", "test", "test_cold"]:
        df = pd.read_parquet(processed_files[name])
        cols = {"session_id", "visitor_id", "context_items", "target_item", "target_event", "start_ts"}
        assert cols <= set(df.columns), f"{name} thiếu cột"
        assert (df["context_items"].map(len) >= 1).all()


def test_no_overlap_regular_cold(processed_files):
    for pref in ["val", "test"]:
        reg = pd.read_parquet(processed_files[pref])
        cold = pd.read_parquet(processed_files[f"{pref}_cold"])
        assert len(set(reg["session_id"]) & set(cold["session_id"])) == 0


def test_train_test_time_order(processed_files):
    train = pd.read_parquet(processed_files["train"])
    test = pd.read_parquet(processed_files["test"])
    assert train["start_ts"].max() < test["start_ts"].min()


def test_mappings():
    with open(DP / "mappings.pkl", "rb") as f:
        m = pickle.load(f)
    assert len(m["item2idx"]) == len(m["idx2item"])
    assert len(m["visitor2idx"]) == len(m["idx2visitor"])
    assert len(m["train_items"]) <= len(m["idx2item"])
    assert m["item2idx"][m["idx2item"][0]] == 0


def test_cf_train(processed_files):
    cf = pd.read_parquet(processed_files["cf_train"])
    assert set(cf.columns) == {"visitor_idx", "item_idx", "weight"}
    assert cf["weight"].min() >= 1
    assert cf["weight"].max() <= 5
