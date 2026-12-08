"""Event timeline and monthly operational/quality panels."""
import datetime as dt
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.data import event_intervals, month_quality, recorded_events, validation_rules
from components.ui import AMBER, BLUE, STATE_COLORS, chart, sheet, title
from kelmarsh.constants import NORMAL_STATES, STATES
from kelmarsh.event_records import EVENT_TYPES

NAME = 'Events & Performance'
DESCRIPTION = 'Investigate downtime, operational events and data integrity.'


EVENT_COLORS = {'Curtailment': STATE_COLORS[2], 'Grid outage': '#7D4E9A',
                'Turbine fault': STATE_COLORS[3], 'Maintenance': '#173246'}


def _state_colorscale():
    colors = STATE_COLORS
    n = len(colors)
    return [[v, c] for j, c in enumerate(colors)
            for v in (j / n, (j + 1) / n)]


def _legend(state_filter):
    items = ''.join(
        f'<span><i class="k-swatch" style="background:{c}"></i>{escape(s)}</span>'
        for s, c in list(zip(STATES, STATE_COLORS, strict=True))
        + [(k, v) for k, v in EVENT_COLORS.items() if state_filter in ('All event types', k)])
    return f'<div class="k-legend">{items}</div>'


def _events_panel(turbines, start, end, state_filter, label):
    title('Event count and duration', label + ', events starting in the period')
    types = tuple(k for k, v in EVENT_TYPES.items() if state_filter == 'All event types' or v == state_filter)
    summary = recorded_events(turbines, start, end, types).set_index('label').rename(columns={'events': 'count'})
    colors = EVENT_COLORS
    max_count = max(1, summary['count'].max())
    max_hours = max(1, summary['hours'].max())

    def bar(value, maximum, color, fmt):
        return (f'<div class="k-bar"><div><i style="width:{100 * value / maximum:.2f}%;background:{color}"></i></div>'
                f'<span>{value:{fmt}}</span></div>')
    rows = []
    for state, r in summary.iterrows():
        c = colors[state]
        swatch = f'<i class="k-swatch" style="background:{c}"></i>'
        rows.append(f'<div class="k-evt-row"><span>{swatch}{escape(state)}</span>'
                    + bar(r['count'], max_count, c, '.0f') + bar(r['hours'], max_hours, c, '.1f') + '</div>')
    total = f'<b>{summary["count"].sum():.0f} events</b>, {summary["hours"].sum():.1f} turbine-hours of recorded events'
    st.html('<div class="k-evt"><div class="k-evt-row k-evt-head">'
            '<span>Event type</span><span>Count</span><span>Duration (h)</span></div>'
            + ''.join(rows) + f'<div class="k-evt-total">{total}</div></div>')
    with st.expander('How events are counted'):
        st.caption('Counts include events starting in the selected period. Duration includes valid closed events '
                   'overlapping it; concurrent events may overlap. Timeline overlays show valid closed recorded '
                   'events; open or invalid events may count without a plotted duration.')


def _quality_panel(turbines, first_day, label):
    q = month_quality(turbines, first_day)
    expected = q['expected_rows']
    missing = q['missing_intervals']
    invalid_power = q['invalid_rows']
    duplicates = q['duplicate_timestamps']
    completeness = q['completeness_pct'] / 100
    display_pct = f'{100 * completeness:.1f}%' if expected else '—'
    title('Data quality', f'{label}, full calendar month. {expected:,} expected 10-minute records.')
    fill = 100 * min(1.0, max(0.0, float(completeness))) if expected else 0.0
    rows = ''.join(
        f'<div class="k-dq-row"><span>{name}</span><b style="color:{AMBER if value else BLUE}">{value:,}</b></div>'
        for name, value in [('Missing intervals', missing), ('Invalid sensor values', invalid_power),
                            ('Duplicate timestamps', duplicates)])
    st.html(f'<div class="k-dq-big"><b>{display_pct}</b><span>Completeness</span></div>'
            f'<div class="k-meter" role="img" aria-label="Completeness {display_pct}">'
            f'<i style="width:{fill:.1f}%"></i></div>'
            + rows)
    with st.expander('View validation rules'):
        rules = validation_rules()
        for r in rules[rules.table_name == 'scada_10min'].itertuples():
            st.markdown(f'**{r.rule}** — {r.description}')



def render(sel, df):
    months = list(pd.period_range(sel.start, sel.end, freq='M'))
    c1, c2, c3 = st.columns(3)
    month = c1.selectbox('Reporting month', months, format_func=lambda m: m.strftime('%B %Y'),
                         key=f'event_month_{sel.year}_{sel.start}_{sel.end}')
    start = max(sel.start, month.start_time.date())
    end = min(sel.end, month.end_time.date())
    state_filter = c2.selectbox('Event type', ['All event types', *EVENT_TYPES.values()])
    label = month.strftime('%B %Y')
    month_df = df[(df.timestamp >= pd.Timestamp(start, tz='UTC')) &
                  (df.timestamp < pd.Timestamp(end + dt.timedelta(days=1), tz='UTC'))]
    intervals = event_intervals(sel.turbines, start, end)
    selected = intervals if state_filter == 'All event types' else intervals[
        intervals.event_type.map(EVENT_TYPES).eq(state_filter)]
    abnormal = month_df[~month_df.status.isin(NORMAL_STATES)]
    counts = abnormal.groupby(abnormal.timestamp.dt.date).size()
    default_day = counts.idxmax() if len(counts) else start
    if state_filter != 'All event types' and not selected.empty:
        default_day = max(start, selected.start_ts.min().date())
    day = c3.date_input('Timeline date', default_day, min_value=start, max_value=end,
                        key=f'events_day_{start}_{end}_{state_filter}', format='DD/MM/YYYY')
    with sheet('ev-timeline', 330):
        title('Turbine event timeline', f'{day:%d %B %Y}. Operating states and recorded events, UTC.',
              _legend(state_filter))
        times = pd.date_range(pd.Timestamp(day, tz='UTC'), periods=144, freq='10min')
        d = month_df[month_df.timestamp.dt.date == day].drop_duplicates(['turbine', 'timestamp'])
        p = d.pivot(index='turbine', columns='timestamp', values='status').reindex(
            index=list(sel.turbines), columns=times).fillna('No data')
        z = p.apply(lambda col: col.map(dict(zip(STATES, range(len(STATES)), strict=True))))
        fig = go.Figure(go.Heatmap(
            z=z.to_numpy(), x=times + pd.Timedelta(minutes=5), y=['Kelmarsh ' + str(i) for i in p.index], text=p.to_numpy(),
            colorscale=_state_colorscale(), zmin=-.5, zmax=len(STATES)-.5,
            showscale=False, ygap=6, hoverongaps=False,
            hovertemplate='%{y}<br>%{text}<br>10-minute interval centered at %{x|%H:%M} UTC<extra></extra>'))
        day_start = pd.Timestamp(day, tz='UTC')
        day_end = day_start + pd.Timedelta(days=1)
        active = selected[(selected.start_ts < day_end) & (selected.end_ts > day_start)]
        if state_filter != 'All event types' and active.empty:
            st.caption('No valid closed events of this type overlap the selected day.')
        # Use exact event intervals, not a guessed mapping from the SCADA state.
        # Separate lanes for simultaneous event types retain visibility of overlaps.
        for tid, group in active.groupby('turbine'):
            kinds = list(dict.fromkeys(group.event_type))
            n = len(kinds)
            for r in group.itertuples():
                event_label = EVENT_TYPES[r.event_type]
                a = max(r.start_ts, day_start)
                b = min(r.end_ts, day_end)
                lane = kinds.index(r.event_type)
                # Overlay horizontal bars on the categorical heatmap. Offset is
                # in category units; each event type gets its own narrow lane.
                width = .72 / n
                offset = -.36 + lane * width
                fig.add_trace(go.Bar(
                    x=[(b-a).total_seconds()*1000], base=[a],
                    y=[f'Kelmarsh {int(tid)}'], orientation='h',
                    width=width, offset=offset, marker=dict(color=EVENT_COLORS[event_label], cornerradius=0),
                    name=event_label, showlegend=False,
                    customdata=[[event_label, a.strftime('%H:%M:%S'), b.strftime('%H:%M:%S') if b < day_end else '24:00:00']],
                    hovertemplate='%{y}<br>%{customdata[0]}<br>%{customdata[1]}–%{customdata[2]} UTC<extra></extra>'))
        fig.update_layout(barmode='overlay')
        fig.update_yaxes(type='category', categoryorder='array',
                         categoryarray=['Kelmarsh ' + str(i) for i in p.index],
                         autorange='reversed')
        fig.update_xaxes(type='date', range=[day_start, day_end],
                         tickformat='%H:%M', tick0=day_start, dtick=4*60*60*1000)
        chart(fig, 230, top=4, bottom=4)
    left, right = st.columns([2, 1])
    with left, st.container(border=True):
        _events_panel(sel.turbines, start, end, state_filter, f'{start:%d %b} – {end:%d %b %Y}')
    with right, st.container(border=True):
        _quality_panel(sel.turbines, month.start_time.date(), label)
