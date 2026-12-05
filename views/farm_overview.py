import math

import plotly.graph_objects as go
import streamlit as st

from components import filters, ui
from components.data import previous_year
from kelmarsh import selection
from kelmarsh.metrics import change, fleet_kpis, fleet_summary, resample_energy

NAME = 'Farm Overview'
DESCRIPTION = 'Production, resource and fleet health at a glance.'


def _delta(cur: float, prev: float | None, kind: str, unit: str, year: int, invert_ok: bool = True):
    """Text and tone for the 'vs previous year' line of a KPI card."""
    if prev is None:
        return f'No {year} data', 'none'
    d = change(cur, prev, kind)
    if math.isnan(d):
        return f'No {year} data', 'none'
    sign = '+' if d >= 0 else '−'
    return f'{sign}{abs(d):.1f}{unit} vs {year}', 'up' if d >= 0 else 'down'


def render(sel, df):
    periods, scopes = filters.periods(sel), filters.scopes(sel)
    c1, c2, c3 = st.columns([172, 168, 788], vertical_alignment='center')
    period = c1.selectbox('Period', list(periods), key=f'fo_period_{sel.year}')
    scope = c2.selectbox('Turbines', list(scopes), key='fo_scope')
    with c3:
        ui.hint('Annual performance snapshot' if period.startswith('Full year') else 'Performance snapshot')

    sub = filters.narrow(sel, scopes[scope], periods[period])
    d = selection.apply(df, sub)
    if d.empty:
        ui.empty_state()
        return
    prev_df = previous_year(sub)
    n = len(sub.turbines)
    k = fleet_kpis(d, sub.hours, n)
    p = fleet_kpis(prev_df, sub.hours, n) if prev_df is not None and not prev_df.empty else None
    py = sub.year - 1

    cards = [
        ('Net energy', f"{k['energy_mwh'] / 1000:,.2f}", 'GWh', *_delta(k['energy_mwh'], p and p['energy_mwh'], 'pct', '%', py)),
        ('Capacity factor', f"{k['cf_pct']:.1f}", '%', *_delta(k['cf_pct'], p and p['cf_pct'], 'diff', ' pp', py)),
        ('Average wind speed', f"{k['mean_wind']:.1f}", 'm/s', *_delta(k['mean_wind'], p and p['mean_wind'], 'diff', ' m/s', py)),
        ('Availability', f"{k['availability_pct']:.1f}", '%',
         *_delta(k['availability_pct'], p and p['availability_pct'], 'diff', ' pp', py)),
    ]
    for col, card in zip(st.columns(4), cards, strict=True):
        with col:
            st.html(ui.kpi(*card))

    left, right = st.columns([728, 384])
    with left, st.container(key='card_fo_monthly', height=492):
        m = resample_energy(d, 'MS')
        ui.card_head('Monthly energy', f'Net export · MWh  /  {filters.range_label(sub.start, sub.end)}',
                     ui.pill(f"{k['energy_mwh']:,.0f} MWh"))
        best = m.idxmax() if m.notna().any() else None
        colors = [ui.TEAL if i == best else ui.BAR for i in m.index]
        fig = go.Figure(go.Bar(x=m.index.strftime('%b'), y=m, marker=dict(color=colors, cornerradius=3),
                               hovertemplate='%{x}: %{y:,.0f} MWh<extra></extra>'))
        ui.base_layout(fig, 330, bargap=0.46, margin=dict(l=4, r=4, t=28, b=4), annotations=[ui.axis_title('MWh')])
        ui.chart(fig, key='fo_monthly')
        if best is not None and m.count() > 1:
            worst = m.idxmin()
            wind = d.set_index('timestamp').wind_ms.resample('MS').mean()
            signal = (f'{best:%B} leads generation ({m[best]:,.0f} MWh); {worst:%B} is lowest ({m[worst]:,.0f} MWh) '
                      f'with mean wind {wind[worst]:.1f} vs {wind[best]:.1f} m/s.')
        else:
            signal = 'Select more than one month to compare generation across the year.'
        st.html(f'<div class="k-rule"></div><div class="k-eyebrow" style="margin-top:8px">SEASONAL SIGNAL</div>'
                f'<div class="k-small" style="margin-top:4px">{ui.esc(signal)}</div>')

    with right, st.container(key='card_fo_ranking', height=492):
        s = fleet_summary(d, sub.hours).sort_values('energy_mwh', ascending=False)
        ui.card_head('Turbine ranking', 'Sorted by net energy' + (' in the period' if not filters.is_full_year(sub) else ''))
        rows = ''.join(
            f'<tr><td class="n">{i:02d}</td><td class="b">{r["name"]}</td><td>{r.energy_mwh / 1000:.2f} GWh</td>'
            f'<td class="m">{r.cf_pct:.1f}%</td></tr>' for i, (_, r) in enumerate(s.iterrows(), 1))
        st.html(f'<table class="k-table" style="margin-top:8px"><tr><th colspan="2">TURBINE</th><th>ENERGY</th>'
                f'<th>CF</th></tr>{rows}<tr><td colspan="2" style="border:0;font-weight:600;padding-top:24px">'
                f'Fleet total</td><td style="border:0;font-weight:600;color:{ui.TEAL};padding-top:24px">'
                f"{k['energy_mwh'] / 1000:.2f} GWh</td><td style=\"border:0;font-weight:600;color:{ui.TEAL};"
                f"padding-top:24px\">{k['cf_pct']:.1f}%</td></tr></table>"
                '<div class="k-tiny" style="margin-top:6px">2.05 MW rated capacity per turbine</div>')
