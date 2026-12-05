import datetime as dt

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from components import filters, ui
from kelmarsh import selection
from kelmarsh.metrics import METRICS, fleet_summary, power_stats, turbine_month_matrix

NAME = 'Turbine Comparison'
DESCRIPTION = 'Benchmark production and variability across the fleet.'
# metric key -> (filter label, ranking title, display unit, display divisor, format)
SHOW = {
    'energy_mwh': ('Net energy', 'energy', 'GWh', 1000, '.2f'),
    'cf_pct': ('Capacity factor', 'capacity factor', '%', 1, '.1f'),
    'availability_pct': ('Availability', 'availability', '%', 1, '.1f'),
    'mean_wind': ('Mean wind speed', 'wind speed', 'm/s', 1, '.1f'),
}


def render(sel, df):
    periods = filters.periods(sel)
    c1, c2, c3, c4 = st.columns([172, 172, 172, 612], vertical_alignment='center')
    metric = c1.selectbox('Metric', list(SHOW), format_func=lambda m: SHOW[m][0], key='tc_metric')
    period = c2.selectbox('Period', list(periods), key=f'tc_period_{sel.year}')
    label, short, unit, div, fmt = SHOW[metric]
    sort = c3.selectbox('Sort', [f'Sort: {short} ↓', f'Sort: {short} ↑', 'Sort: turbine'], key=f'tc_sort_{metric}')
    with c4:
        ui.hint(f'{len(sel.turbines)} turbines  /  2.05 MW each')

    sub = filters.narrow(sel, sel.turbines, periods[period])
    d = selection.apply(df, sub)
    if d.empty:
        ui.empty_state()
        return
    s = fleet_summary(d, sub.hours)
    if sort.endswith('↓'):
        s = s.sort_values(metric, ascending=False)
    elif sort.endswith('↑'):
        s = s.sort_values(metric)

    top, right = st.columns([440, 672])
    with top, st.container(key='card_tc_ranking', height=294):
        prefix = 'Annual ' if filters.is_full_year(sub) else ''
        title = f'{prefix}{short} ranking'
        ui.card_head(title[0].upper() + title[1:], f'{unit} · higher is better')
        st.html(_ranking(s, metric, unit, div, fmt))
    with right, st.container(key='card_tc_heatmap', height=294):
        mname, munit = METRICS[metric]
        ui.card_head('Turbine × month', f'{mname} · {munit}  /  common scale across all turbines')
        st.html(_heatmap(turbine_month_matrix(d, metric), sub.year, metric))

    left, right = st.columns([440, 672])
    with left, st.container(key='card_tc_box', height=310):
        ui.card_head('Power distribution', '10-minute active power · median, IQR and range')
        ui.chart(_boxes(power_stats(d)), key='tc_box')
    with right, st.container(key='card_tc_table', height=310):
        ui.card_head('Fleet comparison', 'Ordered by the Sort filter above')
        head = ''.join(f'<th>{h}</th>' for h in ['TURBINE', 'ENERGY' + (' ↓' if metric == 'energy_mwh' else ''),
                                                 'CF' + (' ↓' if metric == 'cf_pct' else ''),
                                                 'AVAIL.' + (' ↓' if metric == 'availability_pct' else ''),
                                                 'MEAN WIND' + (' ↓' if metric == 'mean_wind' else '')])
        rows = ''.join(f'<tr><td class="b">{r["name"]}</td><td class="m">{r.energy_mwh / 1000:.2f} GWh</td>'
                       f'<td class="m">{r.cf_pct:.1f}%</td><td class="m">{r.availability_pct:.1f}%</td>'
                       f'<td class="m">{r.mean_wind:.1f} m/s</td></tr>' for _, r in s.iterrows())
        st.html(f'<table class="k-table k-zebra" style="margin-top:14px">{head}{rows}</table>')


def _ranking(s, metric, unit, div, fmt) -> str:
    vals = s[metric] / div
    top_val = vals.max()
    axis = float(np.ceil(top_val * 1.06 * 2) / 2) if top_val > 0 else 1.0
    best = vals.idxmax()
    rows = ''.join(
        f'<div style="display:flex;align-items:center;height:30px"><span style="width:96px;font-size:11px;'
        f'color:{ui.INK}">{s.loc[t, "name"]}</span><span style="flex:1;margin-right:28px"><i style="display:block;'
        f'height:14px;border-radius:2px;width:{100 * max(v, 0) / axis:.1f}%;background:'
        f'{ui.TEAL if t == best else ui.BAR_LIGHT}"></i></span><span style="width:40px;font-size:11px;color:{ui.INK}">'
        f'{v:{fmt}}</span></div>' for t, v in vals.items())
    return (f'<div style="margin-top:16px">{rows}</div><div style="display:flex;justify-content:space-between;'
            f'margin:12px 68px 0 96px;font-size:9px;color:{ui.MUTED}"><span>0</span><span>{axis:g} {unit}</span></div>')


def _heatmap(m, year, metric) -> str:
    lo, hi = np.nanmin(m.to_numpy()), np.nanmax(m.to_numpy())
    span = (hi - lo) or 1
    fmt = '.0f' if metric == 'energy_mwh' else '.1f'
    head = '<span></span>' + ''.join(f'<span style="text-align:center">{dt.date(year, int(c), 1):%b}</span>'
                                     for c in m.columns)
    cells = ''
    for t, row in m.iterrows():
        cells += f'<span style="color:{ui.INK};font-size:10px">Kelmarsh {t}</span>'
        for v in row:
            if np.isnan(v):
                cells += '<span style="background:#f1f4f6;border-radius:2px"></span>'
                continue
            k = min(4, int((v - lo) / span * 5))
            color = ui.SCALE[k] if k < 4 else ui.TEAL_DARK
            cells += (f'<span title="{v:{fmt}}" style="background:{color};border-radius:2px;padding-left:6px;'
                      f'line-height:18px;color:{"white" if k >= 3 else ui.INK}">{v:{fmt}}</span>')
    swatches = ''.join(f'<i style="display:inline-block;width:24px;height:8px;background:{c}"></i>'
                       for c in [*ui.SCALE[:4], ui.TEAL_DARK])
    return (f'<div style="display:grid;grid-template-columns:76px repeat({len(m.columns)},minmax(0,1fr));'
            f'grid-auto-rows:18px;gap:6px 4px;font-size:9px;color:{ui.MUTED};margin-top:14px">{head}{cells}</div>'
            f'<div style="display:flex;justify-content:flex-end;align-items:center;gap:4px;margin-top:18px;'
            f'font-size:9px;color:{ui.MUTED}"><span style="margin-right:20px">{lo:{fmt}}</span>{swatches}'
            f'<span style="margin-left:20px;margin-right:20px">{hi:{fmt}}</span></div>')


def _boxes(q):
    fig = go.Figure()
    shapes = []
    for i, (_, r) in enumerate(q.iterrows()):
        shapes += [
            dict(type='line', x0=i, x1=i, y0=r['min'], y1=r['q1'], line=dict(color='#9cb1ba', width=1.5)),
            dict(type='line', x0=i, x1=i, y0=r['q3'], y1=r['max'], line=dict(color='#9cb1ba', width=1.5)),
            dict(type='line', x0=i - .18, x1=i + .18, y0=r['min'], y1=r['min'], line=dict(color='#9cb1ba', width=1.5)),
            dict(type='line', x0=i - .18, x1=i + .18, y0=r['max'], y1=r['max'], line=dict(color='#9cb1ba', width=1.5)),
            dict(type='rect', x0=i - .26, x1=i + .26, y0=r['q1'], y1=r['q3'], fillcolor='#bde2db', line=dict(width=0)),
            dict(type='line', x0=i - .26, x1=i + .26, y0=r['median'], y1=r['median'], line=dict(color=ui.TEAL, width=2)),
        ]
    fig.add_trace(go.Scatter(x=list(range(len(q))), y=q['median'], mode='markers', marker=dict(opacity=0),
                             customdata=q[['min', 'q1', 'q3', 'max']].to_numpy(),
                             hovertemplate='median %{y:.2f} MW<br>IQR %{customdata[1]:.2f}–%{customdata[2]:.2f}'
                                           '<br>range %{customdata[0]:.2f}–%{customdata[3]:.2f}<extra></extra>'))
    ui.base_layout(fig, 236, shapes=shapes, margin=dict(l=4, r=4, t=22, b=4), annotations=[ui.axis_title('MW', x=0.04)])
    fig.update_xaxes(tickvals=list(range(len(q))), ticktext=[f'K{t}' for t in q.index], range=[-.6, len(q) - .4])
    fig.update_yaxes(range=[min(0, float(q['min'].min())) - .05, 2.15], tickvals=[0, .5, 1, 1.5, 2], tickformat='.1f')
    return fig
