"""Builds a small DuckDB with the same tables/view the app reads: 2024-01-01..02, 6 turbines.

Deliberate quirks: turbine 2 has a fault run, turbine 3 has missing SCADA rows (state no_data),
turbine 4 is curtailed for a while, turbine 5 has one row with a power quality flag.
"""
import duckdb
import numpy as np
import pandas as pd

START, DAYS = '2024-01-01', 2

# Same definition as the pipeline's view.
SCADA_USABLE = '''
CREATE VIEW scada_usable AS SELECT s.*,
    ((quality_flag & 36) = 0) AS energy_ok,
    ((quality_flag & 10) = 0) AS wind_speed_ok,
    (((quality_flag & 74) = 0) AND (wind_direction_deg IS NOT NULL)) AS wind_rose_ok,
    ((quality_flag & 17) = 0) AS power_ok,
    ((quality_flag & 27) = 0) AS power_curve_ok
FROM scada_10min AS s
'''


def frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    ts = pd.date_range(START, periods=DAYS * 144, freq='10min', tz='UTC')
    n = len(ts)
    rng = np.random.default_rng(0)
    scada, states = [], []
    for t in range(1, 7):
        wind = 3 + 6 * np.abs(np.sin(np.arange(n) / 40 + t)) + rng.normal(0, .3, n)
        power = np.clip((wind**3 - 27) / (12**3 - 27), 0, 1) * 2050
        avail = np.ones(n)
        state = np.where(power > 0, 'generating', 'idle').astype(object)
        flag = np.zeros(n, dtype=int)
        keep = np.ones(n, dtype=bool)
        if t == 2:
            power[50:80], avail[50:80], state[50:80] = 0, 0, 'fault'
        if t == 3:
            keep[100:110], state[100:110] = False, 'no_data'
        if t == 4:
            power[150:160] *= .5
            state[150:160] = 'curtailed'
        if t == 5:
            flag[200] = 1  # power out of range -> power_ok false
        scada.append(pd.DataFrame({
            'turbine_id': t, 'ts': ts, 'power_kw': power, 'energy_export_kwh': power / 6,
            'wind_speed_ms': wind, 'wind_direction_deg': (230 + 40 * np.sin(np.arange(n) / 30)) % 360,
            'rotor_speed_rpm': np.where(power > 0, 12.0, 0.0), 'avail_time_system': avail, 'quality_flag': flag,
        })[keep])
        states.append(pd.DataFrame({'turbine_id': t, 'ts': ts, 'state': state}))
    return pd.concat(scada, ignore_index=True), pd.concat(states, ignore_index=True)


def build(path) -> None:
    scada, states = frames()
    con = duckdb.connect(str(path))
    con.execute("SET TimeZone='UTC'")
    con.register('scada_df', scada)
    con.register('state_df', states)
    con.execute('''CREATE TABLE scada_10min AS SELECT turbine_id::SMALLINT AS turbine_id, ts::TIMESTAMPTZ AS ts,
        power_kw, energy_export_kwh, wind_speed_ms, wind_direction_deg, rotor_speed_rpm, avail_time_system,
        quality_flag::SMALLINT AS quality_flag FROM scada_df''')
    con.execute('''CREATE TABLE turbine_state_10min AS
        SELECT turbine_id::SMALLINT AS turbine_id, ts::TIMESTAMPTZ AS ts, state FROM state_df''')
    con.execute(SCADA_USABLE)
    con.close()
