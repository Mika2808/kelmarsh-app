from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import LIGHT, RED, TEAL, SEQUENTIAL, chart, title
from kelmarsh.constants import RATED_MW, SEASONS
from kelmarsh.metrics import wind_rose

NAME = 'Wind & Seasonal'
DESCRIPTION = 'Understand the wind resource and turbine response.'


def render(sel, df):
    c1, c2, c3, c4 = st.columns([1, 1, 1, 2])
    season = c1.selectbox('Season', ['All seasons', *SEASONS], label_visibility='collapsed')
    turbines = list(sel.turbines)
    turbine = c2.selectbox('Turbines', [None, *turbines],
                           format_func=lambda t: f'All {len(turbines)} turbines' if t is None else f'Kelmarsh {t}',
                           label_visibility='collapsed', key=f'wind_turbine_{turbines}')
    months = list(pd.period_range(sel.start, sel.end, freq='M'))
    full_year = sel.start.month == 1 and sel.start.day == 1 and sel.end.month == 12 and sel.end.day == 31
    period = c3.selectbox('Period', [None, *months],
                          format_func=lambda m: (f'Full year · {sel.year}' if full_year else 'Selected date range')
                          if m is None else m.strftime('%B %Y'),
                          label_visibility='collapsed', key=f'wind_period_{sel.start}_{sel.end}')
    c4.caption('Wind direction: meteorological convention')
    d = df
    if turbine is not None:
        d = d[d.turbine == turbine]
    if period is not None:
        d = d[(d.timestamp.dt.year == period.year) & (d.timestamp.dt.month == period.month)]
    if season != 'All seasons':
        d = d[d.timestamp.dt.month.isin(SEASONS[season])]
    if d.empty:
        st.info('No records match these filters. Choose another period, season or turbine.')
        return

    left, right = st.columns([2, 3])
    with left, st.container(border=True):
        title('Wind rose')
        fig = go.Figure()
        legend_items = []
        for i, (band, h) in enumerate(wind_rose(d).groupby('speed', observed=True)):
            color = SEQUENTIAL[min(i + 1, len(SEQUENTIAL)-1)]
            fig.add_trace(go.Barpolar(r=h.pct, theta=h.sector, width=21, name=str(band),
                                      marker_color=color, marker_line_color='white', marker_line_width=.7,
                                      showlegend=False))
            legend_items.append(
                f'<span style="display:inline-flex;align-items:center;gap:4px;white-space:nowrap">'
                f'<i style="width:11px;height:11px;background:{color};display:inline-block"></i>'
                f'{escape(str(band))}</span>')
        st.html('<div style="display:flex;align-items:center;justify-content:space-between;'
                'flex-wrap:wrap;gap:6px 12px;color:#536779;font-size:13px;line-height:1.4">'
                '<span>Direction of origin · frequency</span>'
                '<span style="display:inline-flex;flex-wrap:wrap;gap:10px">'
                + ''.join(legend_items) + '</span></div>')
        fig.update_layout(showlegend=False, polar=dict(
            angularaxis=dict(direction='clockwise', rotation=90),
            bgcolor='white', radialaxis=dict(ticksuffix='%', gridcolor='#E1E9EF',
                                             nticks=5, angle=0, tickangle=0)))
        chart(fig, 350, top=38, bottom=38)
    with right, st.container(border=True):
        title('Wind speed distribution', 'Hub-height wind speed · 1 m/s bins')
        # Explicit one-metre bins; normalize by the number of valid wind samples.
        speeds = d.wind_ms.dropna().to_numpy(dtype=float)
        speeds = speeds[np.isfinite(speeds) & (speeds >= 0)]
        if len(speeds):
            upper = max(1, int(np.floor(speeds.max())) + 1)
            edges = np.arange(upper + 1)
            counts, _ = np.histogram(speeds, bins=edges)
            pct = counts * 100.0 / len(speeds)
            centers = edges[:-1] + .5
            colors = [TEAL if 4 <= x < 8 else LIGHT for x in centers]
            fig = go.Figure(go.Bar(x=centers, y=pct, width=.66, marker_color=colors,
                                   customdata=np.column_stack((edges[:-1], edges[1:], counts)),
                                   hovertemplate='%{customdata[0]:.0f}–%{customdata[1]:.0f} m/s<br>%{y:.2f}% of samples<br>%{customdata[2]:,.0f} records<extra></extra>'))
            fig.update_xaxes(title_text='Wind speed · m/s', rangemode='tozero', dtick=4)
            fig.update_yaxes(title_text='% of samples', rangemode='tozero')
            chart(fig, 350, bottom=42, top=24)
        else:
            st.info('No valid wind-speed measurements in this selection.')


    left, right = st.columns([3, 2])
    with left, st.container(border=True):
        title('Power curve', 'Sampled 10-minute records')
        v = d.dropna(subset=['wind_ms', 'power_mw'])
        v = v.sample(min(5000, len(v)), random_state=42)
        fig = go.Figure(go.Scattergl(x=v.wind_ms, y=v.power_mw, mode='markers',
                                     marker=dict(size=3, color=LIGHT, opacity=.55)))
        fig.add_hline(y=RATED_MW, line_dash='dash', line_color=RED, annotation_text=f'Rated power · {RATED_MW:.2f} MW', annotation_font_color=RED)
        chart(fig, 290)
    with right, st.container(border=True):
        title('Monthly wind profile', 'Mean wind speed')
        m = d.set_index('timestamp').wind_ms.resample('MS').mean()
        chart(go.Figure(go.Scatter(x=m.index.strftime('%b'), y=m, mode='lines+markers', line=dict(color=TEAL, width=2), marker=dict(size=5))), 290)
