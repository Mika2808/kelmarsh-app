"""Read-only, hourly SCADA extraction for offline forecasting."""
import duckdb
import pandas as pd

TURBINES = range(1, 7)
TARGETS = {"wind_ms": "wind_n", "power_kw": "power_n"}
HOURLY_SQL = """
SELECT turbine_id, date_trunc('hour', ts) AS timestamp,
       count(*) AS samples,
       count(DISTINCT ts) AS distinct_samples,
       count(CASE WHEN wind_speed_ok AND isfinite(wind_speed_ms) THEN wind_speed_ms END) AS wind_n,
       avg(CASE WHEN wind_speed_ok AND isfinite(wind_speed_ms) THEN wind_speed_ms END) AS wind_ms,
       count(CASE WHEN power_ok AND isfinite(power_kw) THEN power_kw END) AS power_n,
       avg(CASE WHEN power_ok AND isfinite(power_kw) THEN power_kw END) AS power_kw
FROM scada_usable
WHERE ts >= ? AND ts < ?
GROUP BY 1, 2
ORDER BY 1, 2
"""


def inspect(con: duckdb.DuckDBPyConnection) -> dict:
    """Return observed schema and actual coverage, not README assumptions."""
    con.execute("SET TimeZone='UTC'")
    schema = con.execute("DESCRIBE scada_usable").df()
    coverage = con.execute("""
        SELECT turbine_id, min(ts) AS first_ts, max(ts) AS last_ts,
               count(*) AS rows, count(DISTINCT ts) AS distinct_ts
        FROM scada_10min GROUP BY 1 ORDER BY 1
    """).df()
    yearly = con.execute("""
        SELECT year(ts) AS year, turbine_id, count(*) AS rows
        FROM scada_10min GROUP BY 1, 2 ORDER BY 1, 2
    """).df()
    return {"schema": schema.to_dict("records"), "coverage": coverage.to_dict("records"),
            "yearly_rows": yearly.to_dict("records")}


def hourly(con: duckdb.DuckDBPyConnection, min_samples: int = 6) -> pd.DataFrame:
    """One UTC-naive hour-start row per turbine; incomplete values remain NaN.

    Counts record valid 10-minute observations separately for each signal.
    The original database is never modified.
    """
    if not 1 <= min_samples <= 6:
        raise ValueError("min_samples must be 1..6")
    con.execute("SET TimeZone='UTC'")
    first, last = con.execute("SELECT min(ts), max(ts) FROM scada_10min").fetchone()
    if first is None:
        raise ValueError("Empty SCADA table")
    start = pd.Timestamp(first).floor("h")
    end = pd.Timestamp(last).floor("h") + pd.Timedelta(hours=1)
    frame = con.execute(HOURLY_SQL, [start, end]).df()
    if set(frame.turbine_id) != set(TURBINES):
        raise ValueError("Expected historical measurements from all six turbines")
    if (frame.samples != frame.distinct_samples).any() or (frame.samples > 6).any():
        raise ValueError("Duplicate or excess samples in hourly SCADA")
    frame["timestamp"] = pd.to_datetime(frame.timestamp, utc=True).dt.tz_localize(None)
    frame["item_id"] = frame.pop("turbine_id").map(lambda x: f"K{x}")
    grid = pd.MultiIndex.from_product(
        [[f"K{x}" for x in TURBINES],
         pd.date_range(start.tz_localize(None), end.tz_localize(None), freq="h", inclusive="left")],
        names=["item_id", "timestamp"],
    )
    frame = frame.drop(columns="distinct_samples").set_index(["item_id", "timestamp"]).reindex(grid)
    for count in ["samples", *TARGETS.values()]:
        frame[count] = frame[count].fillna(0).astype("int16")
    for target, count in TARGETS.items():
        frame[target] = frame[target].where(frame[count] >= min_samples)
    return frame.reset_index()
