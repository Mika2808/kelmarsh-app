"""Shared look: theme CSS, colours and chart/card helpers."""
import plotly.graph_objects as go
import streamlit as st

TEAL = '#008B87'
LIGHT = '#8BCBC3'
SEQUENTIAL = ['#E5F1ED', '#B8DDD6', '#7CC4B7', '#3AA99B', '#008B87']
COLORWAY = [TEAL, LIGHT, '#90A1B1', '#C34C4F', '#AC741B']
RED = '#C34C4F'
# Colours for kelmarsh.constants.STATES, same order.
STATE_COLORS = ['#B8DDD6', '#DCE5EB', '#CB963E', '#C34C4F', '#697B8B']

CSS = '''<style>
[data-testid="stSidebar"]{background:#101f30;color:#dce5eb}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,[data-testid="stSidebar"] label,
[data-testid="stSidebar"] label span{color:#dce5eb!important}
[data-testid="stSidebar"] [data-baseweb="select"]{color:#101f30}
[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"]{background:white;border-radius:8px}
[data-testid="stMetric"]{border:1px solid #dce5eb;padding:16px}
.block-container{padding-top:2rem;padding-bottom:2rem}h1{font-size:28px}h3{font-size:17px}
</style>'''


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def chart(fig: go.Figure, height: int = 300) -> None:
    """Render a Plotly figure in the dashboard style."""
    fig.update_layout(
        height=height, margin=dict(l=12, r=12, t=12, b=12), paper_bgcolor='white', plot_bgcolor='white',
        font=dict(color='#536779', size=12), legend=dict(orientation='h'), colorway=COLORWAY,
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor='#E1E9EF')
    st.plotly_chart(fig, width='stretch', config={'displaylogo': False, 'displayModeBar': False})


def title(name: str, sub: str = '') -> None:
    """Card heading with an optional caption (use for units)."""
    st.markdown(f'**{name}**')
    if sub:
        st.caption(sub)
