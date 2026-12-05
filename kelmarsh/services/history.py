"""Year-by-year fleet metrics from scada_yearly, combined as in metric_definition."""
import pandas as pd

from kelmarsh.services import check_turbines

SQL = '''
SELECT year(period_start) AS year,
       sum(energy_kwh) / 1000                                              AS energy_mwh,
       100 * sum(energy_kwh) / sum(rated_kw * hours_in_period)              AS cf_pct,
       sum(wind_speed_mean_ms * wind_rows) / sum(wind_rows)                 AS mean_wind,
       sum(availability_pct * availability_rows) / sum(availability_rows)  AS availability_pct
FROM scada_yearly
WHERE list_contains($turbines, turbine_id)
GROUP BY 1 ORDER BY 1
'''


def yearly(con, turbines) -> pd.DataFrame:
    """One row per year. Columns: year, energy_mwh, cf_pct, mean_wind, availability_pct."""
    return con.execute(SQL, {'turbines': check_turbines(turbines)}).df()
