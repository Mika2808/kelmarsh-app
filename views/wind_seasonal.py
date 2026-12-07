from html import escape

import plotly.graph_objects as go
import streamlit as st

from components.ui import LIGHT, RED, TEAL, SEQUENTIAL, chart, title
from kelmarsh.constants import RATED_MW, SEASONS
from kelmarsh.metrics import wind_rose

NAME = 'Wind & Seasonal'
DESCRIPTION = 'Understand the wind resource and turbine response.'


def render(sel, df):
    season = st.selectbox('Season', ['All seasons', *SEASONS])
    d = df if season == 'All seasons' else df[df.timestamp.dt.month.isin(SEASONS[season])]
    if d.empty:
        st.warning('No data in this season.')
        st.stop()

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
        chart(go.Figure(go.Histogram(x=d.wind_ms, xbins=dict(start=0, end=30, size=1), histnorm='percent',
                                     marker_color=TEAL)), 350)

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
