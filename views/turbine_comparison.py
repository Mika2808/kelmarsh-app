import datetime as dt

import plotly.graph_objects as go
import streamlit as st

from components.ui import LIGHT, TEAL, SEQUENTIAL, chart, title
from kelmarsh.metrics import fleet_summary, monthly_turbine_energy

NAME = 'Turbine Comparison'
DESCRIPTION = 'Benchmark production and variability across the fleet.'


def render(sel, df):
    s = fleet_summary(df, sel.hours)
    left, right = st.columns([2, 3])
    with left, st.container(border=True):
        title('Energy ranking', 'GWh · higher is better')
        r = s.sort_values('energy_mwh')
        chart(go.Figure(go.Bar(x=r.energy_mwh / 1000, y=r.name, orientation='h', marker_color=[TEAL if v == r.energy_mwh.max() else LIGHT for v in r.energy_mwh], text=[f'{v/1000:.2f}' for v in r.energy_mwh], textposition='outside', cliponaxis=False)), 280)
    with right, st.container(border=True):
        title('Turbine × month', 'Net energy · MWh')
        p = monthly_turbine_energy(df)
        chart(go.Figure(go.Heatmap(
            z=p.to_numpy(), x=[dt.date(sel.year, int(i), 1).strftime('%b') for i in p.columns],
            y=['K' + str(i) for i in p.index], colorscale=SEQUENTIAL, texttemplate='%{z:.0f}', textfont=dict(size=13), xgap=3, ygap=3, colorbar=dict(orientation='h', thickness=9, len=.40, y=-.26, yanchor='top', x=.5, xanchor='center', tickfont=dict(size=13)),
        )), 320, bottom=82)

    left, right = st.columns([2, 3])
    with left, st.container(border=True):
        title('Power distribution', '10-minute active power · MW')
        fig = go.Figure()
        for i, g in df.groupby('turbine'):
            fig.add_trace(go.Box(y=g.power_mw, name=f'K{i}', marker_color=TEAL, fillcolor='#B8DDD6', line=dict(width=1.3, color=TEAL), boxpoints=False))
        fig.update_traces(showlegend=False)
        chart(fig, 290)
    with right, st.container(border=True):
        title('Fleet comparison', 'Sort by clicking a column heading')
        table = s[['name', 'energy_mwh', 'cf_pct', 'availability_pct', 'mean_wind']].round(2).rename(columns={
            'name': 'Turbine', 'energy_mwh': 'Energy (MWh)', 'cf_pct': 'CF (%)',
            'availability_pct': 'Availability (%)', 'mean_wind': 'Wind (m/s)'})
        st.dataframe(table, hide_index=True, width='stretch')
