"""Options for the local filter row of each page. Local filters narrow the global sidebar selection."""
import datetime as dt

from kelmarsh.selection import Selection


def _clip(sel: Selection, a: dt.date, b: dt.date):
    a, b = max(a, sel.start), min(b, sel.end)
    return (a, b) if a <= b else None


def is_full_year(sel: Selection) -> bool:
    return sel.start == dt.date(sel.year, 1, 1) and sel.end == dt.date(sel.year, 12, 31)


def periods(sel: Selection, months: bool = True) -> dict[str, tuple[dt.date, dt.date]]:
    """'Full year · 2024' (or 'Selected range'), quarters and optionally months, clipped to the selection."""
    out = {(f'Full year · {sel.year}' if is_full_year(sel) else 'Selected range'): (sel.start, sel.end)}
    for q in range(4):
        r = _clip(sel, dt.date(sel.year, 3 * q + 1, 1), _month_end(sel.year, 3 * q + 3))
        if r:
            out[f'Q{q + 1} · {sel.year}'] = r
    if months:
        for m in range(1, 13):
            r = _clip(sel, dt.date(sel.year, m, 1), _month_end(sel.year, m))
            if r:
                out[f'{dt.date(sel.year, m, 1):%B %Y}'] = r
    return out


def months(sel: Selection) -> dict[str, dt.date]:
    """Calendar months overlapping the selection: label -> first day."""
    return {f'{dt.date(sel.year, m, 1):%B %Y}': dt.date(sel.year, m, 1) for m in range(1, 13)
            if _clip(sel, dt.date(sel.year, m, 1), _month_end(sel.year, m))}


def scopes(sel: Selection) -> dict[str, tuple[int, ...]]:
    """'All 6 turbines' plus each selected turbine on its own."""
    n = len(sel.turbines)
    out = {f'All {n} turbines' if n > 1 else f'Kelmarsh {sel.turbines[0]}': sel.turbines}
    if n > 1:
        out.update({f'Kelmarsh {t}': (t,) for t in sel.turbines})
    return out


def narrow(sel: Selection, turbines: tuple[int, ...], period: tuple[dt.date, dt.date]) -> Selection:
    return Selection(sel.year, turbines, period[0], period[1])


def range_label(a: dt.date, b: dt.date) -> str:
    if a.day == 1 and b == _month_end(b.year, b.month):
        return f'{a:%b}–{b:%b %Y}' if a.month != b.month else f'{a:%B %Y}'
    return f'{a:%d %b} – {b:%d %b %Y}'


def _month_end(year: int, month: int) -> dt.date:
    return (dt.date(year + month // 12, month % 12 + 1, 1) - dt.timedelta(days=1))
