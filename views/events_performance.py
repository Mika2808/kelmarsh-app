"""Event timeline and monthly operational/quality panels."""
import datetime as dt
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import STATE_COLORS, chart, title
from kelmarsh.constants import STATES, NORMAL_STATES, INTERVALS_PER_HOUR
from kelmarsh.metrics import event_summary

NAME = 'Events & Performance'
DESCRIPTION = 'Investigate downtime, operational events and data integrity.'


def _state_colorscale():
    colors = [*STATE_COLORS, '#edf2f5']
    n = len(colors)
    return [[v, c] for j, c in enumerate(colors)
            for v in (j / n, (j + 1) / n)]


def _legend():
    items = ''.join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;white-space:nowrap">'
        f'<i style="width:11px;height:11px;border-radius:2px;background:{c}"></i>{escape(s)}</span>'
        for s, c in zip(STATES, STATE_COLORS, strict=True))
    st.html('<div style="display:flex;justify-content:flex-end;flex-wrap:wrap;gap:8px 18px;'
            'font-size:14px;color:#536779">' + items + '</div>')


def _events_panel(month_df, state_filter, label):
    title('Event count and duration', label + ' · contiguous state runs within period')
    states = [s for s in STATES if s not in NORMAL_STATES]
    if state_filter != 'All event types':
        states = [state_filter]
    summary = event_summary(month_df).reindex(states, fill_value=0)
    colors = dict(zip(STATES, STATE_COLORS, strict=True))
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
            + f'<b>{summary["count"].sum():.0f} events</b> · {summary["hours"].sum():.1f} turbine-hours of recorded states</div></div>')
    st.caption('Counts are state runs within this period, not individual alarm-log events. Concurrent turbine states may overlap.')


def _quality_panel(month_df, start, end, turbines, label):
    title('Data quality', label)
    expected = ((end - start).days + 1) * 24 * INTERVALS_PER_HOUR * len(turbines)
    unique = month_df.drop_duplicates(['turbine', 'timestamp'])
    no_data = int(unique.status.eq('No data').sum())
    absent = max(0, expected - len(unique))
    missing = absent + no_data
    present = max(0, expected - missing)
    invalid_power = int((unique.status.ne('No data') & unique.power_mw.isna()).sum())
    duplicates = len(month_df) - len(unique)
    completeness = present / expected if expected else 0
    st.caption(f'{expected:,} expected 10-minute records')
    st.html(f'<div style="display:flex;align-items:baseline;gap:20px"><b style="font-size:32px;color:#101f30">{100 * completeness:.1f}%</b>'
            '<span style="font-size:14px;color:#536779">Completeness</span></div>')
    st.progress(float(completeness))
    for label, value in [('Missing intervals', missing), ('Invalid/missing power values', invalid_power),
                         ('Duplicate timestamps (state grid)', duplicates)]:
        st.html(f'<div style="display:flex;justify-content:space-between;gap:10px;font-size:15px;color:#536779;padding:5px 0">'
                f'<span>{label}</span><b style="color:{"#AC741B" if value else "#008B87"}">{value:,}</b></div>')
    with st.expander('View validation rules'):
        st.markdown('Completeness measures records not classified as No data, relative to the expected UTC grid. '
                    'Power values failing the database pipeline quality flags are returned as missing. '
                    'Duplicates are checked in the loaded state grid, not the original raw SCADA files.')


def render(sel, df):
    months = list(pd.period_range(sel.start, sel.end, freq='M'))
    c1, c2, c3 = st.columns(3)
    month = c1.selectbox('Reporting month', months, format_func=lambda m: m.strftime('%B %Y'),
                         key=f'event_month_{sel.year}_{sel.start}_{sel.end}')
    start = max(sel.start, month.start_time.date())
    end = min(sel.end, month.end_time.date())
    state_filter = c2.selectbox('Event type', ['All event types', *[s for s in STATES if s not in NORMAL_STATES]])
    day = c3.date_input('Timeline date', start, min_value=start, max_value=end,
                        key=f'events_day_{start}_{end}', format='DD/MM/YYYY')
    label = month.strftime('%B %Y')
    month_df = df[(df.timestamp >= pd.Timestamp(start, tz='UTC')) &
                  (df.timestamp < pd.Timestamp(end + dt.timedelta(days=1), tz='UTC'))]
    with st.container(border=True):
        title('Turbine event timeline', f'{day:%d %B %Y} · state by 10-minute interval · UTC')
        _legend()
        times = pd.date_range(pd.Timestamp(day, tz='UTC'), periods=144, freq='10min')
        d = month_df[month_df.timestamp.dt.date == day].drop_duplicates(['turbine', 'timestamp'])
        p = d.pivot(index='turbine', columns='timestamp', values='status').reindex(
            index=list(sel.turbines), columns=times).fillna('No data')
        z = p.apply(lambda col: col.map(dict(zip(STATES, range(len(STATES)), strict=True))))
        if state_filter != 'All event types':
            z = z.where(p.eq(state_filter), len(STATES))
            if not p.eq(state_filter).to_numpy().any():
                st.caption(f'No {state_filter.lower()} intervals on this date.')
        fig = go.Figure(go.Heatmap(
            z=z.to_numpy(), x=times, y=['Kelmarsh ' + str(i) for i in p.index], text=p.to_numpy(),
            colorscale=_state_colorscale(), zmin=-.5, zmax=len(STATES)+.5,
            showscale=False, ygap=10, hoverongaps=False,
            hovertemplate='%{y}<br>%{x|%H:%M} UTC<br>%{text}<extra></extra>'))
        fig.update_yaxes(type='category', categoryorder='array',
                         categoryarray=['Kelmarsh ' + str(i) for i in p.index],
                         autorange='reversed')
        fig.update_xaxes(type='date', range=[times[0] - pd.Timedelta(minutes=5),
                                             times[-1] + pd.Timedelta(minutes=5)],
                         tickformat='%H:%M', dtick=4*60*60*1000)
        chart(fig, 230)
    left, right = st.columns([2, 1])
    with left, st.container(border=True):
        _events_panel(month_df, state_filter, label)
    with right, st.container(border=True):
        _quality_panel(month_df, start, end, sel.turbines, label)
