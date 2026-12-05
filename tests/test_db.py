import pytest

from kelmarsh import db


def test_connect_rejects_missing_file(tmp_path):
    with pytest.raises(db.DatabaseUnavailable, match='not found'):
        db.connect(tmp_path / 'nope.duckdb')


def test_connect_rejects_lfs_pointer(tmp_path):
    p = tmp_path / 'pointer.duckdb'
    p.write_text('version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 1\n')
    with pytest.raises(db.DatabaseUnavailable, match='LFS pointer'):
        db.connect(p)


def test_available_years(con):
    assert db.available_years(con) == [2024]


def test_one_row_per_interval_and_turbine_in_utc(year_data):
    assert len(year_data) == 2 * 144 * 6
    assert year_data.duplicated(['timestamp', 'turbine']).sum() == 0
    assert str(year_data.timestamp.dt.tz) == 'UTC'
    assert set(year_data.status) <= {'Generating', 'Idle', 'Curtailed', 'Fault', 'No data'}


def test_missing_rows_and_failed_quality_are_nan(year_data):
    d = year_data
    no_data = d[d.status == 'No data']
    assert len(no_data) == 10 and no_data[['power_mw', 'energy_mwh', 'wind_ms', 'avail']].isna().all().all()
    t5 = d[d.turbine == 5].reset_index(drop=True)
    assert t5.power_mw.isna().sum() == 1  # quality flag bit 1 -> power_ok false
    assert ((d.power_mw / 6 - d.energy_mwh).dropna().abs() < 1e-10).all()


def test_units_are_mw(year_data):
    assert year_data.power_mw.max() <= 2.05 + 1e-9


def test_cursor_uses_utc(con):
    # A bare con.cursor() falls back to the machine's local time zone; db.cursor must not.
    assert db.cursor(con).execute("SELECT current_setting('TimeZone')").fetchone() == ('UTC',)
    assert db.available_years(db.cursor(con)) == [2024]
