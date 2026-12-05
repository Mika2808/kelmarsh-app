"""Dashboard pages, in menu order. Each module has NAME, DESCRIPTION and render(sel, df)."""
from views import (
    events_performance,
    farm_overview,
    historical_analysis,
    turbine_comparison,
    wind_map,
    wind_seasonal,
)

PAGES = {v.NAME: v for v in (
    farm_overview, wind_map, historical_analysis, turbine_comparison, events_performance, wind_seasonal,
)}
