"""Queries against the precomputed tables. Every function takes a cursor from kelmarsh.db.cursor().

Date ranges are dates, start and end inclusive, in UTC. Functions return pandas DataFrames.
"""
import datetime as dt

import pandas as pd

from kelmarsh.constants import TURBINES

MAX_DAYS = 400  # one year plus slack; every query is bounded


def check_turbines(turbines) -> list[int]:
    ids = [int(t) for t in turbines]
    bad = sorted(set(ids) - set(TURBINES))
    if bad or not ids:
        raise ValueError(f'Unknown or empty turbine selection: {bad or ids}')
    return ids


def bounds(start: dt.date, end: dt.date) -> dict:
    """Bound parameters for start <= day <= end, rejecting reversed or too-long ranges."""
    if end < start:
        raise ValueError(f'End date {end} is before start date {start}')
    if (end - start).days + 1 > MAX_DAYS:
        raise ValueError(f'Date range longer than {MAX_DAYS} days')
    return {
        'start': pd.Timestamp(start, tz='UTC').to_pydatetime(),
        'end': pd.Timestamp(end + dt.timedelta(days=1), tz='UTC').to_pydatetime(),
        'start_day': start,
        'end_day': end,
    }
