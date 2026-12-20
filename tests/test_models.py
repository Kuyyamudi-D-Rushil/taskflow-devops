from datetime import date

from taskflow.config import normalize_database_url
from taskflow.models import Task, db


def test_task_model_defaults_and_serialization(app):
    """Task model sets expected defaults and serializes cleanly."""
    with app.app_context():
        task = Task(
            title="Configure CI workflow",
            description="Add Ruff and Pytest stages",
            priority="high",
            due_date=date(2026, 12, 31),
        )
        db.session.add(task)
        db.session.commit()

        serialized = task.to_dict()
        assert serialized["id"] is not None
        assert serialized["title"] == "Configure CI workflow"
        assert serialized["description"] == "Add Ruff and Pytest stages"
        assert serialized["status"] == "pending"
        assert serialized["priority"] == "high"
        assert serialized["due_date"] == "2026-12-31"
        assert serialized["created_at"] is not None
        assert "Configure CI workflow" in repr(task)


def test_normalize_database_url_handles_postgres_schemes():
    """Render/Heroku postgres URLs are normalized for SQLAlchemy + psycopg3."""
    assert normalize_database_url(None) == "sqlite:///taskflow.db"
    assert (
        normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert normalize_database_url("sqlite:///local.db") == "sqlite:///local.db"
