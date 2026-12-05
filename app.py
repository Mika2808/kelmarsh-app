"""Kelmarsh Wind Farm Analytics: entry point. Run with `streamlit run app.py`."""
import streamlit as st

from components import sidebar, ui
from components.data import available_years, selected_data
from kelmarsh.db import DatabaseUnavailable
from kelmarsh.selection import Selection
from views import PAGES

st.set_page_config(page_title='Kelmarsh Wind Farm Analytics', layout='wide', initial_sidebar_state='expanded')
ui.apply_theme()

try:
    years = available_years()
except DatabaseUnavailable as e:
    st.error(str(e))
    st.stop()

page, year, turbines, dates = sidebar.render(list(PAGES), years)
view = PAGES[page]

ui.page_header(page, view.DESCRIPTION, 'KELMARSH SCADA')
ui.notice('Measured SCADA data', f'Six Senvion MM92 turbines, 10-minute records {min(years)}–{max(years)}.  '
          'Values failing the pipeline quality rules are shown as missing.')


def footer():
    ui.footer(f'Kelmarsh Wind Farm Analytics  /  {page}',
              'Data: Cubico / Charlie Plumley, Zenodo, CC BY 4.0  •  10-minute resolution  •  UTC')


if not turbines or not isinstance(dates, (tuple, list)) or len(dates) != 2:
    ui.empty_state('No data in this range', 'Select at least one turbine and a complete date range.')
    footer()
    st.stop()

sel = Selection(year=year, turbines=tuple(sorted(turbines)), start=dates[0], end=dates[1])
df = selected_data(sel)
if df.empty:
    ui.empty_state()
else:
    view.render(sel, df)
footer()
