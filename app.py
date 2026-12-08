"""Kelmarsh Wind Farm Analytics: entry point. Run with `streamlit run app.py`."""
import streamlit as st

from components import sidebar
from components.data import available_years, selected_data
from components.ui import apply_theme, selection_summary
from kelmarsh.db import DatabaseUnavailable
from kelmarsh.selection import Selection
from views import PAGES

st.set_page_config(page_title='Kelmarsh Wind Farm Analytics', layout='wide', initial_sidebar_state='expanded')
apply_theme()

try:
    years = available_years()
except DatabaseUnavailable as e:
    st.error(str(e))
    st.stop()

page, year, turbines, dates = sidebar.render(list(PAGES), years)
view = PAGES[page]

with st.container(key='masthead'):
    head, meta = st.columns([3, 2], vertical_alignment='bottom')
    with head:
        st.title(page)
        st.caption(view.DESCRIPTION)
    meta.html(selection_summary(year, turbines, dates))

if not turbines or not isinstance(dates, (tuple, list)) or len(dates) != 2:
    st.warning('No data in this range. Select turbines and a complete date range.')
    st.stop()

sel = Selection(year=year, turbines=tuple(turbines), start=dates[0], end=dates[1])
df = selected_data(sel)
if df.empty:
    st.warning('No data in this range.')
    st.stop()

view.render(sel, df)
note = ('' if page == 'Wind Map' else
        '<b>Measured SCADA data</b>, six Senvion MM92 turbines, 2016–2024, 10-minute resolution, UTC. '
        'Values that fail the pipeline quality rules show as missing.')
st.html(f'<div class="k-footer"><span class="k-note">{note}</span>'
        '<span>Data: Kelmarsh wind farm data, Cubico / Charlie Plumley, Zenodo, CC BY 4.0</span></div>')
