"""Turbine metadata (turbine table)."""
import pandas as pd


def turbines(con) -> pd.DataFrame:
    """Index: turbine_id. Columns: name, lat, lon, hub_height_m, rated_power_kw."""
    return con.execute('SELECT turbine_id, name, lat, lon, hub_height_m, rated_power_kw FROM turbine '
                       'ORDER BY turbine_id').df().set_index('turbine_id')
