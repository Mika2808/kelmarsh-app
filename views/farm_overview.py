import plotly.graph_objects as go
import streamlit as st

from components.ui import LIGHT, TEAL, chart, title
from kelmarsh.metrics import fleet_kpis, fleet_summary, resample_energy

NAME = 'Farm Overview'
DESCRIPTION = 'Production, resource and fleet health at a glance.'


def render(sel, df):
    k = fleet_kpis(df, sel.hours, len(sel.turbines))
    kpis = [
        ('Net energy', f"{k['energy_mwh'] / 1000:,.2f} GWh"),
        ('Capacity factor', f"{k['cf_pct']:.1f} %"),
        ('Average wind speed', f"{k['mean_wind']:.1f} m/s"),
        ('Availability', f"{k['availability_pct']:.1f} %"),
    ]
    for col, (label, value) in zip(st.columns(4), kpis, strict=True):
        col.metric(label, value)

    left, right = st.columns([2, 1])
    with left, st.container(border=True):
        title('Monthly energy', 'Net energy · MWh')
        m = resample_energy(df, 'MS')
        colors = [TEAL if len(m) and v == m.max() else LIGHT for v in m]
        chart(go.Figure(go.Bar(x=m.index.strftime('%b'), y=m, marker_color=colors, width=.62)), 350)
    with right, st.container(border=True):
        title('Turbine ranking', 'Sorted by net energy')
        r = fleet_summary(df, sel.hours).sort_values('energy_mwh', ascending=False)
        table = r.assign(energy_gwh=r.energy_mwh / 1000)[['name', 'energy_gwh', 'cf_pct']].rename(
            columns={'name': 'Turbine', 'energy_gwh': 'Energy (GWh)', 'cf_pct': 'CF (%)'})
        st.dataframe(table, hide_index=True, width='stretch')
        st.metric('Fleet total', f"{k['energy_mwh'] / 1000:.2f} GWh")
