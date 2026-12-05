"""Smoke test: every page renders without an exception, using the small fixture database."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from views import PAGES

APP = str(Path(__file__).resolve().parents[1] / 'app.py')


@pytest.mark.parametrize('page', list(PAGES))
def test_page_renders(page, db_file, monkeypatch):
    monkeypatch.setenv('KELMARSH_DB', str(db_file))
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.radio[0].set_value(page).run()
    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]
    assert at.sidebar.radio[0].value == page
