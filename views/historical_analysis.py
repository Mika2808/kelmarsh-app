import plotly.graph_objects as go
import streamlit as st

from components.ui import SEQUENTIAL, TEAL, chart, title
from kelmarsh.metrics import calendar_matrix, resample_energy

NAME = 'Historical Analysis'
DESCRIPTION = 'Identify long-term trends and seasonal patterns.'
FREQ = {'Daily': 'D', 'Monthly': 'MS', 'Yearly': 'YS'}


def render(sel, df):
    resolution = st.segmented_control('Aggregation', list(FREQ), default='Monthly', selection_mode='single', label_visibility='collapsed') or 'Monthly'
    with st.container(border=True):
        title('Energy through time', 'Net energy · MWh')
        m = resample_energy(df, FREQ[resolution])
        chart(go.Figure(go.Scatter(x=m.index, y=m, mode='lines+markers', line=dict(color=TEAL, width=2), marker=dict(size=5))), 290)
    with st.container(border=True):
        title('Daily generation calendar', 'Net energy · MWh/day')
        z = calendar_matrix(resample_energy(df, 'D'))
        fig = go.Figure(go.Heatmap(
            z=z, x=list(range(1, z.shape[1] + 1)), y=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            colorscale=SEQUENTIAL, xgap=3, ygap=3, colorbar=dict(orientation='h', thickness=9, len=.25, y=-.43, yanchor='top', tickfont=dict(size=13)), hovertemplate='Week %{x} · %{y}<br>%{z:.1f} MWh<extra></extra>',
        ))
        fig.update_xaxes(tickmode='array', tickvals=list(range(1, z.shape[1] + 1, 4)), title=dict(text='Week of year', standoff=5))
        chart(fig.update_yaxes(autorange='reversed', showgrid=False, scaleanchor=None), 290, bottom=105)
