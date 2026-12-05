import base64
import math
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from components import ui
from components.data import turbine_table
from kelmarsh.constants import RATED_MW
from kelmarsh.geo import compass, project
from kelmarsh.selection import one_day

NAME = 'Wind Map'
DESCRIPTION = 'Explore turbine output and wind conditions in space and time.'

MAP_W, MAP_H = 704, 468
TERRAIN = 'data:image/svg+xml;base64,' + base64.b64encode(
    (Path(__file__).resolve().parents[1] / 'components/assets/wind_map/terrain.svg').read_bytes()).decode()
ARROW_OFFSET = (-34, -40)  # wind arrow drawn up-left of each turbine, as in the design
STEPS = 144


def hhmm(i: int) -> str:
    return f'{i // 6:02d}:{i % 6 * 10:02d}'


def _power_color(p: float) -> str:
    if p is None or np.isnan(p):
        return '#a5b2bf'
    return ui.POWER_SCALE[min(3, max(0, int(p / RATED_MW * 4)))]


def _toggle_play():
    st.session_state.wm_playing = not st.session_state.get('wm_playing', False)


def render(sel, df):
    playing = st.session_state.get('wm_playing', False)
    st.fragment(run_every=0.8 if playing else None)(_player)(sel, df, playing)


def _player(sel, df, playing):
    day_key, t_key = f'wm_day_{sel.year}_{sel.start}_{sel.end}', 'wm_t'
    if playing and t_key in st.session_state:
        st.session_state[t_key] = (st.session_state[t_key] + 1) % STEPS

    c1, c2, c3, c4, c5, c6 = st.columns([160, 96, 64, 352, 40, 344], vertical_alignment='center')
    day = c1.date_input('Playback date', sel.start, min_value=sel.start, max_value=sel.end, key=day_key,
                        format='DD.MM.YYYY')
    if c2.button('❚❚  Pause' if playing else '▶  Play', key='wm_play', on_click=_toggle_play, width='stretch'):
        st.rerun()  # re-register the fragment with or without its timer
    t = st.session_state.get(t_key, 86)
    with c3:
        st.html(f'<div style="font-weight:600;font-size:12px;line-height:18px;color:{ui.INK};white-space:nowrap">'
                f'{hhmm(t)} UTC</div><div class="k-tiny" style="font-size:9px;margin-top:8px">00:00</div>')
    with c4:
        default = {} if t_key in st.session_state else {'value': t}
        t = st.select_slider('Time', options=list(range(STEPS)), format_func=hhmm, key=t_key, **default)
    with c5:
        st.html('<div class="k-tiny" style="font-size:9px;margin-top:26px">23:50</div>')
    with c6:
        ui.hint('Interval: 10 min')

    data = one_day(df, day)
    if data.empty:
        ui.empty_state('No data for this day', 'Pick another playback date.')
        return
    tt = data.timestamp.dt.hour * 6 + data.timestamp.dt.minute // 10
    now = data[tt == t].set_index('turbine')
    turbines = list(sel.turbines)

    # The selected turbine comes from a click on the map (Plotly point selection).
    points = (st.session_state.get('wm_map') or {}).get('selection', {}).get('points', [])
    if points and points[0].get('customdata') is not None:
        cd = points[0]['customdata']
        st.session_state.wm_selected = int(cd[0] if isinstance(cd, list) else cd)
    selected = st.session_state.get('wm_selected', turbines[0])
    if selected not in turbines:
        selected = turbines[0]

    meta = turbine_table()
    pos, px_per_m = project(meta, MAP_W, MAP_H, 110, 95)
    direction = now.direction_deg.dropna()
    wind_from = float(np.degrees(np.arctan2(np.sin(np.radians(direction)).mean(),
                                            np.cos(np.radians(direction)).mean())) % 360) if len(direction) else None

    left, right = st.columns([744, 368])
    with left, st.container(key='card_wm_map', height=620):
        ui.card_head('Live spatial view', 'Kelmarsh, Northamptonshire · illustrative terrain, turbines at true '
                     'positions')
        ui.chart(_map(now, turbines, selected, pos, px_per_m, wind_from), key='wm_map', on_select='rerun',
                 selection_mode='points')
        wind_txt = f'Wind from {compass(wind_from)} · {wind_from:.0f}°' if wind_from is not None else \
            'Wind direction unavailable'
        arrow = f'<span style="display:inline-block;transform:rotate({(wind_from or 0) + 180 - 45:.0f}deg)">↗</span>'
        swatches = ''.join(f'<i style="display:inline-block;width:48px;height:10px;background:{c}"></i>'
                           for c in ui.POWER_SCALE)
        st.html(f'<div style="display:flex;align-items:flex-start;gap:0;margin-top:6px">'
                f'<div style="width:110px;font-weight:600;font-size:10px;color:{ui.MUTED}">POWER · MW</div>'
                f'<div><div style="display:flex">{swatches}</div><div style="display:flex;justify-content:space-between;'
                f'font-size:9px;color:{ui.MUTED};width:192px"><span>0</span><span>2.05</span></div></div>'
                f'<div class="k-small" style="margin-left:136px">{arrow}  {wind_txt}</div></div>')

    with right, st.container(key='card_wm_turbine', height=620):
        _turbine_panel(data, tt, now, selected, t, day)


def _map(now, turbines, selected, pos, px_per_m, wind_from):
    fig = go.Figure()
    xs, ys, colors, text_colors, ids = [], [], [], [], []
    labels = []
    for tid in turbines:
        x, y = pos[tid]
        p = now.power_mw.get(tid, np.nan)
        xs.append(x), ys.append(MAP_H - y), ids.append(tid)
        colors.append(ui.TEAL_DARK if tid == selected else _power_color(p))
        text_colors.append('white' if tid == selected else ui.INK)
        value = '—' if p is None or np.isnan(p) else f'{p:.2f}'
        labels.append(dict(x=x, y=MAP_H - y - 25, text=f'K{tid} · {value} MW', showarrow=False,
                           font=dict(size=10, color=ui.INK, weight=500)))
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode='markers+text', text=[str(i) for i in ids], customdata=ids,
        textfont=dict(size=12, color=text_colors, weight=600),
        marker=dict(size=30, color=colors, line=dict(color='white', width=3)),
        selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
        hovertemplate='Kelmarsh %{customdata}<extra></extra>'))
    arrows = []
    for tid in turbines:  # each turbine's own measured direction, the fleet mean where it is missing
        wd = now.direction_deg.get(tid, np.nan)
        wd = wind_from if wd is None or np.isnan(wd) else wd
        if wd is None:
            continue
        b = math.radians((wd + 180) % 360)  # downwind bearing
        dx, dy = math.sin(b), math.cos(b)
        cx, cy = pos[tid][0] + ARROW_OFFSET[0], MAP_H - pos[tid][1] - ARROW_OFFSET[1]
        arrows.append(dict(x=cx + 12 * dx, y=cy + 12 * dy, ax=-24 * dx, ay=24 * dy, xref='x', yref='y', text='',
                           showarrow=True, arrowhead=2, arrowsize=1.2, arrowwidth=1.6, arrowcolor='#648d97'))
    bar = 200 * px_per_m  # 200 m scale bar
    fig.update_layout(
        images=[dict(source=TERRAIN, xref='x', yref='y', x=0, y=MAP_H, sizex=MAP_W, sizey=MAP_H, sizing='stretch',
                     layer='below', xanchor='left', yanchor='top')],
        shapes=[dict(type='line', x0=20, x1=20 + bar, y0=24, y1=24, line=dict(color=ui.MUTED, width=2))],
        annotations=labels + arrows + [
            dict(x=MAP_W - 40, y=MAP_H - 30, text='<b>N ↑</b>', showarrow=False, font=dict(size=14, color=ui.INK)),
            dict(x=20, y=34, text='200 m', showarrow=False, xanchor='left', font=dict(size=10, color=ui.MUTED))],
        dragmode=False, clickmode='event+select')
    ui.base_layout(fig, MAP_H, margin=dict(l=0, r=0, t=0, b=0))
    fig.update_xaxes(range=[0, MAP_W], visible=False, fixedrange=True)
    fig.update_yaxes(range=[0, MAP_H], visible=False, fixedrange=True, scaleanchor='x')
    return fig


def _turbine_panel(data, tt, now, selected, t, day):
    r = now.loc[selected] if selected in now.index else None
    p = None if r is None else r.power_mw
    status = 'No data' if r is None else r.status
    value = '—' if p is None or np.isnan(p) else f'{p:.2f}'
    share = '' if p is None or np.isnan(p) else f'{100 * p / RATED_MW:.1f}% of rated power'

    def row(label, val, color=ui.INK):
        return (f'<div style="display:flex;font-size:12px;line-height:18px;padding:8.5px 0">'
                f'<span style="width:218px;color:{ui.MUTED}">{label}</span>'
                f'<span style="font-weight:500;color:{color}">{val}</span></div>')

    def fmt(v, spec, unit):
        return '—' if v is None or np.isnan(v) else f'{v:{spec}}{unit}'

    wd = None if r is None else r.direction_deg
    quality = 'Missing' if p is None or np.isnan(p) else 'Valid'
    ui.card_head(f'Kelmarsh {selected}', 'Selected turbine  /  2.05 MW rated')
    st.html(f'<div style="margin-top:12px">{ui.chip(status)}</div>'
            f'<div style="display:flex;align-items:baseline;gap:24px;margin-top:20px">'
            f'<span style="font-weight:600;font-size:40px;line-height:48px;color:{ui.INK}">{value}</span>'
            f'<span style="font-size:14px;color:{ui.MUTED}">MW</span></div>'
            f'<div class="k-small" style="font-size:12px;margin-top:4px">{share}</div><div class="k-rule" '
            f'style="margin:20px 0 10px"></div>'
            + row('Wind speed', fmt(None if r is None else r.wind_ms, '.1f', ' m/s'))
            + row('Wind direction', '—' if wd is None or np.isnan(wd) else f'{wd:.0f}° {compass(wd)}')
            + row('Rotor speed', fmt(None if r is None else r.rpm, '.1f', ' rpm'))
            + row('Data quality', quality, ui.GREEN if quality == 'Valid' else ui.AMBER)
            + f'<div style="font-weight:600;font-size:12px;color:{ui.INK};margin-top:30px">Power · previous 6 hours</div>')
    hist = data[(data.turbine == selected) & (tt <= t) & (tt > t - 37)]
    fig = go.Figure(go.Scatter(x=hist.timestamp, y=hist.power_mw, mode='lines', line=dict(color=ui.TEAL, width=2),
                               hovertemplate='%{x|%H:%M}: %{y:.2f} MW<extra></extra>', connectgaps=False))
    ui.base_layout(fig, 150, margin=dict(l=4, r=18, t=22, b=4), annotations=[ui.axis_title('MW', x=0.04)])
    fig.update_yaxes(range=[0, 2.1], tickvals=[0, .5, 1, 1.5, 2], tickformat='.1f')
    if len(hist):
        fig.update_xaxes(tickformat='%H:%M', tickvals=[hist.timestamp.min(), hist.timestamp.max()])
    ui.chart(fig, key='wm_history')
    st.html(f'<div class="k-tiny">10-minute record · {day:%d %b %Y}, {hhmm(t)} UTC</div>')
