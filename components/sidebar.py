"""Sidebar: branding, page menu and global filters."""
import datetime as dt
from urllib.parse import quote

import streamlit as st

from kelmarsh.constants import TURBINES

# Three-bladed rotor on a tower: the brand mark.
_MARK = ("<svg xmlns='http://www.w3.org/2000/svg' width='38' height='38' viewBox='0 0 38 38'>"
         '<rect width="38" height="38" rx="8" fill="#173246"/>'
         '<path d="M18 17.5 L19 33 L20 17.5Z" fill="#B9CAD7"/>'
         '<g fill="#fff" transform="translate(19 15)">'
         '<path d="M-1 0 Q-1.6 -6 0 -11 Q1.6 -6 1 0Z"/>'
         '<path d="M-1 0 Q-1.6 -6 0 -11 Q1.6 -6 1 0Z" transform="rotate(120)"/>'
         '<path d="M-1 0 Q-1.6 -6 0 -11 Q1.6 -6 1 0Z" transform="rotate(240)"/></g>'
         '<circle cx="19" cy="15" r="2" fill="#E3B505"/></svg>')
_MARK_IMG = f'<img src="data:image/svg+xml;utf8,{quote(_MARK)}" width="38" height="38" alt="">'


def render(page_names: list[str], years: list[int]):
    """Draw the sidebar (years newest first).

    Returns (page, year, turbines, dates); dates may be incomplete while the user picks.
    """
    with st.sidebar:
        st.html(f'<div class="k-brand">{_MARK_IMG}<div><b>Kelmarsh</b><span>Wind farm analytics</span></div></div>'
                '<p class="k-farm"><b>12.3 MW</b> from six 2.05 MW turbines, Northamptonshire</p>')
        st.divider()
        page = st.radio('Page', page_names, label_visibility='collapsed')
        st.divider()
        year = st.selectbox('Year', years, key='year')
        turbines = st.multiselect('Turbines', TURBINES, default=TURBINES, format_func=lambda t: f'Kelmarsh {t}')
        start, end = dt.date(year, 1, 1), dt.date(year, 12, 31)
        dates = st.date_input('Date range', (start, end), min_value=start, max_value=end, key=f'dates_{year}')
        st.caption(f'{len(turbines)} of 6 turbines selected. Filters apply to every page; all times are UTC.')
    return page, year, turbines, dates
