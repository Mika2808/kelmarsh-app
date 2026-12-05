import plotly.graph_objects as go
import streamlit as st

from components.ui import SEQUENTIAL, TEAL, chart, title
from kelmarsh.metrics import calendar_matrix, resample_energy

NAME = 'Historical Analysis'
DESCRIPTION = 'Identify long-term trends and seasonal patterns.'
FREQ = {'Daily': 'D', 'Monthly': 'MS', 'Yearly': 'YS'}


def render(sel, df):
    resolution = st.radio('Aggregation', list(FREQ), index=1, horizontal=True)
    with st.container(border=True):
        title('Energy through time', 'Net energy · MWh')
        m = resample_energy(df, FREQ[resolution])
        chart(go.Figure(go.Scatter(x=m.index, y=m, mode='lines+markers', line_color=TEAL)), 300)
    with st.container(border=True):
        title('Daily generation calendar', 'Net energy · MWh/day')
        z = calendar_matrix(resample_energy(df, 'D'))
        fig = go.Figure(go.Heatmap(
            z=z, x=list(range(1, z.shape[1] + 1)), y=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            colorscale=SEQUENTIAL, xgap=3, ygap=3, hovertemplate='Week %{x} · %{y}<br>%{z:.1f} MWh<extra></extra>',
        ))
        chart(fig.update_yaxes(autorange='reversed'), 240)
