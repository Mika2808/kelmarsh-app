"""Small geometry helpers for the wind map."""
import math

import pandas as pd

COMPASS = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']
M_PER_DEG_LAT = 110_540


def compass(deg: float) -> str:
    """16-point compass name for a direction in degrees."""
    return COMPASS[int((deg % 360) / 22.5 + 0.5) % 16]


def project(turbines: pd.DataFrame, width: float, height: float, margin_x: float, margin_y: float):
    """Map lat/lon to pixel positions (y down) inside width x height, keeping true scale.

    Returns ({turbine_id: (x, y)}, pixels_per_metre).
    """
    lat0 = turbines.lat.mean()
    m_per_deg_lon = 111_320 * math.cos(math.radians(lat0))
    xm = (turbines.lon - turbines.lon.mean()) * m_per_deg_lon
    ym = (turbines.lat - lat0) * M_PER_DEG_LAT
    span_x, span_y = max(xm.max() - xm.min(), 1), max(ym.max() - ym.min(), 1)
    scale = min((width - 2 * margin_x) / span_x, (height - 2 * margin_y) / span_y)
    cx, cy = (xm.max() + xm.min()) / 2, (ym.max() + ym.min()) / 2
    pos = {int(t): (width / 2 + (xm[t] - cx) * scale, height / 2 - (ym[t] - cy) * scale) for t in turbines.index}
    return pos, scale
