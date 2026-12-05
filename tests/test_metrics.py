import datetime as dt

import numpy as np

from kelmarsh import selection
from kelmarsh.metrics import calendar_matrix, event_summary, fleet_kpis, fleet_summary, resample_energy, wind_rose
from kelmarsh.selection import Selection

ALL = tuple(range(1, 7))
TWO_DAYS = Selection(2024, ALL, dt.date(2024, 1, 1), dt.date(2024, 1, 2))


def test_selection_hours_and_filtering(year_data):
    assert TWO_DAYS.hours == 48
    sel = Selection(2024, (1, 3), dt.date(2024, 1, 2), dt.date(2024, 1, 2))
    d = selection.apply(year_data, sel)
    assert set(d.turbine) == {1, 3}
    assert len(d) == 2 * 144
    assert len(selection.one_day(d, dt.date(2024, 1, 2))) == 2 * 144


def test_fleet_summary_follows_metric_definitions(year_data):
    s = fleet_summary(year_data, TWO_DAYS.hours)
    assert list(s.name) == [f'Kelmarsh {i}' for i in ALL]
    t1 = year_data[year_data.turbine == 1]
    assert np.isclose(s.loc[1, 'cf_pct'], 100 * t1.energy_mwh.sum() / (2.05 * 48))
    # Availability averages avail_time_system over intervals with data: the fault run counts, no_data does not.
    assert np.isclose(s.loc[2, 'availability_pct'], 100 * (288 - 30) / 288)
    assert np.isclose(s.loc[3, 'availability_pct'], 100)


def test_fleet_kpis_match_summary(year_data):
    k = fleet_kpis(year_data, TWO_DAYS.hours, 6)
    s = fleet_summary(year_data, TWO_DAYS.hours)
    assert np.isclose(k['energy_mwh'], s.energy_mwh.sum())
    assert np.isclose(k['cf_pct'], s.cf_pct.mean())


def test_calendar_matrix_places_every_day(year_data):
    daily = resample_energy(year_data, 'D')
    z = calendar_matrix(daily)
    assert z.shape[0] == 7
    assert np.isclose(np.nansum(z), daily.sum())


def test_event_summary_counts_abnormal_runs(year_data):
    e = event_summary(year_data)
    assert set(e.index) == {'Fault', 'Curtailed', 'No data'}
    assert (e['count'] == 1).all()
    assert e.loc['Fault', 'hours'] == 5


def test_wind_rose_percentages_sum_to_100(year_data):
    assert np.isclose(wind_rose(year_data).pct.sum(), 100)
