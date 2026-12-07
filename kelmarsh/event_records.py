"""Recorded operational events and monthly quality statistics."""
import datetime as dt
import pandas as pd

EVENT_TYPES = {
    'curtailment': 'Curtailment',
    'grid_outage': 'Grid outage',
    'turbine_fault': 'Turbine fault',
    'maintenance': 'Maintenance',
}

EVENT_SQL = '''
SELECT event_type,
       count(*) FILTER (WHERE start_ts >= $start AND start_ts < $end) AS events,
       coalesce(sum(CASE WHEN end_ts IS NOT NULL AND quality_flag = 0
         THEN epoch(least(end_ts, $end) - greatest(start_ts, $start)) / 3600 END), 0) AS hours
FROM turbine_event
WHERE list_contains($turbines, turbine_id)
  AND list_contains($types, event_type)
  AND start_ts < $end AND (end_ts IS NULL OR end_ts > $start)
GROUP BY event_type
'''

def summary(con, turbines, start, end, types=None):
    types = list(types or EVENT_TYPES)
    if set(types) - set(EVENT_TYPES):
        raise ValueError('Unknown event type')
    params = dict(start=pd.Timestamp(start, tz='UTC').to_pydatetime(),
                  end=pd.Timestamp(end + dt.timedelta(days=1), tz='UTC').to_pydatetime(),
                  turbines=list(turbines), types=types)
    df = con.execute(EVENT_SQL, params).df().set_index('event_type')
    out = pd.DataFrame(index=pd.Index(types, name='event_type'))
    out['label'] = [EVENT_TYPES[t] for t in types]
    out['events'] = df.events.reindex(types).fillna(0).astype(int)
    out['hours'] = df.hours.reindex(types).fillna(0.0).astype(float)
    return out

def month_quality(con, turbines, first_day):
    row = con.execute('''
        SELECT coalesce(sum(expected_rows), 0) AS expected_rows,
               coalesce(sum(missing_intervals), 0) AS missing_intervals,
               coalesce(sum(invalid_rows), 0) AS invalid_rows,
               coalesce(sum(duplicate_timestamps), 0) AS duplicate_timestamps
        FROM quality_monthly
        WHERE month = $month AND list_contains($turbines, turbine_id)
    ''', dict(month=first_day.replace(day=1), turbines=list(turbines))).df().iloc[0]
    q = {k: int(v) for k, v in row.items()}
    expected = q['expected_rows']
    q['completeness_pct'] = 100 * (expected - q['missing_intervals']) / expected if expected else float('nan')
    return q

def rules(con):
    return con.execute('SELECT table_name, bit, rule, description FROM quality_flag_def ORDER BY table_name, bit').df()


def intervals(con, turbines, start, end):
    """Valid closed event intervals overlapping the inclusive date range, UTC."""
    params = dict(start=pd.Timestamp(start, tz='UTC').to_pydatetime(),
                  end=pd.Timestamp(end + dt.timedelta(days=1), tz='UTC').to_pydatetime(),
                  turbines=list(turbines), types=list(EVENT_TYPES))
    out = con.execute("""
        SELECT turbine_id AS turbine, event_type, start_ts, end_ts
        FROM turbine_event
        WHERE list_contains($turbines, turbine_id)
          AND list_contains($types, event_type)
          AND quality_flag = 0 AND end_ts > start_ts
          AND start_ts < $end AND end_ts > $start
        ORDER BY start_ts, turbine_id, event_type
    """, params).df()
    for col in ('start_ts', 'end_ts'):
        out[col] = pd.to_datetime(out[col], utc=True)
    return out
