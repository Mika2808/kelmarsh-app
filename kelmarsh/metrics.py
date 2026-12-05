"""Pure pandas calculations on 10-minute data from kelmarsh.db.load_ten_minute.

Columns: timestamp (UTC), turbine, wind_ms, direction_deg, rpm, power_mw, status, energy_mwh, avail (0..1).
Values failing the pipeline's quality rules are NaN. Formulas follow the database's metric_definition table.
"""
import datetime as dt

import numpy as np
import pandas as pd

from kelmarsh.constants import INTERVALS_PER_HOUR, NORMAL_STATES, RATED_MW, SEASONS


def fleet_summary(df: pd.DataFrame, hours: float) -> pd.DataFrame:
    """Per-turbine energy (MWh), mean wind (m/s), capacity factor and availability (%). Index: turbine id.

    hours: calendar hours in the selected period.
    """
    out = df.groupby('turbine').agg(
        energy_mwh=('energy_mwh', lambda s: s.sum(min_count=1)),
        mean_wind=('wind_ms', 'mean'),
        avail=('avail', 'mean'),
    )
    out['cf_pct'] = 100 * out.energy_mwh / (RATED_MW * hours)
    out['availability_pct'] = 100 * out.pop('avail')
    out['name'] = ['Kelmarsh ' + str(i) for i in out.index]
    return out


def fleet_kpis(df: pd.DataFrame, hours: float, n_turbines: int) -> dict[str, float]:
    """Fleet-wide energy (MWh), capacity factor (%), mean wind (m/s) and availability (%)."""
    energy = df.energy_mwh.sum(min_count=1)
    return {
        'energy_mwh': energy,
        'cf_pct': 100 * energy / (n_turbines * RATED_MW * hours),
        'mean_wind': df.wind_ms.mean(),
        'availability_pct': 100 * df.avail.mean(),
    }


def resample_energy(df: pd.DataFrame, freq: str) -> pd.Series:
    """Total energy (MWh) per period; periods with no data stay NaN, not zero."""
    return df.set_index('timestamp').energy_mwh.resample(freq).sum(min_count=1)


def calendar_matrix(daily: pd.Series) -> np.ndarray:
    """Daily values laid out as weekday (rows, Mon first) x week number (columns)."""
    idx = daily.index
    first = idx[0] - pd.Timedelta(days=idx[0].weekday())
    weeks = ((idx - first).days // 7).astype(int)
    z = np.full((7, int(max(weeks)) + 1), np.nan)
    z[idx.day_of_week, weeks] = daily.to_numpy()
    return z


def monthly_turbine_energy(df: pd.DataFrame) -> pd.DataFrame:
    """Energy (MWh), rows = turbine, columns = month number."""
    return df.assign(month=df.timestamp.dt.month).pivot_table(
        index='turbine', columns='month', values='energy_mwh', aggfunc=lambda x: x.sum(min_count=1),
    )


def event_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Count of contiguous runs and total hours per non-normal status."""
    d = df.sort_values(['turbine', 'timestamp'])
    new = d.status.ne(d.status.shift()) | d.turbine.ne(d.turbine.shift())
    e = (
        d.assign(event=new)
        .groupby('status')
        .agg(count=('event', 'sum'), intervals=('event', 'size'))
        .drop(index=NORMAL_STATES, errors='ignore')
    )
    e['hours'] = e.intervals / INTERVALS_PER_HOUR
    return e[['count', 'hours']]


def wind_rose(df: pd.DataFrame) -> pd.DataFrame:
    """Share of records (%) per 22.5 degree sector and speed band. Columns: sector, speed, count, pct."""
    w = df.dropna(subset=['direction_deg', 'wind_ms']).copy()
    w['sector'] = ((w.direction_deg + 11.25) // 22.5 * 22.5) % 360
    w['speed'] = pd.cut(w.wind_ms, [-np.inf, 4, 8, np.inf], labels=['0–4 m/s', '4–8 m/s', '>8 m/s'])
    g = w.groupby(['sector', 'speed'], observed=True).size().reset_index(name='count')
    g['pct'] = 100 * g['count'] / max(1, len(w))
    return g


METRICS = {
    'energy_mwh': ('Net energy', 'MWh'),
    'cf_pct': ('Capacity factor', '%'),
    'mean_wind': ('Mean wind speed', 'm/s'),
    'availability_pct': ('Availability', '%'),
}


def period_metrics(df: pd.DataFrame, freq: str, n_turbines: int) -> pd.DataFrame:
    """Fleet metrics per calendar period ('D', 'MS', 'YS'). Index: period start. Columns as in METRICS.

    Capacity factor uses the hours of the selected intervals in each period (the state grid is complete).
    """
    g = df.set_index('timestamp').groupby(pd.Grouper(freq=freq))
    out = g.agg(
        energy_mwh=('energy_mwh', lambda s: s.sum(min_count=1)),
        mean_wind=('wind_ms', 'mean'),
        avail=('avail', 'mean'),
        intervals=('turbine', 'size'),
    )
    hours = out.pop('intervals') / INTERVALS_PER_HOUR / max(1, n_turbines)
    out['cf_pct'] = 100 * out.energy_mwh / (n_turbines * RATED_MW * hours.replace(0, np.nan))
    out['availability_pct'] = 100 * out.pop('avail')
    return out[list(METRICS)]


def turbine_month_matrix(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Rows = turbine, columns = month number, values = metric for that turbine and month."""
    d = df.assign(month=df.timestamp.dt.month)
    g = d.groupby(['turbine', 'month'])
    if metric == 'energy_mwh':
        s = g.energy_mwh.sum(min_count=1)
    elif metric == 'mean_wind':
        s = g.wind_ms.mean()
    elif metric == 'availability_pct':
        s = 100 * g.avail.mean()
    elif metric == 'cf_pct':
        s = 100 * g.energy_mwh.sum(min_count=1) / (RATED_MW * g.size() / INTERVALS_PER_HOUR)
    else:
        raise ValueError(f'Unknown metric {metric}')
    return s.unstack('month')


def power_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Per-turbine 10-minute power (MW): min, q1, median, q3, max. Index: turbine."""
    q = df.groupby('turbine').power_mw.quantile([0, .25, .5, .75, 1]).unstack()
    q.columns = ['min', 'q1', 'median', 'q3', 'max']
    return q


def state_runs(day: pd.DataFrame) -> pd.DataFrame:
    """Contiguous runs of the same status per turbine within one day.

    Columns: turbine, status, start (interval index 0..143), length (intervals).
    """
    d = day.sort_values(['turbine', 'timestamp']).copy()
    d['idx'] = ((d.timestamp - d.timestamp.dt.normalize()).dt.total_seconds() // 600).astype(int)
    new = d.status.ne(d.status.shift()) | d.turbine.ne(d.turbine.shift()) | d.idx.diff().ne(1)
    d['run'] = new.cumsum()
    return (d.groupby('run').agg(turbine=('turbine', 'first'), status=('status', 'first'),
                                 start=('idx', 'first'), length=('idx', 'size'))
            .reset_index(drop=True))


def busiest_day(df: pd.DataFrame, start: dt.date, end: dt.date) -> dt.date:
    """Day in [start, end] with the most curtailed or fault intervals (start if there are none)."""
    day = df.timestamp.dt.date
    d = df[(day >= start) & (day <= end)]
    counts = d.status.isin(['Curtailed', 'Fault']).groupby(day[d.index]).sum()
    return counts.idxmax() if len(counts) and counts.max() > 0 else start


def change(current: float, previous: float, kind: str) -> float:
    """Year-on-year change: percent for 'pct', difference for 'diff'. NaN if not comparable."""
    if previous is None or current is None or np.isnan(previous) or np.isnan(current):
        return float('nan')
    if kind == 'pct':
        return 100 * (current - previous) / previous if previous else float('nan')
    return current - previous


def season_means(df: pd.DataFrame) -> dict[str, float]:
    """Mean wind speed per meteorological season (months of the same calendar year)."""
    return {s: df.loc[df.timestamp.dt.month.isin(m), 'wind_ms'].mean() for s, m in SEASONS.items()}
