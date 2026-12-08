import streamlit as st

from components.wind_map import render as wind_map_html
from kelmarsh.selection import one_day

NAME = 'Wind Map'
DESCRIPTION = 'Explore turbine output and wind conditions in space and time.'


def render(sel, df):
    with st.container(key='card_wm_compact'):
        with st.container(key='wm_date_row'):
            date_col, label_col, _ = st.columns([260, 145, 785], vertical_alignment='center')
            with date_col:
                day = st.date_input('Playback date', sel.start, min_value=sel.start, max_value=sel.end,
                                    key=f'playback_{sel.year}_{sel.start}_{sel.end}', format='DD/MM/YYYY',
                                    label_visibility='collapsed')
            with label_col:
                st.markdown('Playback date')
        # The HTML is our own template filled with numbers and fixed state labels, never user input.
        with st.container(key='fit-map', height=720, border=False):
            st.iframe(wind_map_html(one_day(df, day), sel.turbines), height='stretch')
