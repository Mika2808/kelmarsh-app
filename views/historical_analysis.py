import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components import ui
from components.data import previous_year, yearly
from kelmarsh.metrics import METRICS, period_metrics

NAME = 'Historical Analysis'
DESCRIPTION = 'Identify long-term trends and seasonal patterns.'
FREQ = {'Daily': 'D', 'Monthly': 'MS', 'Yearly': 'YS'}
METRIC_LABELS = {f'{name} · {unit}': key for key, (name, unit) in METRICS.items()}


def render(sel, df):
    c1, c2, c3 = st.columns([284, 204, 640], vertical_alignment='center')
    gran = c1.segmented_control('Aggregation', list(FREQ), default='Monthly', key='ha_gran',
                                label_visibility='collapsed') or 'Monthly'
    label = c2.selectbox('Metric', list(METRIC_LABELS), key='ha_metric')
    metric = METRIC_LABELS[label]
    n = len(sel.turbines)
    with c3:
        ui.hint(f'Aggregation: {"sum" if metric == "energy_mwh" else "fleet mean"}  /  {n} turbine{"s" * (n > 1)}')

    name, unit = METRICS[metric]
    with st.container(key='card_ha_time', height=336):
        if gran == 'Yearly':
            y = yearly(sel.turbines)
            ui.card_head(f'{name} through time', 'Yearly · fleet total · all years in the database',
                         ui.legend([(ui.TEAL, 'Year total')]))
            fig = go.Figure(go.Scatter(x=y.year, y=y[metric], mode='lines+markers', line=dict(color=ui.TEAL, width=2),
                                       marker=dict(size=6), hovertemplate=f'%{{x}}: %{{y:,.1f}} {unit}<extra></extra>'))
            fig.update_xaxes(dtick=1)
        else:
            cur = period_metrics(df, FREQ[gran], n)[metric]
            prev_df = previous_year(sel)
            ref = None
            if prev_df is not None and not prev_df.empty:
                ref = period_metrics(prev_df, FREQ[gran], n)[metric]
                ref.index = [_shift_year(i, sel.year) for i in ref.index]
            items = [(ui.TEAL, str(sel.year))] + ([(ui.REFERENCE, f'{sel.year - 1} reference')] if ref is not None else [])
            ui.card_head(f'{name} through time', f'{gran} {name.lower()} · fleet {"total" if metric == "energy_mwh" else "mean"}',
                         ui.legend(items))
            fig = go.Figure()
            if ref is not None:
                fig.add_trace(go.Scatter(x=ref.index, y=ref, mode='lines', line=dict(color=ui.REFERENCE, width=2),
                                         hovertemplate=f'{sel.year - 1}: %{{y:,.1f}} {unit}<extra></extra>'))
            fig.add_trace(go.Scatter(x=cur.index, y=cur, mode='lines+markers' if gran == 'Monthly' else 'lines',
                                     line=dict(color=ui.TEAL, width=2), marker=dict(size=6),
                                     hovertemplate=f'%{{x|%d %b %Y}}: %{{y:,.1f}} {unit}<extra></extra>'))
            fig.update_xaxes(tickformat='%b', dtick='M1')
            if len(cur):
                fig.update_xaxes(range=[cur.index.min(), cur.index.max()])
        ui.base_layout(fig, 262, margin=dict(l=4, r=20, t=24, b=4), annotations=[ui.axis_title(unit)])
        fig.update_yaxes(rangemode='tozero')
        ui.chart(fig, key='ha_time')

    with st.container(key='card_ha_calendar', height=268):
        daily = df.set_index('timestamp').energy_mwh.resample('D').sum(min_count=1)
        ui.card_head('Daily generation calendar', 'Net energy · MWh/day  /  darker cells indicate higher generation')
        st.html(_calendar(daily, sel))


def _shift_year(ts: pd.Timestamp, year: int) -> pd.Timestamp:
    try:
        return ts.replace(year=year)
    except ValueError:  # 29 February
        return ts.replace(year=year, day=28)


def _calendar(daily: pd.Series, sel) -> str:
    """GitHub-style grid: weekday rows (Mon first) x week columns, 5-step colour scale."""
    first = dt.date(sel.year, 1, 1)
    start = first - dt.timedelta(days=first.weekday())
    days = pd.date_range(start, dt.date(sel.year, 12, 31), freq='D')
    weeks = (len(days) + 6) // 7
    values = {d.date(): v for d, v in daily.items()}
    top = max(10.0, np.ceil(np.nanmax(daily.to_numpy()) / 10) * 10) if daily.notna().any() else 10.0
    cells = []
    for i, d in enumerate(days):
        v = values.get(d.date())
        col, row = i // 7 + 2, i % 7 + 2
        if d.year != sel.year:
            continue
        if v is None or np.isnan(v):
            color, tip = '#f1f4f6', f'{d:%d %b %Y}: no data'
        else:
            color, tip = ui.SCALE[min(4, int(v / top * 5))], f'{d:%d %b %Y}: {v:,.1f} MWh'
        cells.append(f'<i title="{tip}" style="grid-area:{row}/{col};background:{color}"></i>')
    months = ''.join(f'<span style="grid-area:1/{(dt.date(sel.year, m, 1) - start).days // 7 + 2}">'
                     f'{dt.date(sel.year, m, 1):%b}</span>' for m in range(1, 13))
    rows = ''.join(f'<span style="grid-area:{r + 2}/1">{name}</span>'
                   for r, name in [(0, 'Mon'), (2, 'Wed'), (4, 'Fri'), (6, 'Sun')])
    swatches = ''.join(f'<i style="display:inline-block;width:24px;height:12px;border-radius:2px;background:{c}"></i>'
                       for c in ui.SCALE)
    n_days = int(daily.notna().sum())
    return (f'<div style="display:grid;grid-template-columns:60px repeat({weeks},15px);grid-auto-rows:14px;'
            f'column-gap:4.5px;row-gap:4px;font-size:10px;color:{ui.MUTED};margin-top:14px;align-items:center">'
            f'{months}{rows}{"".join(cells)}</div>'
            f'<style>.st-key-card_ha_calendar i[title]{{border-radius:2px;width:15px;height:14px;display:block}}</style>'
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-top:16px" '
            f'class="k-small"><span>Daily values · {n_days} days with data in {sel.year}</span>'
            f'<span style="display:flex;align-items:center;gap:4px"><span style="margin-right:16px">0</span>{swatches}'
            f'<span style="margin-left:16px">{top:.0f} MWh</span></span></div>')
