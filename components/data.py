"""The only place views get data from: cached wrappers around the kelmarsh data layer."""
import duckdb
import pandas as pd
import streamlit as st

from kelmarsh import db, selection
from kelmarsh.selection import Selection


@st.cache_resource(show_spinner=False)
def _connection() -> duckdb.DuckDBPyConnection:
    return db.connect()


@st.cache_data(show_spinner=False)
def available_years() -> list[int]:
    return db.available_years(db.cursor(_connection()))


@st.cache_data(show_spinner='Loading data…', max_entries=2)
def load_year(year: int) -> pd.DataFrame:
    return db.load_year(db.cursor(_connection()), year)


def selected_data(sel: Selection) -> pd.DataFrame:
    """10-minute data for the global selection."""
    return selection.apply(load_year(sel.year), sel)


@st.cache_data(show_spinner=False)
def recorded_events(turbines, start, end, types):
    from kelmarsh import event_records
    return event_records.summary(db.cursor(_connection()), turbines, start, end, types)


@st.cache_data(show_spinner=False)
def month_quality(turbines, first_day):
    from kelmarsh import event_records
    return event_records.month_quality(db.cursor(_connection()), turbines, first_day)


@st.cache_data(show_spinner=False)
def validation_rules():
    from kelmarsh import event_records
    return event_records.rules(db.cursor(_connection()))


@st.cache_data(show_spinner=False)
def event_intervals(turbines, start, end):
    from kelmarsh import event_records
    return event_records.intervals(db.cursor(_connection()), turbines, start, end)
