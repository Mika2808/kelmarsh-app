import datetime as dt

import plotly.graph_objects as go
import streamlit as st

from components.ui import LIGHT, SEQUENTIAL, chart, title
from kelmarsh.metrics import fleet_summary, monthly_turbine_energy

NAME = 'Turbine Comparison'
DESCRIPTION = 'Benchmark production and variability across the fleet.'


def render(sel, df):
    s = fleet_summary(df, sel.hours)
    left, right = st.columns([2, 3])
    with left, st.container(border=True):
        title('Energy ranking', 'GWh · higher is better')
        r = s.sort_values('energy_mwh')
        chart(go.Figure(go.Bar(x=r.energy_mwh / 1000, y=r.name, orientation='h', marker_color=LIGHT)), 280)
    with right, st.container(border=True):
        title('Turbine × month', 'Net energy · MWh')
        p = monthly_turbine_energy(df)
        chart(go.Figure(go.Heatmap(
            z=p.to_numpy(), x=[dt.date(sel.year, int(i), 1).strftime('%b') for i in p.columns],
            y=['K' + str(i) for i in p.index], colorscale=SEQUENTIAL,
        )), 280)

    left, right = st.columns([2, 3])
    with left, st.container(border=True):
        title('Power distribution', '10-minute active power · MW')
        fig = go.Figure()
        for i, g in df.groupby('turbine'):
            fig.add_trace(go.Box(y=g.power_mw, name=f'K{i}', marker_color=LIGHT, boxpoints=False))
        chart(fig, 290)
    with right, st.container(border=True):
        title('Fleet comparison', 'Sort by clicking a column heading')
        table = s[['name', 'energy_mwh', 'cf_pct', 'availability_pct', 'mean_wind']].round(2).rename(columns={
            'name': 'Turbine', 'energy_mwh': 'Energy (MWh)', 'cf_pct': 'CF (%)',
            'availability_pct': 'Availability (%)', 'mean_wind': 'Wind (m/s)'})
        st.dataframe(table, hide_index=True, width='stretch')
