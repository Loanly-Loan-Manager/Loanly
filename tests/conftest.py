"""Shared pytest fixtures.

Each test gets a fresh SQLite file with the demo data, so tests never touch your local database.

    def test_something(client, login_client):
        login_client()                       # logged in as Alex Johnson (client)
        response = client.get("/dashboard")
"""
import pytest

from loanly import create_app
from loanly.db import get_db
from loanly.seed import DEMO_PASSWORD


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.sqlite"),
        "DATABASE_URL": None,
        "SECRET_KEY": "test",
    })
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    """Run queries inside the app:  db.execute("SELECT ...").fetchone()"""
    with app.app_context():
        yield get_db()


def _login(client, email):
    return client.post("/login", data={"email": email, "password": DEMO_PASSWORD})


@pytest.fixture
def login_client(client):
    return lambda email="alex.johnson@example.com": _login(client, email)


@pytest.fixture
def login_admin(client):
    return lambda email="morgan.lee@example.com": _login(client, email)
