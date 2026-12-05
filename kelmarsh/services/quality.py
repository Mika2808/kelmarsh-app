"""Data quality per month (quality_monthly) and the validation rules (quality_flag_def)."""
import datetime as dt

import pandas as pd

from kelmarsh.services import check_turbines

SQL = '''
SELECT coalesce(sum(expected_rows), 0) AS expected_rows, coalesce(sum(missing_intervals), 0) AS missing_intervals,
       coalesce(sum(invalid_rows), 0) AS invalid_rows, coalesce(sum(duplicate_timestamps), 0) AS duplicate_timestamps
FROM quality_monthly
WHERE month = $month AND list_contains($turbines, turbine_id)
'''


def month(con, turbines, first_day: dt.date) -> dict:
    """Completeness for one calendar month (metric_definition 'completeness_pct')."""
    row = con.execute(SQL, {'month': first_day.replace(day=1), 'turbines': check_turbines(turbines)}).df().iloc[0]
    expected = int(row.expected_rows)
    missing = int(row.missing_intervals)
    return {
        'expected_rows': expected,
        'missing_intervals': missing,
        'invalid_rows': int(row.invalid_rows),
        'duplicate_timestamps': int(row.duplicate_timestamps),
        'completeness_pct': 100 * (expected - missing) / expected if expected else float('nan'),
    }


def rules(con) -> pd.DataFrame:
    """Columns: table_name, bit, rule, description."""
    return con.execute('SELECT table_name, bit, rule, description FROM quality_flag_def ORDER BY table_name, bit').df()
