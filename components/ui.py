"""Shared look from the Figma prototype (docs/design/): tokens, CSS and small HTML/Plotly helpers.

Static HTML is rendered with st.html. Values put into HTML are numbers or text from our own constants and
database labels, escaped with html.escape where they are free text.
"""
import html

import plotly.graph_objects as go
import streamlit as st

# Foundations (component sheet, 06).
NAVY = '#101f32'
INK = '#182b40'
MUTED = '#627488'
TEAL = '#008d87'
TEAL_DARK = '#006a65'
GREEN = '#25866a'
AMBER = '#a36b16'
RED = '#c55050'
GREY = '#8999aa'
LINE = '#e5ebf0'
BORDER = '#dee6ed'
PAGE = '#f4f7fa'
TEAL_SOFT = '#e7f2f2'

BAR = '#6abdb5'         # monthly energy bars
BAR_LIGHT = '#8ac9c0'   # ranking bars
REFERENCE = '#a9b6c4'   # previous-year reference line
SCALE = ['#ebf4f1', '#bddfd5', '#83c8b8', '#43ad99', TEAL]  # 5-step sequential (calendar, heatmap)
POWER_SCALE = ['#d7e5dc', '#a0c6b3', '#46a79b', '#007e79']  # wind map markers, 0..2.05 MW
SPEED_COLORS = {'0-4': '#bce0d7', '4-8': '#60b6a6', '8+': TEAL}

# Turbine states: timeline bar colour, chip background, chip text/dot colour.
STATE_STYLE = {
    'Generating': ('#b9d9ce', '#e5f4f1', GREEN),
    'Idle': ('#dce5eb', '#edf1f4', MUTED),
    'Curtailed': ('#cc973f', '#fff1d8', AMBER),
    'Fault': (RED, '#fbe8e8', RED),
    'No data': ('#a5b2bf', '#e8edf1', MUTED),
}
EVENT_COLORS = {'curtailment': '#cc973f', 'grid_outage': RED, 'turbine_fault': RED, 'maintenance': '#a5b2bf'}

CSS = f'''<style>
/* ---------- shell ---------- */
[data-testid="stHeader"] {{ display: none; }}
[data-testid="stMainBlockContainer"] {{ padding: 32px 32px 20px; max-width: none; }}
[data-testid="stMain"] [data-testid="stVerticalBlock"] {{ gap: 16px; }}
[data-testid="stSidebar"] {{ width: 248px !important; min-width: 248px !important; max-width: 248px !important; }}
[data-testid="stSidebarHeader"] {{ display: none; }}
[data-testid="stSidebarContent"] {{ padding: 0; }}
[data-testid="stSidebarUserContent"] {{ padding: 32px 14px 24px; }}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap: 8px; }}
[data-testid="stSidebarResizeHandle"] {{ display: none; }}

/* ---------- sidebar ---------- */
.k-brand {{ font-weight: 700; font-size: 18px; line-height: 24px; color: #fff; white-space: pre; }}
.k-brand-sub {{ font-weight: 500; font-size: 10px; line-height: 16px; color: #9aaec1; letter-spacing: .02em; }}
.k-capacity {{ display: flex; gap: 8px; align-items: center; height: 44px; }}
.k-capacity b {{ font-weight: 600; font-size: 13px; color: #fff; }}
.k-capacity span {{ font-size: 12px; color: #9aaec1; white-space: pre; }}
.k-side-label {{ font-weight: 600; font-size: 10px; line-height: 16px; color: #7f95ab; letter-spacing: .02em; }}
[data-testid="stSidebar"] .k-field, [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
  font-weight: 500; font-size: 11px; color: #9baec2; }}
.k-side-divider {{ height: 1px; background: #2a3d51; margin: 8px 0; }}
.k-side-context {{ font-size: 11px; line-height: 17px; padding-top: 12px; }}
.k-side-context div:first-child {{ color: #b6c5d5; }}
.k-side-context div:last-child {{ color: #7f95ab; }}
.k-side-foot {{ font-weight: 500; font-size: 9px; line-height: 15px; color: #7289a0; margin-top: 56px; letter-spacing: .02em; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ font-weight: 500; font-size: 11px; color: #9baec2; }}
[data-testid="stSidebar"] [data-baseweb="select"] *, [data-testid="stSidebar"] button p {{ font-size: 12px; }}
[data-testid="stSidebar"] [data-testid="stPopover"] button {{ justify-content: space-between; background: #1b3046;
  border: 0; height: 36px; color: #f4f8fc; padding: 0 12px; }}
[data-testid="stSidebar"] [data-testid="stPopoverButton"] > div {{ width: 100%; justify-content: space-between; }}
[data-testid="stSidebar"] [data-testid="stPopoverButton"] > div > div:first-child {{ justify-content: flex-start; }}
[data-testid="stSidebar"] [data-testid="stPopoverButton"] p {{ white-space: nowrap; }}
/* page menu: radio restyled as navigation items */
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {{ gap: 8px; flex-direction: column; align-items: stretch; width: 100%; }}
[data-testid="stSidebar"] [data-testid="stRadio"], [data-testid="stSidebar"] [data-testid="stRadio"] > div {{ width: 100%; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] {{ display: flex; box-sizing: border-box; height: 44px; width: 100%; padding: 0 0 0 12px; margin: 0;
  border-radius: 6px; align-items: center; cursor: pointer; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) {{ display: none; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] p {{ font-size: 12px; color: #b6c5d5; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] strong {{ font-weight: 500; font-size: 11px; color: #7289a0;
  display: inline-block; width: 15px; margin-right: 12px; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:checked) {{ background: #153f4a; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:checked) p {{ color: #fff; font-weight: 600; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:checked) strong {{ color: #61d0c4; }}

[data-testid="stSliderThumbValue"] {{ display: none; }}
/* segmented control: separate buttons, selected one filled */
[data-testid="stButtonGroup"] [role="radiogroup"] {{ gap: 8px; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] {{ min-width: 84px; height: 36px;
  border-radius: 6px !important; border: 1px solid #d8e2ea !important; background: #fff; color: {INK}; margin: 0; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] {{
  background: {TEAL}; border-color: {TEAL} !important; color: #fff; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] p {{ color: #fff; }}

/* ---------- page heading, notice, footer ---------- */
.k-head {{ display: flex; justify-content: space-between; align-items: center; height: 56px; }}
.k-title {{ font-weight: 600; font-size: 28px; line-height: 34px; color: {INK}; }}
.k-desc {{ font-size: 12px; line-height: 18px; color: {MUTED}; margin-top: 2px; }}
.k-badge {{ background: #fff; border-radius: 20px; height: 28px; padding: 0 20px; display: flex; align-items: center;
  font-weight: 600; font-size: 10px; color: {TEAL}; white-space: pre; letter-spacing: .02em; }}
.k-notice {{ background: {TEAL_SOFT}; border-radius: 6px; height: 32px; display: flex; align-items: center; gap: 8px;
  padding-left: 12px; font-size: 11px; color: #4f737b; white-space: pre; }}
.k-notice b {{ font-weight: 600; color: {TEAL}; }}
.k-hint {{ font-size: 11px; line-height: 17px; color: {MUTED}; white-space: pre; }}
.k-foot {{ display: flex; justify-content: space-between; font-size: 10px; line-height: 16px; color: {MUTED};
  white-space: pre; margin-top: 4px; }}

/* ---------- cards ---------- */
[class*="st-key-card"] {{ background: #fff; border: 1px solid {BORDER}; border-radius: 8px; padding: 15px 19px 15px; }}
[class*="st-key-card"] [data-testid="stVerticalBlock"] {{ gap: 8px; }}
.k-card-head {{ display: flex; justify-content: space-between; align-items: flex-start; }}
.k-card-title {{ font-weight: 600; font-size: 14px; line-height: 20px; color: {INK}; }}
.k-card-sub {{ font-size: 11px; line-height: 17px; color: {MUTED}; margin-top: 4px; white-space: pre; }}
.k-pill {{ background: #e5f4f1; color: {TEAL}; border-radius: 12px; height: 24px; padding: 0 20px; display: flex;
  align-items: center; font-weight: 500; font-size: 10px; }}
.k-legend {{ display: flex; gap: 32px; font-size: 10px; color: {MUTED}; align-items: center; }}
.k-legend i {{ display: inline-block; vertical-align: middle; margin-right: 10px; }}
.k-rule {{ height: 1px; background: {LINE}; margin: 8px 0; }}
.k-eyebrow {{ font-weight: 600; font-size: 10px; line-height: 16px; color: {TEAL}; letter-spacing: .02em; }}
.k-small {{ font-size: 11px; line-height: 17px; color: {MUTED}; }}
.k-tiny {{ font-size: 10px; line-height: 16px; color: {MUTED}; }}

/* KPI */
.k-kpi {{ background: #fff; border: 1px solid {BORDER}; border-radius: 8px; height: 112px; padding: 15px 19px; }}
.k-kpi-label {{ font-weight: 600; font-size: 14px; line-height: 20px; color: {INK}; }}
.k-kpi-value {{ font-weight: 600; font-size: 28px; line-height: 34px; color: {INK}; margin-top: 2px; }}
.k-kpi-value span {{ font-weight: 400; font-size: 13px; color: {MUTED}; margin-left: 16px; }}
.k-kpi-delta {{ font-weight: 500; font-size: 10px; line-height: 16px; margin-top: 8px; }}

/* tables */
.k-table {{ width: 100%; border-collapse: collapse; }}
.k-table th {{ font-weight: 600; font-size: 10px; line-height: 16px; color: {MUTED}; text-align: left; padding: 0 0 14px;
  letter-spacing: .02em; }}
.k-table td {{ font-size: 12px; line-height: 18px; color: {INK}; padding: 14.5px 0; border-bottom: 1px solid {LINE}; }}
.k-table td.n {{ font-size: 10px; color: {MUTED}; width: 28px; }}
.k-table td.m {{ color: {MUTED}; }}
.k-table td.b {{ font-weight: 500; }}
.k-zebra td {{ padding: 6px 8px; border: 0; height: 29px; }}
.k-zebra th {{ padding: 0 8px 10px; }}
.k-zebra tr:nth-child(even) td {{ background: {PAGE}; }}

/* status chip */
.k-chip {{ display: inline-flex; align-items: center; gap: 8px; height: 24px; padding: 0 12px; border-radius: 12px;
  font-weight: 500; font-size: 10px; }}
.k-chip i {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; }}

/* main-area widgets (local filter row) */
[data-testid="stMain"] [data-testid="stWidgetLabel"] {{ display: none; }}
[data-testid="stMain"] [data-baseweb="select"] > div, [data-testid="stMain"] [data-baseweb="input"] {{ min-height: 36px; }}
[data-testid="stMain"] [data-baseweb="select"] *, [data-testid="stMain"] [data-baseweb="input"] input {{ font-weight: 500;
  font-size: 12px; }}
[data-testid="stMain"] button[kind^="segmented_control"] p {{ font-weight: 500; font-size: 12px; }}
[data-testid="stMain"] [data-testid="stButtonGroup"] button {{ min-width: 84px; height: 36px; }}
.stPlotlyChart {{ margin: 0; }}
.st-key-card_ev_quality [data-testid="stExpander"] details {{ background: #fff6e7; border: 0; border-radius: 6px; }}
.st-key-card_ev_quality [data-testid="stExpander"] summary p {{ color: #a97423; font-weight: 500; font-size: 11px; }}
.st-key-card_ev_quality [data-testid="stExpander"] summary svg {{ color: #a97423; }}
</style>'''


def apply_theme() -> None:
    st.html(CSS)


def esc(text) -> str:
    return html.escape(str(text))


def page_header(title: str, description: str, badge: str) -> None:
    st.html(f'<div class="k-head"><div><div class="k-title">{esc(title)}</div>'
            f'<div class="k-desc">{esc(description)}</div></div>'
            f'<div class="k-badge">●  {esc(badge)}</div></div>')


def notice(strong: str, text: str) -> None:
    st.html(f'<div class="k-notice"><b>{esc(strong)}</b><span>·  {esc(text)}</span></div>')


def hint(text: str) -> None:
    st.html(f'<div class="k-hint">{esc(text)}</div>')


def footer(left: str, right: str) -> None:
    st.html(f'<div class="k-foot"><span>{esc(left)}</span><span>{esc(right)}</span></div>')


def card_head(title: str, subtitle: str = '', right: str = '') -> None:
    """Card title + subtitle; `right` is trusted HTML (pill or legend) aligned to the right."""
    sub = f'<div class="k-card-sub">{esc(subtitle)}</div>' if subtitle else ''
    st.html(f'<div class="k-card-head"><div><div class="k-card-title">{esc(title)}</div>{sub}</div>{right}</div>')


def pill(text: str) -> str:
    return f'<div class="k-pill">{esc(text)}</div>'


def legend(items: list[tuple[str, str]], shape: str = 'line') -> str:
    """items: (colour, label). shape: line | dot | square."""
    css = {'line': 'width:20px;height:3px;border-radius:2px', 'dot': 'width:8px;height:8px;border-radius:2px',
           'square': 'width:10px;height:10px;border-radius:2px'}[shape]
    return '<div class="k-legend">' + ''.join(
        f'<span><i style="{css};background:{c}"></i>{esc(label)}</span>' for c, label in items) + '</div>'


def chip(status: str) -> str:
    _, bg, fg = STATE_STYLE.get(status, STATE_STYLE['No data'])
    return (f'<span class="k-chip" style="background:{bg};color:{fg}">'
            f'<i style="background:{fg}"></i>{esc(status)}</span>')


def kpi(label: str, value: str, unit: str, delta: str, tone: str) -> str:
    color = {'up': GREEN, 'down': AMBER, 'none': MUTED}[tone]
    return (f'<div class="k-kpi"><div class="k-kpi-label">{esc(label)}</div>'
            f'<div class="k-kpi-value">{esc(value)}<span>{esc(unit)}</span></div>'
            f'<div class="k-kpi-delta" style="color:{color}">{esc(delta)}</div></div>')


def empty_state(message: str = 'No data in this range',
                detail: str = 'Try a wider date range or select another turbine.') -> None:
    st.html(f'<div style="padding:40px 0"><div style="font-weight:600;font-size:16px;color:{INK}">{esc(message)}</div>'
            f'<div class="k-small" style="font-size:12px;margin-top:12px">{esc(detail)}</div>'
            f'<div style="font-weight:500;font-size:11px;color:{TEAL};margin-top:24px">Update filters to continue</div>'
            '</div>')


def base_layout(fig: go.Figure, height: int, **kw) -> go.Figure:
    """Chart style from the design: Inter 10px muted ticks, light horizontal grid, no frame."""
    layout = dict(
        height=height, margin=dict(l=4, r=4, t=4, b=4), paper_bgcolor='white', plot_bgcolor='white',
        font=dict(family='Inter, sans-serif', color=MUTED, size=10), showlegend=False,
        hoverlabel=dict(font=dict(family='Inter, sans-serif', size=11)),
    )
    fig.update_layout(**{**layout, **kw})
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False, ticks='', tickfont=dict(size=10, color=MUTED))
    fig.update_yaxes(gridcolor=LINE, zeroline=False, showline=False, ticks='', tickfont=dict(size=10, color=MUTED))
    return fig


def chart(fig: go.Figure, key: str | None = None, **kw):
    """Render a Plotly figure without the mode bar."""
    return st.plotly_chart(fig, width='stretch', key=key, config={'displaylogo': False, 'displayModeBar': False}, **kw)


def axis_title(text: str, x: float = 0, y: float = 1.0) -> dict:
    """Small unit label above the y axis (e.g. 'MWh'), as in the design."""
    return dict(text=text, xref='paper', yref='paper', x=x, y=y, xanchor='left', yanchor='bottom', showarrow=False,
                font=dict(size=10, color=MUTED))
