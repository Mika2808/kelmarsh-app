import datetime as dt

import plotly.graph_objects as go
import streamlit as st

from components.ui import BLUE, LIGHT, MUTED, SEQUENTIAL, STORM, chart, sheet, title
from kelmarsh.metrics import fleet_summary, monthly_turbine_energy

NAME = 'Turbine Comparison'
DESCRIPTION = 'Benchmark production and variability across the fleet.'


def render(sel, df):
    s = fleet_summary(df, sel.hours)
    left, right = st.columns([2, 3])
    with left, sheet('tc-rank', 330):
        title('Energy ranking', 'Net energy, GWh. Higher is better.')
        r = s.sort_values('energy_mwh')
        fig = go.Figure(go.Bar(x=r.energy_mwh / 1000, y=r.name, orientation='h', width=.55,
                               marker_color=[STORM if v == r.energy_mwh.max() else LIGHT for v in r.energy_mwh],
                               text=[f'{v/1000:.2f}' for v in r.energy_mwh], textposition='outside',
                               textfont=dict(color=MUTED, size=13), cliponaxis=False,
                               hovertemplate='%{y}<br><b>%{x:.2f} GWh</b><extra></extra>'))
        fig.update_xaxes(range=[0, r.energy_mwh.max() / 1000 * 1.15], title_text='Energy (GWh)')
        fig.update_yaxes(showgrid=False)
        chart(fig, 270)
    with right, sheet('tc-heat', 330):
        title('Turbine × month', 'Net energy, MWh. Darker is more.')
        p = monthly_turbine_energy(df)
        fig = go.Figure(go.Heatmap(
            z=p.to_numpy(), x=[dt.date(sel.year, int(i), 1).strftime('%b') for i in p.columns],
            y=['K' + str(i) for i in p.index], colorscale=SEQUENTIAL, texttemplate='%{z:.0f}',
            textfont=dict(size=12), xgap=2, ygap=2,
            colorbar=dict(thickness=10, len=1, outlinewidth=0, tickfont=dict(size=12),
                          title=dict(text='MWh', side='top', font=dict(size=12))),
            hovertemplate='%{y}, %{x}<br><b>%{z:,.0f} MWh</b><extra></extra>'))
        chart(fig.update_yaxes(showgrid=False), 270)

    left, right = st.columns([2, 3])
    with left, sheet('tc-power', 330):
        title('Power distribution', '10-minute active power, MW. Box shows the middle half.')
        fig = go.Figure()
        for i, g in df.groupby('turbine'):
            fig.add_trace(go.Box(y=g.power_mw, name=f'K{i}', marker_color=BLUE, fillcolor='#DCE8F1',
                                 line=dict(width=1.5, color=BLUE), boxpoints=False, width=.5))
        fig.update_traces(showlegend=False)
        fig.update_yaxes(title_text='Power (MW)', rangemode='tozero')
        chart(fig, 270)
    with right, sheet('tc-table', 330):
        title('Fleet comparison', 'Sort by clicking a column heading')
        table = s[['name', 'energy_mwh', 'cf_pct', 'availability_pct', 'mean_wind']].round(2).rename(columns={
            'name': 'Turbine', 'energy_mwh': 'Energy (MWh)', 'cf_pct': 'CF (%)',
            'availability_pct': 'Availability (%)', 'mean_wind': 'Wind (m/s)'})
        st.dataframe(table, hide_index=True, width='stretch', row_height=32, column_config={
            'Energy (MWh)': st.column_config.NumberColumn(format='%.0f'),
            'CF (%)': st.column_config.NumberColumn(format='%.1f'),
            'Availability (%)': st.column_config.NumberColumn(format='%.1f'),
            'Wind (m/s)': st.column_config.NumberColumn(format='%.2f')})
