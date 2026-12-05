"""Operational events (turbine_event), counted as in metric_definition 'events_started, hours'."""
import pandas as pd

from kelmarsh.services import bounds, check_turbines

# Event types shown on the dashboard, in display order.
EVENT_TYPES = {
    'curtailment': 'Curtailment',
    'grid_outage': 'Grid outage',
    'turbine_fault': 'Turbine fault',
    'maintenance': 'Maintenance',
}

SQL = '''
SELECT event_type,
       count(*) FILTER (WHERE start_ts >= $start AND start_ts < $end)              AS events,
       coalesce(sum(CASE WHEN end_ts IS NOT NULL AND quality_flag = 0
                         THEN epoch(least(end_ts, $end) - greatest(start_ts, $start)) / 3600 END), 0) AS hours
FROM turbine_event
WHERE list_contains($turbines, turbine_id)
  AND list_contains($types, event_type)
  AND start_ts < $end AND (end_ts IS NULL OR end_ts > $start)
GROUP BY event_type
'''


def summary(con, turbines, start, end, types=None) -> pd.DataFrame:
    """Events starting in the range and their hours inside it. Index: event_type (all requested types present).

    Columns: label, events, hours.
    """
    types = list(types or EVENT_TYPES)
    unknown = set(types) - set(EVENT_TYPES)
    if unknown:
        raise ValueError(f'Unknown event types: {sorted(unknown)}')
    p = bounds(start, end)
    df = con.execute(SQL, {'start': p['start'], 'end': p['end'], 'turbines': check_turbines(turbines),
                           'types': types}).df().set_index('event_type')
    out = pd.DataFrame(index=pd.Index(types, name='event_type'))
    out['label'] = [EVENT_TYPES[t] for t in types]
    out['events'] = df['events'].reindex(types).fillna(0).astype(int)
    out['hours'] = df['hours'].reindex(types).fillna(0.0).astype(float)
    return out
