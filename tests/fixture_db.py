"""Builds a small DuckDB with the same tables/view the app reads: 2024-01-01..02, 6 turbines.

Deliberate quirks: turbine 2 has a fault run, turbine 3 has missing SCADA rows (state no_data),
turbine 4 is curtailed for a while, turbine 5 has one row with a power quality flag.
The precomputed tables (wind rose, histogram, yearly, quality, events) are derived from the same
10-minute rows in SQL, simplified from the pipeline's definitions; turbine_event holds a few hand-made events.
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


# Approximate real positions (the map projects them); rated power as in the pipeline's turbine table.
TURBINE = '''
CREATE TABLE turbine AS SELECT * FROM (VALUES
    (1::SMALLINT, 'Kelmarsh 1', 2050, 78.5, 52.4005, -0.9475), (2, 'Kelmarsh 2', 2050, 78.5, 52.4031, -0.9469),
    (3, 'Kelmarsh 3', 2050, 68.5, 52.4038, -0.9442), (4, 'Kelmarsh 4', 2050, 78.5, 52.3982, -0.9431),
    (5, 'Kelmarsh 5', 2050, 78.5, 52.4023, -0.9405), (6, 'Kelmarsh 6', 2050, 78.5, 52.4001, -0.9378)
) t(turbine_id, name, rated_power_kw, hub_height_m, lat, lon)
'''

DERIVED = [
    TURBINE,
    '''CREATE TABLE compass_sector AS
       SELECT i::SMALLINT AS sector, ['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW',
              'NNW'][i + 1] AS name, i * 22.5 AS center_deg FROM range(16) r(i)''',
    '''CREATE TABLE wind_rose_daily AS
       SELECT turbine_id, ts::DATE AS day, (floor(((wind_direction_deg + 11.25) % 360) / 22.5))::SMALLINT AS sector,
              CASE WHEN wind_speed_ms < 4 THEN '0-4' WHEN wind_speed_ms < 8 THEN '4-8' ELSE '8+' END AS speed_class,
              count(*) AS n
       FROM scada_usable WHERE wind_rose_ok GROUP BY ALL''',
    '''CREATE TABLE wind_speed_hist_daily AS
       SELECT turbine_id, ts::DATE AS day, floor(wind_speed_ms)::SMALLINT AS bin_from_ms, count(*) AS n
       FROM scada_usable WHERE wind_speed_ok GROUP BY ALL''',
    '''CREATE TABLE power_curve_sample AS
       SELECT turbine_id, ts, wind_speed_ms, power_kw FROM scada_usable WHERE power_curve_ok''',
    '''CREATE TABLE scada_yearly AS
       SELECT turbine_id, date_trunc('year', ts)::DATE AS period_start,
              sum(energy_export_kwh) FILTER (WHERE energy_ok) AS energy_kwh, 2050 AS rated_kw,
              8784 AS hours_in_period,
              avg(wind_speed_ms) FILTER (WHERE wind_speed_ok) AS wind_speed_mean_ms,
              count(*) FILTER (WHERE wind_speed_ok) AS wind_rows,
              100 * avg(avail_time_system) AS availability_pct, count(*) AS availability_rows
       FROM scada_usable GROUP BY ALL''',
    f'''CREATE TABLE quality_monthly AS
       SELECT turbine_id, date_trunc('month', ts)::DATE AS month, {DAYS * 144} AS expected_rows,
              {DAYS * 144} - count(*) AS missing_intervals, count(*) FILTER (WHERE quality_flag <> 0) AS invalid_rows,
              0 AS duplicate_timestamps, 100 * count(*) / {DAYS * 144} AS completeness_pct
       FROM scada_10min GROUP BY ALL''',
    '''CREATE TABLE quality_flag_def AS SELECT * FROM (VALUES
        ('scada_10min', 1::SMALLINT, 'power_missing', 'Power is NaN'),
        ('scada_10min', 16, 'power_range', 'Power below -100 kW or above 1.1 x rated'),
        ('turbine_event', 2, 'open_ended', 'A stop, warning or curtailment without an end time')
    ) t(table_name, bit, rule, description)''',
    # Fault on turbine 2 (rows 50..80), curtailment on 4 (rows 150..160), an open-ended stop on 6
    # and a flagged event on 1 (counted, but its hours are not).
    '''CREATE TABLE turbine_event AS SELECT event_id, turbine_id::SMALLINT AS turbine_id,
              start_ts::TIMESTAMPTZ AS start_ts, end_ts::TIMESTAMPTZ AS end_ts, event_type,
              quality_flag::SMALLINT AS quality_flag FROM (VALUES
        (1, 2, '2024-01-01 08:20+00', '2024-01-01 13:20+00', 'turbine_fault', 0),
        (2, 4, '2024-01-02 01:00+00', '2024-01-02 02:40+00', 'curtailment', 0),
        (3, 6, '2024-01-02 20:00+00', NULL, 'grid_outage', 2),
        (4, 1, '2024-01-01 03:00+00', '2024-01-01 04:00+00', 'maintenance', 1)
    ) t(event_id, turbine_id, start_ts, end_ts, event_type, quality_flag)''',
]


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
    for sql in DERIVED:
        con.execute(sql)
    con.close()
