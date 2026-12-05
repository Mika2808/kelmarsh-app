import plotly.graph_objects as go
import streamlit as st

from components.ui import LIGHT, RED, TEAL, chart, title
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
        title('Wind rose', 'Direction of origin · frequency')
        fig = go.Figure()
        for band, h in wind_rose(d).groupby('speed', observed=True):
            fig.add_trace(go.Barpolar(r=h.pct, theta=h.sector, width=21, name=str(band)))
        fig.update_layout(polar=dict(angularaxis=dict(direction='clockwise', rotation=90),
                                     radialaxis=dict(ticksuffix='%')))
        chart(fig, 310)
    with right, st.container(border=True):
        title('Wind speed distribution', 'Hub-height wind speed · 1 m/s bins')
        chart(go.Figure(go.Histogram(x=d.wind_ms, xbins=dict(start=0, end=30, size=1), histnorm='percent',
                                     marker_color=TEAL)), 310)

    left, right = st.columns([3, 2])
    with left, st.container(border=True):
        title('Power curve', 'Sampled 10-minute records')
        v = d.dropna(subset=['wind_ms', 'power_mw'])
        v = v.sample(min(5000, len(v)), random_state=42)
        fig = go.Figure(go.Scattergl(x=v.wind_ms, y=v.power_mw, mode='markers',
                                     marker=dict(size=3, color=LIGHT, opacity=.55)))
        fig.add_hline(y=RATED_MW, line_dash='dash', line_color=RED)
        chart(fig, 290)
    with right, st.container(border=True):
        title('Monthly wind profile', 'Mean wind speed')
        m = d.set_index('timestamp').wind_ms.resample('MS').mean()
        chart(go.Figure(go.Scatter(x=m.index, y=m, mode='lines+markers', line_color=TEAL)), 290)
