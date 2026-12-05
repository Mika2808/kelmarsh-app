"""Wind resource and turbine response from the precomputed wind tables."""
import pandas as pd

from kelmarsh.constants import RATED_MW
from kelmarsh.services import bounds, check_turbines

SPEED_CLASSES = ['0-4', '4-8', '8+']

ROSE_SQL = '''
SELECT c.sector, c.name, c.center_deg, w.speed_class, sum(w.n) AS n
FROM wind_rose_daily w JOIN compass_sector c USING (sector)
WHERE w.day BETWEEN $start_day AND $end_day AND list_contains($turbines, w.turbine_id)
  AND list_contains($months, month(w.day))
GROUP BY ALL ORDER BY c.sector
'''

HIST_SQL = '''
SELECT bin_from_ms, sum(n) AS n
FROM wind_speed_hist_daily
WHERE day BETWEEN $start_day AND $end_day AND list_contains($turbines, turbine_id)
  AND list_contains($months, month(day))
GROUP BY 1 ORDER BY 1
'''

CURVE_SQL = '''
SELECT wind_speed_ms, power_kw / 1000 AS power_mw
FROM power_curve_sample
WHERE ts >= $start AND ts < $end AND list_contains($turbines, turbine_id)
  AND list_contains($months, month(ts))
ORDER BY hash(turbine_id, ts)
LIMIT $limit
'''


def _params(turbines, start, end, months):
    p = bounds(start, end)
    return {'start_day': p['start_day'], 'end_day': p['end_day'], 'turbines': check_turbines(turbines),
            'months': list(months or range(1, 13))}, p


def rose(con, turbines, start, end, months=None) -> pd.DataFrame:
    """Share of records (%) per direction sector and speed class.

    Columns: sector, name, center_deg, speed_class, n, pct.
    """
    params, _ = _params(turbines, start, end, months)
    df = con.execute(ROSE_SQL, params).df()
    df['pct'] = 100 * df.n / df.n.sum() if len(df) else []
    return df


def speed_histogram(con, turbines, start, end, months=None) -> pd.DataFrame:
    """Share of records (%) per 1 m/s bin. Columns: bin_from_ms, n, pct."""
    params, _ = _params(turbines, start, end, months)
    df = con.execute(HIST_SQL, params).df()
    df['pct'] = 100 * df.n / df.n.sum() if len(df) else []
    return df


def power_curve(con, turbines, start, end, months=None, limit: int = 4000) -> pd.DataFrame:
    """Deterministic sample of power_curve_sample. Columns: wind_speed_ms, power_mw."""
    params, p = _params(turbines, start, end, months)
    params.pop('start_day'), params.pop('end_day')
    df = con.execute(CURVE_SQL, {**params, 'start': p['start'], 'end': p['end'], 'limit': limit}).df()
    return df[df.power_mw.between(-0.1, RATED_MW * 1.2)]
