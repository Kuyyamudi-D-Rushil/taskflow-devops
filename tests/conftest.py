import pytest

from taskflow import create_app
from taskflow.models import db


@pytest.fixture()
def app():
    """Create and configure a fresh Flask app instance for each test."""
    application = create_app("testing")

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Provide a Flask test client."""
    return app.test_client()
