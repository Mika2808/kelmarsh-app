"""Checks against the real kelmarsh.duckdb: our formulas must reproduce the pipeline's official tables."""
import datetime as dt

import numpy as np
import pytest

from kelmarsh import db
from kelmarsh.metrics import fleet_kpis, fleet_summary
from kelmarsh.selection import Selection


@pytest.fixture(scope='module')
def real():
    try:
        return db.connect()
    except db.DatabaseUnavailable as e:
        pytest.skip(str(e))


def test_2023_matches_official_yearly_tables(real):
    sel = Selection(2023, tuple(range(1, 7)), dt.date(2023, 1, 1), dt.date(2023, 12, 31))
    df = db.load_year(real, 2023)
    k = fleet_kpis(df, sel.hours, 6)
    farm = real.execute('''SELECT energy_kwh / 1000, capacity_factor_pct, wind_speed_mean_ms, availability_pct
                           FROM farm_yearly WHERE year(period_start) = 2023''').fetchone()
    assert np.allclose([k['energy_mwh'], k['cf_pct'], k['mean_wind'], k['availability_pct']], farm)
    s = fleet_summary(df, sel.hours)
    official = real.execute('''SELECT energy_kwh / 1000, capacity_factor_pct, wind_speed_mean_ms, availability_pct
                               FROM scada_yearly WHERE year(period_start) = 2023 ORDER BY turbine_id''').fetchall()
    assert np.allclose(s[['energy_mwh', 'cf_pct', 'mean_wind', 'availability_pct']].to_numpy(), official)


def test_years_are_2016_to_2024_through_a_cursor(real):
    assert db.available_years(db.cursor(real)) == list(range(2024, 2015, -1))
