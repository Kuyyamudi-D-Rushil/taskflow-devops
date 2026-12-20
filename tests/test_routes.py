from sqlalchemy.exc import SQLAlchemyError

from taskflow.models import db


def test_app_initialization(app):
    """Application initializes in testing mode with isolated database."""
    assert app.config["TESTING"] is True
    assert "sqlite" in app.config["SQLALCHEMY_DATABASE_URI"]


def test_homepage_renders_dashboard(client):
    """GET / returns 200 and renders the TaskFlow dashboard."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"TaskFlow" in response.data
    assert b"Task Dashboard" in response.data


def test_health_endpoint_healthy(client):
    """GET /health returns 200 when database connectivity succeeds."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert "timestamp" in data


def test_health_endpoint_unhealthy_on_db_failure(app, client, monkeypatch):
    """GET /health returns 503 when database query raises SQLAlchemyError."""

    def failing_execute(*args, **kwargs):
        raise SQLAlchemyError("Simulated connection failure")

    with app.app_context():
        monkeypatch.setattr(db.session, "execute", failing_execute)
        response = client.get("/health")

    assert response.status_code == 503
    data = response.get_json()
    assert data["status"] == "unhealthy"
    assert data["database"] == "disconnected"


def test_unknown_api_route_returns_404_json(client):
    """Unknown API route returns structured 404 JSON."""
    response = client.get("/api/nonexistent")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Requested resource was not found."
