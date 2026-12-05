"""Pure pandas calculations on 10-minute data from kelmarsh.db.load_ten_minute.

Columns: timestamp (UTC), turbine, wind_ms, direction_deg, rpm, power_mw, status, energy_mwh, avail (0..1).
Values failing the pipeline's quality rules are NaN. Formulas follow the database's metric_definition table.
"""
import numpy as np
import pandas as pd

from kelmarsh.constants import INTERVALS_PER_HOUR, NORMAL_STATES, RATED_MW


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
