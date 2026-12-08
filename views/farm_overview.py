import plotly.graph_objects as go
import streamlit as st

from components.ui import LIGHT, STORM, chart, sheet, title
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
    with left, sheet('fo-energy', 420):
        title('Monthly energy', 'Net energy, MWh. Darkest bar is the best month.')
        m = resample_energy(df, 'MS')
        best = len(m) and m.max()
        fig = go.Figure(go.Bar(
            x=m.index.strftime('%b'), y=m, width=.5,
            marker_color=[STORM if len(m) and v == best else LIGHT for v in m],
            text=[f'{v:,.0f}' if len(m) and v == best else '' for v in m], textposition='outside',
            textfont=dict(color=STORM, size=13), cliponaxis=False,
            hovertemplate='%{x}<br><b>%{y:,.0f} MWh</b><extra></extra>'))
        fig.update_yaxes(title_text='Energy (MWh)')
        chart(fig, 340, top=22)
    with right, sheet('fo-rank', 420):
        title('Turbine ranking', 'Sorted by net energy')
        r = fleet_summary(df, sel.hours).sort_values('energy_mwh', ascending=False)
        table = r.assign(energy_gwh=r.energy_mwh / 1000)[['name', 'energy_gwh', 'cf_pct']].rename(
            columns={'name': 'Turbine', 'energy_gwh': 'Energy (GWh)', 'cf_pct': 'CF (%)'})
        st.dataframe(table, hide_index=True, width='stretch', row_height=32, column_config={
            'Energy (GWh)': st.column_config.NumberColumn(format='%.2f'),
            'CF (%)': st.column_config.NumberColumn(format='%.1f')})
        st.metric('Fleet total', f"{k['energy_mwh'] / 1000:.2f} GWh")
