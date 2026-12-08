"""Shared look: theme CSS, colours and chart/card helpers.

Visual concept: a weather chart. Each page opens with a storm-blue masthead
drawn with isobars; everything below it is quiet white sheets on a fog ground.
Base theme values (font, colours, radius) live in .streamlit/config.toml.
"""
from html import escape
from urllib.parse import quote

import plotly.graph_objects as go
import streamlit as st

# Palette
STORM = '#173246'      # masthead, emphasis, maximum values
INK = '#1C2A36'        # body text
MUTED = '#56656F'      # secondary text
RULE = '#D3DCE1'       # borders
GRID = '#E6ECEF'       # chart gridlines
BLUE = '#2E6F9E'       # primary data series
LIGHT = '#A8C5DB'      # secondary data series
RED = '#C2453D'
AMBER = '#A87408'      # warning text on white
RAPESEED = '#E3B505'   # accent: masthead underline and active page only
FONT = 'Archivo, system-ui, sans-serif'

SEQUENTIAL = ['#EEF4F8', '#C6DAE8', '#8FB6D3', '#4E87B4', '#1D4E78']
COLORWAY = [BLUE, LIGHT, STORM, RED, '#D49B12', '#71808C']
# Colours for kelmarsh.constants.STATES, same order.
# Validated with the dataviz palette checker: CVD and normal-vision separation pass.
STATE_COLORS = ['#7FA9CB', '#E3E8EB', '#D49B12', RED, '#5E6B76']

_ISOBARS = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 240' preserveAspectRatio='xMidYMid slice'>"
    "<g fill='none' stroke='#ffffff' stroke-opacity='.10' stroke-width='1.3'>"
    "<path d='M-20 40 C 220 10, 420 90, 640 60 S 1000 -10, 1220 30'/>"
    "<path d='M-20 85 C 200 55, 430 140, 660 105 S 990 40, 1220 80'/>"
    "<path d='M-20 135 C 180 110, 440 190, 680 150 S 980 95, 1220 130'/>"
    "<path d='M-20 185 C 170 165, 450 240, 700 195 S 970 150, 1220 180'/>"
    "<path d='M-20 235 C 160 220, 460 290, 720 240 S 960 205, 1220 230'/>"
    "<path d='M760 120 C 820 70, 960 70, 1010 115 S 940 190, 860 175 S 720 160, 760 120 Z'/>"
    "<path d='M820 122 C 860 95, 930 95, 955 120 S 915 160, 870 152 S 800 145, 820 122 Z'/>"
    "</g></svg>"
)
_ISOBAR_URL = "data:image/svg+xml;utf8," + quote(_ISOBARS)

# A sheet is any block whose first element is a card title (see title()).
_SHEET = ('[data-testid="stMain"] [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"]'
          ':first-child > [data-testid="stHtml"] > .k-card-title)')

CSS = '''<style>
/* ---------- type ---------- */
:root{--k-storm:#173246;--k-ink:#1C2A36;--k-muted:#56656F;--k-rule:#D3DCE1;--k-blue:#2E6F9E;--k-seed:#E3B505}
[data-testid="stDataFrame"],.k-bar span,.k-dq-row b,.k-sel b{font-variant-numeric:tabular-nums}
h1,h2,h3{font-stretch:118%;letter-spacing:-.01em}
[data-testid="stHeaderActionElements"]{display:none}
[data-testid="stHeader"]{background:transparent}

/* ---------- page frame ---------- */
.block-container{max-width:1480px;padding:3rem 2rem .75rem}
/* The theme's <style> element renders an empty block; keep it from taking a gap. */
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style:only-child){display:none}
[data-testid="stMain"] [data-testid="stVerticalBlock"]{gap:1rem}

/* ---------- masthead: the one loud element ---------- */
.st-key-masthead{
  background:var(--k-storm) url("__ISOBARS__") center/cover no-repeat;
  border-radius:10px;padding:18px 28px 18px;box-shadow:inset 0 -4px 0 var(--k-seed);
  gap:.9rem!important;color:#fff}
.st-key-masthead h1{color:#fff!important;font-size:34px!important;line-height:1.05!important;
  font-weight:760!important;font-stretch:125%;padding:0!important;letter-spacing:-.015em}
.st-key-masthead [data-testid="stCaptionContainer"],
.st-key-masthead [data-testid="stCaptionContainer"] p{color:#B9CAD7!important;font-size:15px!important;margin:0}
.k-sel{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:6px 26px;color:#fff;text-align:right}
.k-sel div{display:flex;flex-direction:column;gap:2px}
.k-sel small{font-size:12.5px;color:#9FB4C4}
.k-sel b{font-size:17px;font-weight:600;font-stretch:110%}
.k-note{margin:0}
.k-note b{color:var(--k-ink);font-weight:600}

/* ---------- KPIs as flat readings under a rule ---------- */
[data-testid="stMetric"]{border-top:2px solid var(--k-storm);padding:12px 2px 4px;background:transparent}
[data-testid="stMetricLabel"] p{font-size:14px!important;color:var(--k-muted)!important;font-weight:500}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{font-size:38px!important;font-weight:700!important;
  font-stretch:118%;color:var(--k-ink);line-height:1.15}

/* ---------- sheets (bordered containers) ---------- */
__SHEET__{
  background:#fff;border-color:var(--k-rule)!important;border-radius:8px;padding:16px 20px 10px;gap:.6rem!important}
__SHEET__ [data-testid="stMetric"]{border-top-width:1px;border-top-color:var(--k-rule)}
__SHEET__ [data-testid="stMetricValue"] *{font-size:30px!important}
.k-card-title{font-size:18px;font-weight:650;font-stretch:112%;color:var(--k-ink);line-height:1.25;margin:0}
.k-card-sub{font-size:14px;color:var(--k-muted);margin-top:2px;line-height:1.4}
.k-card-title+.k-card-sub+.k-legend,.k-card-title+.k-legend{margin-top:8px}
[data-testid="stMain"] [data-testid="stCaptionContainer"] p{color:var(--k-muted);font-size:14px;line-height:1.45}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p{font-size:15px;line-height:1.5}
[data-testid="stMain"] [data-testid="stWidgetLabel"] p{font-size:14px;color:var(--k-muted)}

/* ---------- events page ---------- */
.k-swatch{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:7px;vertical-align:-1px}
.k-legend{display:flex;justify-content:flex-end;flex-wrap:wrap;gap:8px 18px;font-size:13.5px;color:var(--k-muted)}
.k-evt{font-size:15px;color:var(--k-ink)}
.k-evt-row{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;align-items:center;padding:5px 0;
  border-top:1px solid #EDF1F3}
.k-evt-head{font-size:13px;font-weight:500;color:var(--k-muted);border-top:0;padding:8px 0 6px}
.k-evt-total{border-top:1px solid var(--k-rule);margin-top:2px;padding:10px 0 0}
.k-bar{display:flex;gap:8px;align-items:center;min-width:0}
.k-bar div{flex:1;background:#EDF1F3;height:10px;border-radius:5px}
.k-bar i{display:block;height:100%;border-radius:5px}
.k-bar span{min-width:42px;text-align:right}
.k-dq-big{display:flex;align-items:baseline;gap:14px}
.k-dq-big b{font-size:38px;font-weight:700;font-stretch:118%;color:var(--k-ink);line-height:1.1}
.k-dq-big span{font-size:14px;color:var(--k-muted)}
.k-meter{height:8px;border-radius:4px;background:#DCE8F1;margin:8px 0 6px;overflow:hidden}
.k-meter i{display:block;height:100%;border-radius:4px;background:var(--k-blue)}
.k-dq-row{display:flex;justify-content:space-between;gap:10px;font-size:15px;color:var(--k-muted);padding:5px 0;
  border-top:1px solid #EDF1F3}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{border-right:1px solid var(--k-rule)}
[data-testid="stSidebarContent"]{padding:0 .5rem}
[data-testid="stSidebarUserContent"]{padding-top:.6rem}
.k-brand{display:flex;gap:12px;align-items:center;margin:0 0 4px}
.k-brand img{flex:none;display:block}
.k-brand b{display:block;font-size:22px;font-weight:760;font-stretch:125%;color:var(--k-storm);line-height:1;
  letter-spacing:-.01em}
.k-brand span{display:block;font-size:13px;color:var(--k-muted);margin-top:4px}
.k-farm{font-size:13.5px;color:var(--k-muted);margin:2px 0 0;line-height:1.5}
.k-farm b{color:var(--k-ink);font-weight:650}
[data-testid="stSidebar"] [role="radiogroup"]{gap:2px}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:9px 12px;border-radius:6px;margin:0;width:100%;
  position:relative}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#F1F5F7}
[data-testid="stSidebar"] [data-testid="stRadioOption"]>div>div:first-child:not([data-testid]){display:none}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{outline:none}
[data-testid="stSidebar"] [role="radiogroup"] label p{font-size:15px;color:var(--k-ink)}
[data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"]{background:#E7EFF5;
  box-shadow:inset 3px 0 0 var(--k-seed)}
[data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] p{font-weight:650;color:var(--k-storm)}
[data-testid="stSidebar"] [role="radiogroup"] label[data-focus-visible="true"]{outline:2px solid var(--k-blue);
  outline-offset:1px}
[data-testid="stSidebar"] hr{margin:14px 0;border-color:#E3E9EC}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:13.5px;color:var(--k-muted);font-weight:500}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{font-size:13px;color:var(--k-muted);line-height:1.45}
[data-testid="stSidebar"] [data-baseweb="tag"]{background:#E1ECF4;color:var(--k-storm);margin:2px 4px 2px 0;
  height:26px}
[data-testid="stSidebar"] [data-baseweb="tag"] span{font-size:13px}

/* ---------- wind map controls ---------- */
[data-testid="stMain"] .st-key-fit-map iframe{display:block}
[data-testid="stMain"] .st-key-card_wm_compact{max-width:1190px;margin-inline:auto;width:100%;gap:.35rem}
[data-testid="stMain"] .st-key-wm_date_row [data-testid="stHorizontalBlock"]{align-items:center;gap:.65rem}
[data-testid="stMain"] .st-key-wm_date_row [data-testid="stMarkdownContainer"] p{margin:0;font-size:14px;
  color:var(--k-muted);white-space:nowrap}

/* ---------- footer ---------- */
.k-footer{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 24px;font-size:13px;color:var(--k-muted);
  border-top:1px solid var(--k-rule);padding-top:12px;line-height:1.5}
.k-footer>span:first-child{flex:1 1 520px}

/* ---------- fit to window ----------
   On a wide, tall-enough screen the page is a flex column one viewport tall (the footer
   sits just below the fold). Every row that contains a sheet() shares the height left
   after the masthead and controls; charts inside use height='stretch'.
   Smaller screens fall back to each sheet's own pixel height and normal scrolling. */
@media (min-width:1000px) and (min-height:620px){
  [data-testid="stMain"] .block-container{display:flex;flex-direction:column;box-sizing:border-box;
    min-height:100vh}
  [data-testid="stMain"] .block-container>[data-testid="stVerticalBlock"]{flex:1 1 auto}
  /* min-height:auto lets each wrapper inherit its panel's minimum, so rows never overlap. */
  [data-testid="stMain"] [data-testid="stVerticalBlock"]>div:has([class*="st-key-fit-"]){
    flex:1 1 0!important;height:auto!important;min-height:auto!important}
  [data-testid="stMain"] [data-testid="stVerticalBlock"]>div:has([class*="st-key-fit-row-tall"]){
    flex-grow:1.3!important}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([class*="st-key-fit-"]){align-items:stretch}
  [data-testid="stMain"] [class*="st-key-fit-"]{height:auto!important;flex:1 1 0!important;min-height:250px}
  [data-testid="stMain"] .st-key-fit-map{min-height:560px;overflow:hidden}
  [data-testid="stMain"] [class*="st-key-fit-"].st-key-fit-row-ev-timeline{min-height:240px}
  [data-testid="stMain"] [class*="st-key-fit-"].st-key-fit-row-tc-table{min-height:310px}
}

@media (max-width:700px){
  [data-testid="stMain"] div:has(> .st-key-fit-map),[data-testid="stMain"] .st-key-fit-map{
    height:1180px!important}
}
@media (max-width:640px){
  .block-container{padding:3.4rem 1rem 1rem}
  .st-key-masthead{padding:22px 20px 18px}
  .st-key-masthead h1{font-size:30px!important}
  .k-sel{justify-content:flex-start;text-align:left}
}
</style>'''.replace('__ISOBARS__', _ISOBAR_URL).replace('__SHEET__', _SHEET)


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def selection_summary(year, turbines, dates) -> str:
    """Masthead readout of the current global filters (HTML)."""
    t = sorted(turbines)
    if not t:
        which = 'None selected'
    elif len(t) == 6:
        which = 'All six'
    elif t == list(range(t[0], t[-1] + 1)) and len(t) > 2:
        which = f'Kelmarsh {t[0]}–{t[-1]}'
    else:
        which = ', '.join(f'K{i}' for i in t)
    if isinstance(dates, (tuple, list)) and len(dates) == 2:
        period = f'{dates[0].day} {dates[0]:%b} – {dates[1].day} {dates[1]:%b}'
    else:
        period = 'Pick an end date'
    items = [('Year', str(year)), ('Turbines', which), ('Period', period), ('Time zone', 'UTC')]
    return '<div class="k-sel">' + ''.join(
        f'<div><small>{escape(k)}</small><b>{escape(v)}</b></div>' for k, v in items) + '</div>'


def sheet(name: str, height: int = 360, tall: bool = False):
    """A white chart panel whose height follows the window on large screens.

    `height` (px) is used on small screens, where the page scrolls instead.
    Rows marked `tall` get a little more of the shared height than their neighbours.
    """
    return st.container(border=True, height=height, key=f'fit-{"row-tall" if tall else "row"}-{name}')


def chart(fig: go.Figure, height: int = 300, bottom: int = 8, top: int = 8, legend: dict | None = None) -> None:
    """Render a Plotly figure in the dashboard style.

    Marks follow one spec everywhere: bars have 4px rounded data-ends, lines are 2px,
    markers are 8px with a 2px white ring, grid and axes are 1px solid hairlines.
    Inside a sheet() the chart stretches to the panel; `height` is the fallback.
    """
    lines = any(t.type == 'scatter' and 'lines' in (t.mode or '') for t in fig.data)
    fig.update_layout(
        height=height, margin=dict(l=4, r=8, t=top, b=bottom), paper_bgcolor='white', plot_bgcolor='white',
        font=dict(color=MUTED, size=13, family=FONT), colorway=COLORWAY, barcornerradius=4,
        legend=legend if legend is not None else dict(
            orientation='h', y=1.04, x=1, xanchor='right', font=dict(size=13)),
        hoverlabel=dict(bgcolor=STORM, bordercolor=STORM, font=dict(color='white', family=FONT, size=13)),
        hovermode='x unified' if lines else 'closest',
    )
    fig.update_polars(angularaxis=dict(tickfont=dict(size=12), linecolor=RULE, gridcolor=GRID),
                      radialaxis=dict(tickfont=dict(size=11, color=MUTED), linecolor=RULE, gridcolor=GRID))
    fig.update_xaxes(showgrid=False, zeroline=False, tickfont=dict(size=13), linecolor=RULE, linewidth=1,
                     ticks='', separatethousands=True, automargin=True, title_font=dict(size=13),
                     showspikes=lines, spikemode='across', spikesnap='cursor', spikethickness=1,
                     spikecolor=MUTED, spikedash='solid')
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, zeroline=False, ticks='', tickfont=dict(size=13), ticklabelstandoff=6,
                     separatethousands=True, automargin=True, title_font=dict(size=13), title_standoff=8)
    fig.update_traces(selector=dict(type='scatter'), line=dict(width=2), cliponaxis=False,
                      marker=dict(line=dict(width=2, color='white')))
    fig.update_traces(selector=dict(type='bar'), constraintext='none')
    st.plotly_chart(fig, width='stretch', height='stretch', theme=None,
                    config={'displaylogo': False, 'displayModeBar': False, 'responsive': True})


def title(name: str, sub: str = '', legend: str = '') -> None:
    """Sheet heading with an optional caption (use for units) and legend HTML (our own markup)."""
    html = f'<p class="k-card-title">{escape(name)}</p>'
    if sub:
        html += f'<div class="k-card-sub">{escape(sub)}</div>'
    if legend:
        html += legend
    st.html(html)
