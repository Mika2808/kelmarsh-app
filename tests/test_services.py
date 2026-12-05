"""Services against the fixture database: valid request, empty range, bad turbine id, range over the limit."""
import datetime as dt
import math

import pytest

from kelmarsh import db
from kelmarsh.services import MAX_DAYS, events, history, quality, turbines, wind

ALL = [1, 2, 3, 4, 5, 6]
D1, D2 = dt.date(2024, 1, 1), dt.date(2024, 1, 2)
EMPTY = (dt.date(2023, 6, 1), dt.date(2023, 6, 30))
TOO_LONG = (dt.date(2023, 1, 1), dt.date(2023, 1, 1) + dt.timedelta(days=MAX_DAYS))

RANGED = [
    lambda c, t, a, b: events.summary(c, t, a, b),
    lambda c, t, a, b: wind.rose(c, t, a, b),
    lambda c, t, a, b: wind.speed_histogram(c, t, a, b),
    lambda c, t, a, b: wind.power_curve(c, t, a, b),
]
NAMES = ['events.summary', 'wind.rose', 'wind.speed_histogram', 'wind.power_curve']


@pytest.fixture
def cur(con):
    return db.cursor(con)


@pytest.mark.parametrize('call', RANGED, ids=NAMES)
@pytest.mark.parametrize('bad', [[7], [0, 1], []])
def test_bad_turbine_ids_raise(cur, call, bad):
    with pytest.raises(ValueError):
        call(cur, bad, D1, D2)


@pytest.mark.parametrize('call', RANGED, ids=NAMES)
def test_range_over_limit_raises(cur, call):
    with pytest.raises(ValueError, match='longer than'):
        call(cur, ALL, *TOO_LONG)


@pytest.mark.parametrize('call', RANGED, ids=NAMES)
def test_reversed_range_raises(cur, call):
    with pytest.raises(ValueError, match='before start'):
        call(cur, ALL, D2, D1)


def test_event_summary(cur):
    e = events.summary(cur, ALL, D1, D2)
    assert list(e.index) == list(events.EVENT_TYPES)
    assert e.events.to_dict() == {'curtailment': 1, 'grid_outage': 1, 'turbine_fault': 1, 'maintenance': 1}
    assert e.hours['turbine_fault'] == pytest.approx(5.0)
    assert e.hours['curtailment'] == pytest.approx(100 / 60)
    assert e.hours['grid_outage'] == 0  # open-ended: counted, no hours
    assert e.hours['maintenance'] == 0  # quality flag set: counted, no hours


def test_event_summary_counts_starts_but_clips_hours(cur):
    e = events.summary(cur, [2, 4], D2, D2, types=['turbine_fault', 'curtailment'])
    assert e.events.to_dict() == {'turbine_fault': 0, 'curtailment': 1}
    assert e.hours['turbine_fault'] == 0


def test_event_summary_empty_range_and_unknown_type(cur):
    e = events.summary(cur, ALL, *EMPTY)
    assert e.events.sum() == 0 and e.hours.sum() == 0
    with pytest.raises(ValueError):
        events.summary(cur, ALL, D1, D2, types=['other'])


def test_wind_rose_shares(cur):
    r = wind.rose(cur, ALL, D1, D2)
    assert r.pct.sum() == pytest.approx(100)
    assert set(r.speed_class) <= set(wind.SPEED_CLASSES)
    assert r.center_deg.between(0, 360).all()
    assert wind.rose(cur, ALL, *EMPTY).empty


def test_wind_rose_month_filter(cur):
    assert wind.rose(cur, ALL, D1, D2, months=(6, 7, 8)).empty


def test_speed_histogram(cur):
    h = wind.speed_histogram(cur, [1], D1, D2)
    assert h.pct.sum() == pytest.approx(100)
    assert h.n.sum() == 288
    assert wind.speed_histogram(cur, ALL, *EMPTY).empty


def test_power_curve_is_bounded_and_in_mw(cur):
    pc = wind.power_curve(cur, ALL, D1, D2, limit=100)
    assert len(pc) == 100
    assert pc.power_mw.max() <= 2.05 + 1e-9
    assert wind.power_curve(cur, ALL, *EMPTY).empty


def test_quality_month(cur):
    q = quality.month(cur, ALL, D2)  # any day of the month
    assert q['expected_rows'] == 6 * 288
    assert q['missing_intervals'] == 10  # turbine 3
    assert q['invalid_rows'] == 1  # turbine 5
    assert q['completeness_pct'] == pytest.approx(100 * (1728 - 10) / 1728)


def test_quality_month_empty_and_bad_turbine(cur):
    q = quality.month(cur, ALL, EMPTY[0])
    assert q['expected_rows'] == 0 and math.isnan(q['completeness_pct'])
    with pytest.raises(ValueError):
        quality.month(cur, [9], D1)


def test_validation_rules(cur):
    r = quality.rules(cur)
    assert {'table_name', 'bit', 'rule', 'description'} <= set(r.columns)
    assert (r.table_name == 'scada_10min').any()


def test_yearly_matches_10_minute_data(cur, year_data):
    y = history.yearly(cur, ALL)
    assert list(y.year) == [2024]
    assert y.energy_mwh[0] == pytest.approx(year_data.energy_mwh.sum())
    with pytest.raises(ValueError):
        history.yearly(cur, [7])


def test_turbines(cur):
    t = turbines.turbines(cur)
    assert list(t.index) == ALL
    assert (t.rated_power_kw == 2050).all()
