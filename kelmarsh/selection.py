"""The global filter selection and how it is applied to 10-minute data."""
import datetime as dt
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Selection:
    year: int
    turbines: tuple[int, ...]
    start: dt.date
    end: dt.date  # inclusive

    @property
    def start_ts(self) -> pd.Timestamp:
        return pd.Timestamp(self.start, tz='UTC')

    @property
    def end_ts(self) -> pd.Timestamp:
        """Exclusive upper bound: midnight after the end date."""
        return pd.Timestamp(self.end + dt.timedelta(days=1), tz='UTC')

    @property
    def hours(self) -> float:
        """Calendar hours in the selected period (used by capacity factor)."""
        return ((self.end - self.start).days + 1) * 24.0


def apply(df: pd.DataFrame, sel: Selection) -> pd.DataFrame:
    mask = df.turbine.isin(sel.turbines) & (df.timestamp >= sel.start_ts) & (df.timestamp < sel.end_ts)
    return df.loc[mask].copy()


def one_day(df: pd.DataFrame, day: dt.date) -> pd.DataFrame:
    start = pd.Timestamp(day, tz='UTC')
    return df[(df.timestamp >= start) & (df.timestamp < start + pd.Timedelta(days=1))]
