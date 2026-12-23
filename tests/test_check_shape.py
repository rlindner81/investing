import argparse
from unittest.mock import patch

import numpy as np
import pytest

from investing import check_shape as cs


def test_mass_exact_self_match_is_zero():
    rng = np.random.default_rng(42)
    series = np.cumsum(rng.normal(0.0, 1.0, size=60)) + 100.0
    query = series[20:30]
    prof = cs.mass(query, series)
    assert len(prof) == 60 - 10 + 1
    assert prof[20] == pytest.approx(0.0, abs=1e-4)


def test_mass_shared_norm_matches_with_precomputed_close_stats():
    rng = np.random.default_rng(7)
    close = np.cumsum(rng.normal(0.0, 0.5, size=50)) + 50.0
    open_ = close + rng.normal(0.0, 0.2, size=50)
    q_close = close[10:20]
    q_open = open_[10:20]

    d_default = cs.mass_shared_norm(q_open, open_, q_close, close)
    stats = cs._sliding_mean_std(close, len(q_close))
    d_cached = cs.mass_shared_norm(q_open, open_, q_close, close, close_stats=stats)

    assert np.allclose(d_default, d_cached)
    assert d_cached[10] == pytest.approx(0.0, abs=1e-4)


def test_denormalize_reproduces_query_scale():
    src = np.array([10.0, 12.0, 14.0, 16.0])
    dst_mean, dst_std = 100.0, 5.0
    proj = cs.denormalize(src, src, dst_mean, dst_std)
    assert proj.mean() == pytest.approx(dst_mean)
    assert proj.std() == pytest.approx(dst_std)


def test_parse_stooq_member_skips_malformed_rows():
    text = (
        "TICKER,PER,DATE,TIME,OPEN,HIGH,LOW,CLOSE,VOL,OPENINT\n"
        "A.US,D,20260102,0,10,11,9,10.5,1000,0\n"
        "A.US,D,20260103,0,NOT_A_NUM,11,9,10.5,1000,0\n"
        "A.US,D,20260105,0,11,12,10,11.5,1200,0\n"
    )
    parsed = cs._parse_stooq_member(text)
    assert parsed is not None
    dates, open_, *_ = parsed
    assert list(dates) == ["2026-01-02", "2026-01-05"]
    assert list(open_) == [10.0, 11.0]


def test_json_npz_cache_round_trip(tmp_path):
    q = cs.Series(
        ticker="TEST",
        dates=np.array(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05"]),
        open=np.ones(5),
        high=np.ones(5) * 2.0,
        low=np.ones(5) * 0.5,
        close=np.linspace(1.0, 5.0, 5),
        volume=np.ones(5) * 100.0,
    )
    args = argparse.Namespace(**{k: 1 for k in cs._CACHE_KEY_ARGS})
    match = cs.Match(
        sort_key=-0.42,
        score=0.42,
        ticker="ABC",
        start_idx=3,
        end_date="2025-06-05",
        win_open=np.ones(5),
        win_high=np.ones(5) * 2.0,
        win_low=np.ones(5) * 0.5,
        win_close=np.linspace(1.0, 5.0, 5),
        win_volume=np.ones(5) * 100.0,
        fut_open=np.ones(2),
        fut_high=np.ones(2) * 1.5,
        fut_low=np.ones(2) * 0.8,
        fut_close=np.array([5.5, 6.0]),
        fut_volume=np.array([110.0, 120.0]),
        win_dates=np.array(["2025-06-01", "2025-06-02", "2025-06-03", "2025-06-04", "2025-06-05"]),
        fut_dates=np.array(["2025-06-06", "2025-06-09"]),
    )

    with patch.object(cs, "CACHE_DIR", tmp_path):
        cs.save_cached(q, args, [match], {"scanned": 42, "elapsed": 1.2, "budget_hit": False})
        loaded = cs.load_cached(q, args)

    assert loaded is not None
    results, stats = loaded
    assert stats["cached"] is True
    assert stats["scanned"] == 42
    assert len(results) == 1
    assert results[0].ticker == "ABC"
    assert results[0].score == pytest.approx(0.42)
    assert np.allclose(results[0].fut_close, [5.5, 6.0])
