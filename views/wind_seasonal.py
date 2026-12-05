import plotly.graph_objects as go
import streamlit as st

from components import filters, ui
from components.data import power_curve, speed_histogram, wind_rose
from kelmarsh import selection
from kelmarsh.constants import RATED_MW, SEASONS
from kelmarsh.metrics import season_means

NAME = 'Wind & Seasonal'
DESCRIPTION = 'Understand the wind resource and turbine response.'
SEASON_LABELS = {'All seasons': None, 'Winter · DJF': 'DJF', 'Spring · MAM': 'MAM', 'Summer · JJA': 'JJA',
                 'Autumn · SON': 'SON'}
SPEED_LABELS = {'0-4': '0–4 m/s', '4-8': '4–8 m/s', '8+': '>8 m/s'}


def render(sel, df):
    periods, scopes = filters.periods(sel, months=False), filters.scopes(sel)
    c1, c2, c3, c4 = st.columns([176, 176, 176, 600], vertical_alignment='center')
    season = SEASON_LABELS[c1.selectbox('Season', list(SEASON_LABELS), key='ws_season')]
    scope = c2.selectbox('Turbines', list(scopes), key='ws_scope')
    period = c3.selectbox('Period', list(periods), key=f'ws_period_{sel.year}')
    with c4:
        ui.hint('Wind direction: meteorological convention')

    sub = filters.narrow(sel, scopes[scope], periods[period])
    months = tuple(SEASONS[season]) if season else tuple(range(1, 13))
    args = (sub.turbines, sub.start, sub.end, months)
    when = 'annual' if season is None and filters.is_full_year(sub) else (season or 'period')

    left, right = st.columns([440, 672])
    with left, st.container(key='card_ws_rose', height=300):
        ui.card_head('Wind rose', f'Direction of origin · {when} frequency')
        rose = wind_rose(*args)
        if rose.empty:
            ui.empty_state('No wind data', 'Try another season or period.')
        else:
            ui.chart(_rose(rose), key='ws_rose')
    with right, st.container(key='card_ws_hist', height=300):
        ui.card_head('Wind speed distribution', 'Hub-height wind speed · 1 m/s bins')
        h = speed_histogram(*args)
        h = h[h.bin_from_ms < 25]
        colors = [ui.TEAL if 4 <= b < 8 else '#97cdc3' for b in h.bin_from_ms]
        fig = go.Figure(go.Bar(x=h.bin_from_ms + .5, y=h.pct, marker=dict(color=colors, cornerradius=2),
                               hovertemplate='%{x:.1f} m/s: %{y:.1f}%<extra></extra>'))
        ui.base_layout(fig, 212, bargap=.35, margin=dict(l=4, r=4, t=22, b=34),
                       annotations=[ui.axis_title('% of samples', x=.03),
                                    dict(text='Wind speed · m/s', xref='paper', yref='paper', x=.98, y=0, yanchor='top',
                                         yshift=-18, xanchor='right', showarrow=False, font=dict(size=10, color=ui.MUTED))])
        shown = h.bin_from_ms[h.pct >= .1]
        fig.update_xaxes(range=[-.5, max(17, float(shown.max() + 1.5)) if len(shown) else 17], dtick=4)
        ui.chart(fig, key='ws_hist')

    left, right = st.columns([672, 440])
    with left, st.container(key='card_ws_curve', height=304):
        names = filters.scopes(sub)
        ui.card_head('Power curve', f'{next(iter(names)) if len(sub.turbines) == 1 else _range(sub.turbines)} · '
                     'sampled 10-minute records')
        pc = power_curve(*args)
        fig = go.Figure(go.Scattergl(x=pc.wind_speed_ms, y=pc.power_mw, mode='markers',
                                     marker=dict(size=4, color='#8ccbc9', opacity=.8),
                                     hovertemplate='%{x:.1f} m/s · %{y:.2f} MW<extra></extra>'))
        fig.add_hline(y=RATED_MW, line_dash='dash', line_color=ui.RED, line_width=1.5)
        ui.base_layout(fig, 216, margin=dict(l=4, r=4, t=22, b=34), annotations=[
            ui.axis_title('Power · MW', x=.03),
            dict(text='Rated power · 2.05 MW', xref='paper', yref='paper', x=.93, y=1, xanchor='right',
                 yanchor='bottom', showarrow=False, font=dict(size=10, color=ui.RED)),
            dict(text='Wind speed · m/s', xref='paper', yref='paper', x=.93, y=0, yanchor='top', yshift=-18, xanchor='right',
                 showarrow=False, font=dict(size=10, color=ui.MUTED))])
        fig.update_xaxes(range=[0, 24.5], dtick=4)
        fig.update_yaxes(range=[-.05, 2.4], tickvals=[0, .6, 1.2, 1.8, 2.4], tickformat='.1f')
        ui.chart(fig, key='ws_curve')
    with right, st.container(key='card_ws_profile', height=304):
        d = selection.apply(df, filters.narrow(sel, sub.turbines, (sel.start, sel.end)))
        m = d.set_index('timestamp').wind_ms.resample('MS').mean()
        ui.card_head('Monthly wind profile', f'Mean wind speed · {"all" if len(sub.turbines) == 6 else "selected"} '
                     'turbines')
        fig = go.Figure(go.Scatter(x=m.index, y=m, mode='lines+markers', line=dict(color=ui.TEAL, width=2),
                                   marker=dict(size=6), hovertemplate='%{x|%B}: %{y:.1f} m/s<extra></extra>'))
        ui.base_layout(fig, 190, margin=dict(l=4, r=4, t=22, b=4), annotations=[ui.axis_title('m/s', x=.04)])
        fig.update_xaxes(tickvals=m.index, ticktext=[f'{i:%b}'[0] for i in m.index])
        fig.update_yaxes(rangemode='tozero')
        ui.chart(fig, key='ws_profile')
        s = season_means(d)
        st.html('<div class="k-tiny">' + '  ·  '.join(f'{k} {v:.1f}' for k, v in s.items() if v == v)
                + ' m/s</div>')


def _range(turbines) -> str:
    ids = sorted(turbines)
    if ids == list(range(ids[0], ids[-1] + 1)) and len(ids) > 1:
        return f'Kelmarsh {ids[0]}–{ids[-1]}'
    return 'Kelmarsh ' + ', '.join(map(str, ids))


def _rose(rose):
    total = rose.groupby('center_deg').pct.sum()
    top = float(max(5, -(-total.max() // 5) * 5))  # outer ring, rounded up to 5 %
    fig = go.Figure()
    for cls in ['0-4', '4-8', '8+']:
        r = rose[rose.speed_class == cls]
        fig.add_trace(go.Barpolar(r=r.pct, theta=r.center_deg, width=20, name=SPEED_LABELS[cls],
                                  marker=dict(color=ui.SPEED_COLORS[cls], line=dict(width=0)),
                                  hovertemplate=f'%{{theta}}° · {SPEED_LABELS[cls]}: %{{r:.1f}}%<extra></extra>'))
    ui.base_layout(fig, 226, margin=dict(l=30, r=120, t=18, b=18), showlegend=True,
                   legend=dict(x=1.12, y=.75, font=dict(size=10, color=ui.MUTED), itemwidth=30))
    fig.update_layout(polar=dict(
        bgcolor='white', barmode='stack',
        angularaxis=dict(direction='clockwise', rotation=90, tickvals=[0, 90, 180, 270], ticktext=['N', 'E', 'S', 'W'],
                         ticks='', showline=True,
                         gridcolor=ui.LINE, linecolor=ui.LINE, tickfont=dict(size=10, color=ui.MUTED)),
        radialaxis=dict(gridcolor=ui.LINE, range=[0, top], tickvals=[top / 2, top], ticktext=['', f'{top:g}%'],
                        angle=60, tickangle=0, tickfont=dict(size=8, color=ui.MUTED), ticks='', showline=False)))
    return fig
