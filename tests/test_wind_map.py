import pandas as pd

from components.wind_map import render


def test_render_fills_template(year_data):
    d = year_data[year_data.timestamp < pd.Timestamp('2024-01-02', tz='UTC')]
    html = render(d, [1, 2, 3, 4, 5, 6])
    assert '__DATA__' not in html
    assert '__TURBINES__' not in html
    assert 'requestAnimationFrame' in html
