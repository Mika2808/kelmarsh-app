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

[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding:1.4rem .8rem}
[data-testid="stSidebar"] [role="radiogroup"]{gap:5px}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:10px 12px;border-radius:6px;min-height:42px}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#173f49}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{font-weight:650;color:white!important}
[data-testid="stSidebar"] [role="radiogroup"] label>div:first-child{position:absolute;opacity:0;width:1px}
[data-testid="stSidebar"] [data-baseweb="select"]>div,[data-testid="stSidebar"] input{background:#1b3045;color:#edf4f8;border-color:#263e52}
[data-testid="stSidebar"] [data-baseweb="select"] svg{fill:#b8cbd8}
[data-testid="stSidebar"] [data-baseweb="tag"]{background:#28485a;color:white}
[data-testid="stSidebar"] [data-testid="stDateInput"] input{color:#edf4f8}
[data-testid="stSidebar"] hr{border-color:#304457}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#91a9bc!important;font-size:11px}
.block-container{max-width:1600px;padding:3.2rem 1.8rem .6rem}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stVerticalBlock"][data-border="true"]{border:1px solid #dce5eb!important;border-radius:9px;background:#fff}
[data-testid="stMetricValue"]{font-size:30px;font-weight:650;color:#101f30}
[data-testid="stMetricLabel"] p{font-weight:600;color:#20384b}
[data-testid="stCaptionContainer"]{color:#637b8f}
[data-testid="stDataFrame"]{border-radius:6px;overflow:hidden}
.k-data-banner{background:#e5f1f0;color:#426b78;padding:9px 13px;border-radius:6px;font-size:12px;margin:6px 0 12px}
.k-data-banner strong{color:#008b87}
.k-footer{font-size:11px;color:#637b8f;border-top:1px solid #dce5eb;padding-top:10px;margin-top:8px}

/* Readable dashboard typography, scoped to native Streamlit content. */
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p{font-size:15px;line-height:1.45}
[data-testid="stMain"] [data-testid="stCaptionContainer"] p{font-size:14px!important;color:#536779!important;line-height:1.4}
[data-testid="stMain"] [data-testid="stWidgetLabel"] p{font-size:14px!important}
[data-testid="stMain"] [data-baseweb="select"],[data-testid="stMain"] input,[data-testid="stMain"] button{font-size:14px}
[data-testid="stMain"] [data-testid="stMetricLabel"] p{font-size:15px!important}
[data-testid="stMain"] .k-data-banner{font-size:14px;line-height:1.4}
[data-testid="stMain"] [data-testid="stVerticalBlock"]{gap:.65rem}
[data-testid="stMain"] .st-key-card_wm_compact{gap:.35rem}

/* Explicit type hierarchy: compact headings, readable supporting text. */
[data-testid="stMain"] h1{font-size:28px!important;line-height:1.2!important;font-weight:650!important}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p{font-size:17px!important;line-height:1.45}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p strong{font-size:inherit}
[data-testid="stMain"] [data-testid="stCaptionContainer"],[data-testid="stMain"] [data-testid="stCaptionContainer"] *{font-size:16px!important;color:#536779!important;line-height:1.4}
[data-testid="stMain"] [data-testid="stWidgetLabel"] *,[data-testid="stMain"] [data-baseweb="select"] *,[data-testid="stMain"] input,[data-testid="stMain"] button p{font-size:16px!important}
[data-testid="stMain"] [data-testid="stMetricLabel"] p{font-size:16px!important}
[data-testid="stMain"] [data-testid="stMetricValue"] *{font-size:28px!important}
[data-testid="stMain"] .k-data-banner{font-size:15px!important}
[data-testid="stMain"] .st-key-card_wm_compact{max-width:1190px;margin-inline:auto;width:100%}
[data-testid="stMain"] .st-key-card_wm_compact [data-testid="stDateInput"]{max-width:260px}
[data-testid="stMain"] .st-key-card_wm_compact [data-testid="stWidgetLabel"] *{font-size:14px!important}
[data-testid="stMain"] .st-key-wm_date_row [data-testid="stHorizontalBlock"]{align-items:center;gap:.65rem}
[data-testid="stMain"] .st-key-wm_date_row [data-testid="stMarkdownContainer"] p{margin:0;font-size:14px!important;font-weight:600;white-space:nowrap}
[data-testid="stMain"] .st-key-wm_date_row [data-testid="stDateInput"]{max-width:100%}
/* Match the multiselect's inline search field to its surrounding control. */
[data-testid="stSidebar"] [data-testid="stMultiSelect"] input{background:transparent!important;color:#101f30!important;caret-color:#101f30;border:0!important;box-shadow:none!important}
</style>'''


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def chart(fig: go.Figure, height: int = 300, bottom: int = 12, top: int = 12, legend: dict | None = None) -> None:
    """Render a Plotly figure in the dashboard style."""
    fig.update_layout(
        height=height, margin=dict(l=12, r=12, t=top, b=bottom), paper_bgcolor='white', plot_bgcolor='white',
        font=dict(color='#536779', size=16, family='Arial, sans-serif'), legend=legend if legend is not None else dict(orientation='h', y=1.04, x=1, xanchor='right', font=dict(size=15)), colorway=COLORWAY,
    )
    fig.update_polars(angularaxis=dict(tickfont=dict(size=14)), radialaxis=dict(tickfont=dict(size=14)))
    fig.update_xaxes(showgrid=False, zeroline=False, tickfont=dict(size=15), automargin=True)
    fig.update_yaxes(gridcolor='#E1E9EF', zeroline=False, tickfont=dict(size=15), automargin=True)
    st.plotly_chart(fig, width='stretch', theme=None, config={'displaylogo': False, 'displayModeBar': False})


def title(name: str, sub: str = '') -> None:
    """Card heading with an optional caption (use for units)."""
    st.markdown(f'**{name}**')
    if sub:
        st.caption(sub)
