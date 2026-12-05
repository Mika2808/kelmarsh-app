import datetime as dt

import pandas as pd
import streamlit as st

from components import filters, ui
from components.data import event_summary, month_quality, validation_rules
from kelmarsh.metrics import busiest_day, state_runs
from kelmarsh.selection import one_day
from kelmarsh.services.events import EVENT_TYPES

NAME = 'Events & Performance'
DESCRIPTION = 'Investigate downtime, operational events and data integrity.'
LEGEND = [('Generating', ui.GREEN), ('Idle', '#c3ced8'), ('Curtailed', '#cc973f'), ('Fault', ui.RED),
          ('No data', '#a5b2bf')]


def render(sel, df):
    months = filters.months(sel)
    c1, c2, c3, c4 = st.columns([164, 184, 184, 596], vertical_alignment='center')
    month_label = c1.selectbox('Month', list(months), key=f'ev_month_{sel.year}')
    first = months[month_label]
    last = (pd.Timestamp(first) + pd.offsets.MonthEnd(0)).date()
    a, b = max(first, sel.start), min(last, sel.end)
    kind = c2.selectbox('Event types', ['All event types', *EVENT_TYPES.values()], key='ev_types')
    days = [a + dt.timedelta(days=i) for i in range((b - a).days + 1)]
    day = c3.selectbox('Day', days, index=days.index(busiest_day(df, a, b)),
                       format_func=lambda d: f'{d:%d %b} · timeline', key=f'ev_day_{first}')
    with c4:
        ui.hint('UTC  /  10-minute event intervals')

    with st.container(key='card_ev_timeline', height=300):
        ui.card_head('Turbine event timeline', f'{day:%d %B %Y} · state by 10-minute interval',
                     ui.legend([(c, s) for s, c in LEGEND], shape='dot'))
        st.html(_timeline(one_day(df, day), sel.turbines))

    types = tuple(EVENT_TYPES) if kind == 'All event types' else tuple(k for k, v in EVENT_TYPES.items() if v == kind)
    left, right = st.columns([744, 368])
    with left, st.container(key='card_ev_counts', height=304):
        scope = 'fleet total' if len(sel.turbines) == 6 else f'{len(sel.turbines)} turbines'
        ui.card_head('Event count and duration', f'{filters.range_label(a, b)} · {scope} · events starting in period')
        st.html(_event_table(event_summary(sel.turbines, a, b, types)))
    with right, st.container(key='card_ev_quality', height=304):
        q = month_quality(sel.turbines, first)
        ui.card_head('Data quality', f'{first:%B %Y} · {q["expected_rows"]:,} expected records')
        pct = q['completeness_pct']

        def row(label, n, good):
            color = ui.GREEN if good else ui.AMBER
            return (f'<div style="display:flex;justify-content:space-between;font-size:11px;line-height:17px;'
                    f'padding:6.5px 0;color:{ui.MUTED}"><span>{label}</span><span style="font-weight:500;'
                    f'color:{color};width:50px">{n:,}</span></div>')

        st.html(f'<div style="display:flex;align-items:baseline;gap:56px;margin-top:10px">'
                f'<span style="font-weight:600;font-size:30px;line-height:36px;color:{ui.INK}">'
                f'{"—" if pct != pct else f"{pct:.1f}%"}</span><span class="k-small" style="font-size:12px">'
                f'Completeness</span></div><div style="height:6px;border-radius:3px;background:#e6edf1;margin:14px 0 '
                f'12px"><div style="height:6px;border-radius:3px;background:{ui.TEAL};width:{0 if pct != pct else pct:.1f}%">'
                f'</div></div>'
                + row('Missing intervals', q['missing_intervals'], q['missing_intervals'] == 0)
                + row('Invalid sensor values', q['invalid_rows'], q['invalid_rows'] == 0)
                + row('Duplicate timestamps', q['duplicate_timestamps'], q['duplicate_timestamps'] == 0))
        with st.expander('View validation rules'):
            r = validation_rules()
            r = r[r.table_name == 'scada_10min']
            st.html('<div class="k-tiny">' + ''.join(f'<div style="margin-bottom:4px"><b>{ui.esc(x.rule)}</b> — '
                                                     f'{ui.esc(x.description)}</div>' for x in r.itertuples()) + '</div>')


def _timeline(day: pd.DataFrame, turbines) -> str:
    runs = state_runs(day) if not day.empty else pd.DataFrame(columns=['turbine', 'status', 'start', 'length'])
    grid = ''.join(f'<i style="position:absolute;left:{h / 24 * 100:.3f}%;top:0;bottom:-6px;width:1px;'
                   f'background:{ui.LINE}"></i>' for h in range(0, 25, 4))
    rows = ''
    for t in turbines:
        segs = ''.join(
            f'<i title="{ui.esc(r.status)} · {r.start // 6:02d}:{r.start % 6 * 10:02d}–'
            f'{(r.start + r.length) // 6:02d}:{(r.start + r.length) % 6 * 10:02d}" style="position:absolute;'
            f'left:{r.start / 144 * 100:.3f}%;width:{r.length / 144 * 100:.3f}%;top:0;height:14px;'
            f'background:{ui.STATE_STYLE[r.status][0]}"></i>' for r in runs[runs.turbine == t].itertuples())
        rows += (f'<div style="display:flex;align-items:center;height:28px"><span style="width:120px;font-size:11px;'
                 f'font-weight:500;color:{ui.INK}">Kelmarsh {t}</span><span style="position:relative;flex:1;height:14px;'
                 f'border-radius:3px;overflow:hidden;background:#eef2f5">{segs}</span></div>')
    ticks = ''.join(f'<span style="position:absolute;left:{h / 24 * 100:.3f}%;transform:translateX(-50%)">'
                    f'{h:02d}:00</span>' for h in range(0, 25, 4))
    return (f'<div style="position:relative;margin-top:26px"><div style="position:absolute;left:120px;right:0;top:-10px;'
            f'bottom:0">{grid}</div><div style="position:relative">{rows}</div></div>'
            f'<div style="position:relative;margin:14px 0 0 120px;height:16px;font-size:10px;color:{ui.MUTED}">'
            f'{ticks}</div>')


def _event_table(e: pd.DataFrame) -> str:
    max_n, max_h = max(1, e.events.max()), max(1e-9, e.hours.max())
    head = (f'<div style="display:grid;grid-template-columns:192px 258px 1fr;font-weight:600;font-size:10px;'
            f'color:{ui.MUTED};margin-top:18px;letter-spacing:.02em"><span>EVENT TYPE</span><span>COUNT</span>'
            f'<span>DURATION · h</span></div>')
    rows = ''
    for k, r in e.iterrows():
        c = ui.EVENT_COLORS[k]
        rows += (f'<div style="display:grid;grid-template-columns:192px 258px 1fr;align-items:center;height:34px;'
                 f'font-size:12px;color:{ui.INK}"><span><i style="display:inline-block;width:8px;height:8px;'
                 f'border-radius:1px;background:{c};margin-right:12px"></i>{ui.esc(r.label)}</span>'
                 f'<span style="display:flex;align-items:center"><span style="width:184px;margin-right:18px">'
                 f'<i style="display:block;height:12px;width:{184 * r.events / max_n:.0f}px;background:{c}"></i></span>'
                 f'<span class="k-tiny">{r.events}</span></span><span style="display:flex;align-items:center">'
                 f'<span style="width:176px;margin-right:30px"><i style="display:block;height:12px;'
                 f'width:{176 * r.hours / max_h:.0f}px;background:{c}"></i></span>'
                 f'<span class="k-tiny">{r.hours:.1f}</span></span></div>')
    total_n, total_h = int(e.events.sum()), e.hours.sum()
    return (head + f'<div style="margin-top:6px">{rows}</div><div class="k-rule" style="margin-top:18px"></div>'
            f'<div style="display:flex;gap:56px;align-items:center;margin-top:12px"><b style="font-size:11px;'
            f'color:{ui.INK};font-weight:600">{total_n} events</b><span class="k-tiny">{total_h:.1f} turbine-hours of '
            f'recorded events; concurrent events may overlap.</span></div>')
