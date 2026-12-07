"""Sidebar: branding, page menu and global filters."""
import datetime as dt

import streamlit as st

from kelmarsh.constants import TURBINES


def render(page_names: list[str], years: list[int]):
    """Draw the sidebar (years newest first).

    Returns (page, year, turbines, dates); dates may be incomplete while the user picks.
    """
    with st.sidebar:
        st.markdown('### K / KELMARSH')
        st.caption('WIND FARM ANALYTICS')
        st.markdown('**12.3 MW** / 6 turbines')
        st.caption('WORKSPACE')
        page = st.radio(
            'Workspace', page_names, format_func=lambda p: f'{page_names.index(p) + 1:02d}   {p}',
            label_visibility='collapsed',
        )
        st.divider()
        st.caption('GLOBAL FILTERS')
        year = st.selectbox('Year', years, key='year')
        turbines = st.multiselect('Turbines', TURBINES, default=TURBINES, format_func=lambda t: f'Kelmarsh {t}')
        start, end = dt.date(year, 1, 1), dt.date(year, 12, 31)
        dates = st.date_input('Date range', (start, end), min_value=start, max_value=end, key=f'dates_{year}')
        st.caption(f'{len(turbines)} of 6 turbines selected · All timestamps in UTC')
        st.caption('ENGINEERING WORKSPACE')
    return page, year, turbines, dates
