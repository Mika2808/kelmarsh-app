import plotly.graph_objects as go
import streamlit as st

from components.ui import BLUE, SEQUENTIAL, chart, sheet, title
from kelmarsh.metrics import calendar_matrix, resample_energy

NAME = 'Historical Analysis'
DESCRIPTION = 'Identify long-term trends and seasonal patterns.'
FREQ = {'Daily': 'D', 'Monthly': 'MS', 'Yearly': 'YS'}
HOVER_DATE = {'Daily': '%d %b %Y', 'Monthly': '%B %Y', 'Yearly': '%Y'}


def render(sel, df):
    resolution = st.segmented_control('Aggregation', list(FREQ), default='Monthly', selection_mode='single',
                                      label_visibility='collapsed') or 'Monthly'
    with sheet('ha-energy', 330):
        title('Energy through time', f'Net energy, MWh. {resolution} totals.')
        m = resample_energy(df, FREQ[resolution])
        fig = go.Figure(go.Scatter(
            x=m.index, y=m, mode='lines+markers' if len(m) <= 60 else 'lines', name='Net energy',
            line=dict(color=BLUE), marker=dict(size=8, color=BLUE),
            fill='tozeroy', fillcolor='rgba(46,111,158,.10)',
            hovertemplate='<b>%{y:,.0f} MWh</b><extra></extra>'))
        fig.update_xaxes(hoverformat=HOVER_DATE[resolution])
        fig.update_yaxes(title_text='Energy (MWh)', rangemode='tozero')
        chart(fig, 260)
    with sheet('ha-calendar', 330):
        title('Daily generation calendar', 'Net energy, MWh per day. Darker is more.')
        z = calendar_matrix(resample_energy(df, 'D'))
        fig = go.Figure(go.Heatmap(
            z=z, x=list(range(1, z.shape[1] + 1)), y=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            colorscale=SEQUENTIAL, xgap=2, ygap=2,
            colorbar=dict(thickness=10, len=1, outlinewidth=0, title=dict(text='MWh', side='top', font=dict(size=12)),
                          tickfont=dict(size=12)),
            hovertemplate='Week %{x}, %{y}<br><b>%{z:,.1f} MWh</b><extra></extra>',
        ))
        fig.update_xaxes(tickmode='array', tickvals=list(range(1, z.shape[1] + 1, 4)),
                         title=dict(text='Week of year', standoff=6))
        chart(fig.update_yaxes(autorange='reversed', showgrid=False, scaleanchor=None), 260)
