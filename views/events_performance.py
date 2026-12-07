"""Event timeline and monthly operational/quality panels."""
import datetime as dt
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import STATE_COLORS, chart, title
from kelmarsh.constants import STATES, NORMAL_STATES
from kelmarsh.event_records import EVENT_TYPES
from components.data import recorded_events, month_quality, validation_rules, event_intervals

NAME = 'Events & Performance'
DESCRIPTION = 'Investigate downtime, operational events and data integrity.'


EVENT_COLORS = {'Curtailment': '#CB963E', 'Grid outage': '#A24B86',
                'Turbine fault': '#C34C4F', 'Maintenance': '#142B50'}


def _state_colorscale():
    colors = STATE_COLORS
    n = len(colors)
    return [[v, c] for j, c in enumerate(colors)
            for v in (j / n, (j + 1) / n)]


def _legend(state_filter):
    items = ''.join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;white-space:nowrap">'
        f'<i style="width:11px;height:11px;border-radius:2px;background:{c}"></i>{escape(s)}</span>'
        for s, c in list(zip(STATES, STATE_COLORS, strict=True)) + [(k, v) for k, v in EVENT_COLORS.items() if state_filter in ('All event types', k)])
    st.html('<div style="display:flex;justify-content:flex-end;flex-wrap:wrap;gap:8px 18px;'
            'font-size:14px;color:#536779">' + items + '</div>')


def _events_panel(turbines, start, end, state_filter, label):
    title('Event count and duration', label + ' · events starting in period')
    types = tuple(k for k, v in EVENT_TYPES.items() if state_filter == 'All event types' or v == state_filter)
    summary = recorded_events(turbines, start, end, types).set_index('label').rename(columns={'events': 'count'})
    colors = EVENT_COLORS
    max_count = max(1, summary['count'].max())
    max_hours = max(1, summary['hours'].max())

    def bar(value, maximum, color, fmt):
        return (f'<div style="display:flex;gap:8px;align-items:center;min-width:0">'
                f'<div style="flex:1;background:#edf2f5;height:12px;border-radius:2px">'
                f'<div style="width:{100 * value / maximum:.2f}%;height:100%;background:{color};border-radius:2px"></div></div>'
                f'<span style="min-width:42px;text-align:right;font-variant-numeric:tabular-nums">{value:{fmt}}</span></div>')
    rows = []
    for state, r in summary.iterrows():
        c = colors[state]
        rows.append(f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;align-items:center;padding:11px 0">'
                    f'<span><i style="display:inline-block;width:10px;height:10px;background:{c};margin-right:8px"></i>{escape(state)}</span>'
                    + bar(r['count'], max_count, c, '.0f') + bar(r['hours'], max_hours, c, '.1f') + '</div>')
    st.html('<div style="font-size:15px;color:#20384b">'
            '<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;font-size:13px;font-weight:600;color:#536779;padding:12px 0">'
            '<span>EVENT TYPE</span><span>COUNT</span><span>DURATION · h</span></div>'
            + ''.join(rows) + '<div style="border-top:1px solid #dce5eb;margin-top:8px;padding:12px 0">'
            + f'<b>{summary["count"].sum():.0f} events</b> · {summary["hours"].sum():.1f} turbine-hours of recorded events</div></div>')
    st.caption('Timeline overlays show valid closed recorded events; open or invalid events may count without a plotted duration.')
    st.caption('Counts include events starting in the selected period. Duration includes valid closed events overlapping it; concurrent events may overlap.')


def _quality_panel(turbines, first_day, label):
    title('Data quality', label + ' · full calendar month')
    q = month_quality(turbines, first_day)
    expected = q['expected_rows']
    missing = q['missing_intervals']
    invalid_power = q['invalid_rows']
    duplicates = q['duplicate_timestamps']
    completeness = q['completeness_pct'] / 100
    display_pct = f'{100 * completeness:.1f}%' if expected else '—'
    st.caption(f'{expected:,} expected 10-minute records')
    st.html(f'<div style="display:flex;align-items:baseline;gap:20px"><b style="font-size:32px;color:#101f30">{display_pct}</b>'
            '<span style="font-size:14px;color:#536779">Completeness</span></div>')
    st.progress(min(1.0, max(0.0, float(completeness))) if expected else 0.0)
    for label, value in [('Missing intervals', missing), ('Invalid sensor values', invalid_power),
                         ('Duplicate timestamps', duplicates)]:
        st.html(f'<div style="display:flex;justify-content:space-between;gap:10px;font-size:15px;color:#536779;padding:5px 0">'
                f'<span>{label}</span><b style="color:{"#AC741B" if value else "#008B87"}">{value:,}</b></div>')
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
    with st.container(border=True):
        title('Turbine event timeline', f'{day:%d %B %Y} · operating states and recorded events · UTC')
        _legend(state_filter)
        times = pd.date_range(pd.Timestamp(day, tz='UTC'), periods=144, freq='10min')
        d = month_df[month_df.timestamp.dt.date == day].drop_duplicates(['turbine', 'timestamp'])
        p = d.pivot(index='turbine', columns='timestamp', values='status').reindex(
            index=list(sel.turbines), columns=times).fillna('No data')
        z = p.apply(lambda col: col.map(dict(zip(STATES, range(len(STATES)), strict=True))))
        fig = go.Figure(go.Heatmap(
            z=z.to_numpy(), x=times + pd.Timedelta(minutes=5), y=['Kelmarsh ' + str(i) for i in p.index], text=p.to_numpy(),
            colorscale=_state_colorscale(), zmin=-.5, zmax=len(STATES)-.5,
            showscale=False, ygap=10, hoverongaps=False,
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
                    width=width, offset=offset, marker_color=EVENT_COLORS[event_label],
                    name=event_label, showlegend=False,
                    customdata=[[event_label, a.strftime('%H:%M:%S'), b.strftime('%H:%M:%S') if b < day_end else '24:00:00']],
                    hovertemplate='%{y}<br>%{customdata[0]}<br>%{customdata[1]}–%{customdata[2]} UTC<extra></extra>'))
        fig.update_layout(barmode='overlay')
        fig.update_yaxes(type='category', categoryorder='array',
                         categoryarray=['Kelmarsh ' + str(i) for i in p.index],
                         autorange='reversed')
        fig.update_xaxes(type='date', range=[day_start, day_end],
                         tickformat='%H:%M', tick0=day_start, dtick=4*60*60*1000)
        chart(fig, 230)
    left, right = st.columns([2, 1])
    with left, st.container(border=True):
        _events_panel(sel.turbines, start, end, state_filter, f'{start:%d %b} – {end:%d %b %Y}')
    with right, st.container(border=True):
        _quality_panel(sel.turbines, month.start_time.date(), label)
