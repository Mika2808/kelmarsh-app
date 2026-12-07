"""Read-only access to kelmarsh.duckdb."""
import datetime as dt
import os
from pathlib import Path

import duckdb
import pandas as pd

from kelmarsh.release_data import ensure_database

DEFAULT_PATH = Path(__file__).resolve().parents[1] / 'kelmarsh.duckdb'

# Database state codes -> display labels (see metric_definition 'state').
STATE_LABELS = {
    'generating': 'Generating',
    'idle': 'Idle',
    'curtailed': 'Curtailed',
    'fault': 'Fault',
    'no_data': 'No data',
}


class DatabaseUnavailable(RuntimeError):
    """The database file cannot be opened or downloaded."""


def db_path() -> Path:
    override = os.environ.get('KELMARSH_DB')
    if override:
        return Path(override)
    try:
        return ensure_database(DEFAULT_PATH)
    except (RuntimeError, OSError) as exc:
        raise DatabaseUnavailable(str(exc)) from None


def connect(path: str | Path | None = None) -> duckdb.DuckDBPyConnection:
    """Open the database read-only with the session time zone set to UTC."""
    p = Path(path) if path else db_path()
    if not p.exists():
        raise DatabaseUnavailable(f'Database file not found: {p}. Set KELMARSH_DB to a local database.')
    with p.open('rb') as f:
        if f.read(40).startswith(b'version https://git-lfs'):
            raise DatabaseUnavailable(
                f'{p} is a Git LFS pointer, not the database. Provide a local database or use the release download.')
    con = duckdb.connect(str(p), read_only=True)
    con.execute("SET TimeZone='UTC'")
    return con


def cursor(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyConnection:
    """A cursor for one query or thread. Cursors do not inherit session settings, so set UTC again."""
    cur = con.cursor()
    cur.execute("SET TimeZone='UTC'")
    return cur


def available_years(con: duckdb.DuckDBPyConnection) -> list[int]:
    """Years with 10-minute data, newest first."""
    return [r[0] for r in con.execute('SELECT DISTINCT year(ts) FROM scada_10min ORDER BY 1 DESC').fetchall()]


# One row per turbine and 10 minutes (the state grid is complete; SCADA rows may be missing).
# Values that fail the pipeline's quality rules (scada_usable *_ok flags) are returned as NULL.
# Power and energy are converted to MW / MWh here for the current pages.
TEN_MINUTE_SQL = '''
SELECT
    st.ts                                                   AS timestamp,
    st.turbine_id                                           AS turbine,
    CASE WHEN s.wind_speed_ok THEN s.wind_speed_ms END      AS wind_ms,
    CASE WHEN s.wind_rose_ok THEN s.wind_direction_deg END  AS direction_deg,
    s.rotor_speed_rpm                                       AS rpm,
    CASE WHEN s.power_ok THEN s.power_kw / 1000 END         AS power_mw,
    st.state                                                AS state,
    CASE WHEN s.energy_ok THEN s.energy_export_kwh / 1000 END AS energy_mwh,
    CASE WHEN st.state <> 'no_data' THEN s.avail_time_system END AS avail
FROM turbine_state_10min st
LEFT JOIN scada_usable s USING (turbine_id, ts)
WHERE st.ts >= $start AND st.ts < $end
ORDER BY turbine, timestamp
'''


def load_ten_minute(con: duckdb.DuckDBPyConnection, start: dt.date, end: dt.date) -> pd.DataFrame:
    """10-minute rows for all turbines with start <= day < end (UTC).

    Columns: timestamp (UTC), turbine, wind_ms, direction_deg, rpm, power_mw, status, energy_mwh, avail (0..1).
    """
    params = {
        'start': pd.Timestamp(start, tz='UTC').to_pydatetime(),
        'end': pd.Timestamp(end, tz='UTC').to_pydatetime(),
    }
    df = con.execute(TEN_MINUTE_SQL, params).df()
    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
    df['turbine'] = df['turbine'].astype(int)
    df['status'] = df.pop('state').map(STATE_LABELS)
    return df


def load_year(con: duckdb.DuckDBPyConnection, year: int) -> pd.DataFrame:
    return load_ten_minute(con, dt.date(year, 1, 1), dt.date(year + 1, 1, 1))
