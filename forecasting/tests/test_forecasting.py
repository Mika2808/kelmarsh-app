import numpy as np
import pandas as pd
import pytest

from forecasting.validate import baselines, scores, split
from kelmarsh.db import connect
from kelmarsh.forecast_data import hourly, inspect
from tests.fixture_db import build


def test_hourly_extraction(tmp_path):
    path = tmp_path / "source.duckdb"
    build(path)
    before = path.read_bytes()
    with connect(path) as con:
        audit = inspect(con)
        result = hourly(con)
        relaxed = hourly(con, min_samples=1)
    assert path.read_bytes() == before
    assert len(result) == 6 * 48
    assert len(audit["coverage"]) == 6
    assert result.timestamp.dt.tz is None
    assert result[["item_id", "timestamp"]].duplicated().sum() == 0
    flagged = result[(result.item_id == "K5") & (result.timestamp == pd.Timestamp("2024-01-02 09:00"))].iloc[0]
    assert flagged.power_n == 5
    assert np.isnan(flagged.power_kw)
    assert np.isfinite(flagged.wind_ms)
    assert relaxed.power_kw.notna().sum() > result.power_kw.notna().sum()
    assert result.query("item_id == 'K3'").wind_ms.isna().any()
    assert (result.query("item_id == 'K2'").power_kw == 0).any()


def sample():
    dates = pd.date_range("2023-12-01", periods=24 * 42, freq="h")
    return pd.concat([
        pd.DataFrame({"timestamp": dates, "item_id": f"K{i}", "wind_ms": np.arange(len(dates)) % 24 + i,
                      "power_kw": np.arange(len(dates)) % 24 * 50.0})
        for i in range(1, 7)
    ], ignore_index=True)


def test_no_future_leakage():
    frame = sample()
    history, actual = split(frame, "2024-01-01", 48, "wind_ms")
    predicted = baselines(history, actual, "wind_ms")
    modified = frame.copy()
    modified.loc[modified.timestamp >= "2024-01-01", "wind_ms"] = 9999
    h2, a2 = split(modified, "2024-01-01", 48, "wind_ms")
    pd.testing.assert_frame_equal(history, h2)
    pd.testing.assert_frame_equal(
        predicted.drop(columns="actual"), baselines(h2, a2, "wind_ms").drop(columns="actual")
    )
    assert scores(predicted, "weekly_naive")["mae"] == 0


def test_missing_actual_and_invalid_holdout():
    frame = sample()
    frame.loc[(frame.item_id == "K1") & (frame.timestamp == "2024-01-01"), "wind_ms"] = np.nan
    history, actual = split(frame, "2024-01-01", 48, "wind_ms")
    result = baselines(history, actual, "wind_ms")
    assert scores(result, "weekly_naive")["observed_hours"] == 287
    with pytest.raises(ValueError, match="Holdout"):
        split(frame, "2024-02-01", 48, "wind_ms")
