import pytest

from kelmarsh import db
from tests import fixture_db


@pytest.fixture(scope='session')
def db_file(tmp_path_factory):
    path = tmp_path_factory.mktemp('db') / 'fixture.duckdb'
    fixture_db.build(path)
    return path


@pytest.fixture(scope='session')
def con(db_file):
    c = db.connect(db_file)
    yield c
    c.close()


@pytest.fixture(scope='session')
def year_data(con):
    return db.load_year(con, 2024)
