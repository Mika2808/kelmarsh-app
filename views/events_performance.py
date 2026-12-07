import plotly.graph_objects as go
import streamlit as st

from components.ui import STATE_COLORS, chart, title
from kelmarsh.constants import STATES
from kelmarsh.metrics import event_summary

NAME = 'Events & Performance'
DESCRIPTION = 'Investigate downtime, operational events and data integrity.'


def _state_colorscale():
    """Discrete colorscale: one solid band per state code 0..5."""
    n = len(STATE_COLORS)
    scale = []
    for j, c in enumerate(STATE_COLORS):
        scale.extend([[j / n, c], [(j + 1) / n, c]])
    return scale


def render(sel, df):
    day = st.date_input('Timeline date', sel.start, min_value=sel.start, max_value=sel.end,
                        key=f'events_{sel.year}_{sel.start}_{sel.end}')
    with st.container(border=True):
        title('Turbine event timeline', 'State by 10-minute interval · UTC')
        d = df[df.timestamp.dt.date == day]
        p = d.pivot(index='turbine', columns='timestamp', values='status')
        z = p.apply(lambda col: col.map(dict(zip(STATES, range(len(STATES)), strict=True))))
        fig = go.Figure(go.Heatmap(
            z=z.to_numpy(), x=p.columns, y=['Kelmarsh ' + str(i) for i in p.index], text=p.to_numpy(),
            colorscale=_state_colorscale(), zmin=-.5, zmax=len(STATES) - .5, showscale=False, ygap=8,
            hovertemplate='%{y}<br>%{x}<br>%{text}<extra></extra>',
        ))
        fig.update_yaxes(autorange='reversed')
        chart(fig, 250)

    left, right = st.columns([2, 1])
    with left, st.container(border=True):
        title('Event count and duration', 'Contiguous runs per turbine within selected range')
        st.dataframe(event_summary(df).round(2), width='stretch')
    with right, st.container(border=True):
        title('Data quality')
        valid = df.power_mw.notna().mean()
        st.metric('Completeness', f'{100 * valid:.1f}%')
        st.progress(float(valid))
        st.metric('Missing intervals', f'{df.power_mw.isna().sum():,}')
        st.caption('Share of 10-minute intervals with valid power (pipeline quality rules).')
