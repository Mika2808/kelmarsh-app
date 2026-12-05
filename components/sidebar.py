"""Sidebar from the Figma prototype: brand, numbered page menu, global filters (year, turbines, date range)."""
import datetime as dt

import streamlit as st

from components.ui import esc
from kelmarsh.constants import TURBINES


def turbine_label(turbines) -> str:
    """'Kelmarsh 1–6', 'Kelmarsh 2–4, 6' or 'No turbines'."""
    ids = sorted(turbines)
    if not ids:
        return 'No turbines'
    parts, start = [], ids[0]
    for a, b in zip(ids, ids[1:] + [None], strict=True):
        if b != a + 1:
            parts.append(f'{start}–{a}' if a > start else f'{a}')
            start = b
    return 'Kelmarsh ' + ', '.join(parts)


def date_label(dates) -> str:
    if isinstance(dates, (tuple, list)) and len(dates) == 2:
        a, b = dates
        return f'{a:%d %b} – {b:%d %b %Y}' if a.year == b.year else f'{a:%d %b %Y} – {b:%d %b %Y}'
    if isinstance(dates, (tuple, list)) and len(dates) == 1:
        return f'{dates[0]:%d %b %Y} – …'
    return 'Select dates'


def render(page_names: list[str], years: list[int]):
    """Draw the sidebar (years newest first).

    Returns (page, year, turbines, dates); dates may be incomplete while the user picks.
    """
    with st.sidebar:
        st.html('<div class="k-brand">K /  KELMARSH</div><div class="k-brand-sub">WIND FARM ANALYTICS</div>'
                '<div class="k-capacity"><b>12.3 MW</b><span>/  6 turbines</span></div>'
                '<div class="k-side-label">WORKSPACE</div>')
        page = st.radio('Workspace', page_names, key='page', label_visibility='collapsed', width='stretch',
                        format_func=lambda p: f'**{page_names.index(p) + 1:02d}**{p}')
        st.html('<div class="k-side-divider"></div><div class="k-side-label">GLOBAL FILTERS</div>')

        year = st.selectbox('Year', years, key='year')

        st.html('<div class="k-field">Turbines</div>')
        with st.popover(turbine_label(st.session_state.get('turbines', TURBINES)), width='stretch'):
            turbines = st.pills('Turbines', TURBINES, selection_mode='multi', default=TURBINES, key='turbines',
                                format_func=lambda t: f'Kelmarsh {t}', label_visibility='collapsed')

        start, end = dt.date(year, 1, 1), dt.date(year, 12, 31)
        key = f'dates_{year}'
        st.html('<div class="k-field">Date range</div>')
        with st.popover(date_label(st.session_state.get(key, (start, end))), width='stretch'):
            dates = st.date_input('Date range', (start, end), min_value=start, max_value=end, key=key,
                                  format='DD.MM.YYYY', label_visibility='collapsed')

        st.html(f'<div class="k-side-context"><div>{len(turbines)} of 6 turbines selected</div>'
                f'<div>All timestamps in UTC</div></div><div class="k-side-foot">{esc("ENGINEERING WORKSPACE")}</div>')
    return page, year, list(turbines), dates
