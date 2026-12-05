"""Single browser-side playback clock drives map, rotor, values and chart."""
import json
from pathlib import Path


def render(df, turbines):
    rows = df[['timestamp','turbine','wind_ms','direction_deg','rpm','power_mw','status']].copy()
    rows['timestamp'] = rows.timestamp.dt.strftime('%H:%M')
    # pandas JSON converts missing values to null, not invalid JSON NaN.
    data = rows.to_json(orient='records',double_precision=3)
    template = Path(__file__).with_name('wind_map.html').read_text(encoding='utf-8')
    return template.replace('__DATA__',data).replace('__TURBINES__',json.dumps([int(i) for i in turbines]))
