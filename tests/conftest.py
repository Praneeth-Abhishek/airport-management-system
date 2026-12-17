import pytest
from fastapi.testclient import TestClient

from airport.api import create_app
from airport.db import connect, init_db


@pytest.fixture
def conn():
    """Fresh in-memory database with sample data for each test."""
    c = connect(":memory:")
    init_db(c)
    yield c
    c.close()


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as c:
        yield c
