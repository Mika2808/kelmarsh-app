"""The only place views get data from: cached wrappers around the kelmarsh data layer."""
import datetime as dt

import duckdb
import pandas as pd
import streamlit as st

from kelmarsh import db, selection
from kelmarsh.selection import Selection
from kelmarsh.services import events, history, quality, turbines, wind


@st.cache_resource(show_spinner=False)
def _connection() -> duckdb.DuckDBPyConnection:
    return db.connect()


def _cur():
    return db.cursor(_connection())


@st.cache_data(show_spinner=False)
def available_years() -> list[int]:
    return db.available_years(_cur())


@st.cache_data(show_spinner='Loading analytics…', max_entries=3)
def load_year(year: int) -> pd.DataFrame:
    return db.load_year(_cur(), year)


def selected_data(sel: Selection) -> pd.DataFrame:
    """10-minute data for the global selection."""
    return selection.apply(load_year(sel.year), sel)


def previous_year(sel: Selection) -> pd.DataFrame | None:
    """The same days and turbines one year earlier, or None if that year has no data."""
    if sel.year - 1 not in available_years():
        return None
    try:
        prev = Selection(sel.year - 1, sel.turbines, sel.start.replace(year=sel.year - 1),
                         sel.end.replace(year=sel.year - 1))
    except ValueError:  # 29 February
        prev = Selection(sel.year - 1, sel.turbines, sel.start.replace(year=sel.year - 1, day=28),
                         sel.end.replace(year=sel.year - 1, day=28))
    return selection.apply(load_year(sel.year - 1), prev)


@st.cache_data(show_spinner=False)
def event_summary(turbines: tuple, start: dt.date, end: dt.date, types: tuple | None = None) -> pd.DataFrame:
    return events.summary(_cur(), turbines, start, end, types)


@st.cache_data(show_spinner=False)
def month_quality(turbines: tuple, first_day: dt.date) -> dict:
    return quality.month(_cur(), turbines, first_day)


@st.cache_data(show_spinner=False)
def validation_rules() -> pd.DataFrame:
    return quality.rules(_cur())


@st.cache_data(show_spinner=False)
def wind_rose(turbines: tuple, start: dt.date, end: dt.date, months: tuple) -> pd.DataFrame:
    return wind.rose(_cur(), turbines, start, end, months)


@st.cache_data(show_spinner=False)
def speed_histogram(turbines: tuple, start: dt.date, end: dt.date, months: tuple) -> pd.DataFrame:
    return wind.speed_histogram(_cur(), turbines, start, end, months)


@st.cache_data(show_spinner=False)
def power_curve(turbines: tuple, start: dt.date, end: dt.date, months: tuple) -> pd.DataFrame:
    return wind.power_curve(_cur(), turbines, start, end, months)


@st.cache_data(show_spinner=False)
def yearly(turbines: tuple) -> pd.DataFrame:
    return history.yearly(_cur(), turbines)


@st.cache_data(show_spinner=False)
def turbine_table() -> pd.DataFrame:
    return turbines.turbines(_cur())
