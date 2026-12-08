from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import BLUE, LIGHT, SEQUENTIAL, STORM, chart, sheet, title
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
    c4.caption('Wind direction uses the meteorological convention: where the wind comes from.')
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
    with left, sheet('ws-rose', 400, tall=True):
        fig = go.Figure()
        legend_items = []
        for i, (band, h) in enumerate(wind_rose(d).groupby('speed', observed=True)):
            color = SEQUENTIAL[min(i + 1, len(SEQUENTIAL)-1)]
            fig.add_trace(go.Barpolar(r=h.pct, theta=h.sector, width=21, name=str(band),
                                      marker_color=color, marker_line_color='white', marker_line_width=1.5,
                                      customdata=[str(band)] * len(h), showlegend=False,
                                      hovertemplate='From %{theta}°, %{customdata}<br><b>%{r:.1f}% of time</b>'
                                                    '<extra></extra>'))
            legend_items.append(f'<span><i class="k-swatch" style="background:{color}"></i>{escape(str(band))}</span>')
        title('Wind rose', 'Direction the wind comes from, % of time',
              '<div class="k-legend" style="justify-content:flex-start">' + ''.join(legend_items) + '</div>')
        compass = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
        fig.update_layout(showlegend=False, polar=dict(
            angularaxis=dict(direction='clockwise', rotation=90, tickmode='array',
                             tickvals=list(range(0, 360, 45)), ticktext=compass),
            bgcolor='white', radialaxis=dict(ticksuffix='%', nticks=4, angle=-45, tickangle=-45, showline=False)))
        chart(fig, 330, top=22, bottom=22)
    with right, sheet('ws-speed', 400, tall=True):
        title('Wind speed distribution', 'Hub-height wind speed, 1 m/s bins. 4–8 m/s highlighted.')
        # Explicit one-metre bins; normalize by the number of valid wind samples.
        speeds = d.wind_ms.dropna().to_numpy(dtype=float)
        speeds = speeds[np.isfinite(speeds) & (speeds >= 0)]
        if len(speeds):
            upper = max(1, int(np.floor(speeds.max())) + 1)
            edges = np.arange(upper + 1)
            counts, _ = np.histogram(speeds, bins=edges)
            pct = counts * 100.0 / len(speeds)
            centers = edges[:-1] + .5
            colors = [BLUE if 4 <= x < 8 else LIGHT for x in centers]
            fig = go.Figure(go.Bar(x=centers, y=pct, width=.78, marker_color=colors,
                                   customdata=np.column_stack((edges[:-1], edges[1:], counts)),
                                   hovertemplate='%{customdata[0]:.0f}–%{customdata[1]:.0f} m/s'
                                                 '<br><b>%{y:.2f}% of samples</b>'
                                                 '<br>%{customdata[2]:,.0f} records<extra></extra>'))
            fig.update_xaxes(title_text='Wind speed (m/s)', rangemode='tozero', dtick=4)
            fig.update_yaxes(title_text='Share of samples (%)', rangemode='tozero')
            chart(fig, 330)
        else:
            st.info('No valid wind-speed measurements in this selection.')


    left, right = st.columns([3, 2])
    with left, sheet('ws-curve', 330):
        title('Power curve', 'Up to 5,000 sampled 10-minute records')
        v = d.dropna(subset=['wind_ms', 'power_mw'])
        v = v.sample(min(5000, len(v)), random_state=42)
        fig = go.Figure(go.Scattergl(x=v.wind_ms, y=v.power_mw, mode='markers',
                                     marker=dict(size=4, color=BLUE, opacity=.25),
                                     hovertemplate='%{x:.1f} m/s<br><b>%{y:.2f} MW</b><extra></extra>'))
        fig.add_hline(y=RATED_MW, line_dash='dash', line_color=STORM, line_width=1.2,
                      annotation_text=f'Rated power {RATED_MW:.2f} MW', annotation_font_color=STORM)
        fig.update_xaxes(title_text='Wind speed (m/s)')
        fig.update_yaxes(title_text='Power (MW)')
        chart(fig, 290)
    with right, sheet('ws-profile', 330):
        title('Monthly wind profile', 'Mean wind speed, m/s')
        m = d.set_index('timestamp').wind_ms.resample('MS').mean()
        fig = go.Figure(go.Scatter(x=m.index.strftime('%b'), y=m, mode='lines+markers',
                                   line=dict(color=BLUE), marker=dict(size=8, color=BLUE),
                                   hovertemplate='<b>%{y:.1f} m/s</b><extra></extra>'))
        chart(fig.update_yaxes(title_text='Wind speed (m/s)'), 290)
