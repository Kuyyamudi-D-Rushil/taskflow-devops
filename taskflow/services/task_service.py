from datetime import date

from sqlalchemy import case, func, or_
from sqlalchemy.exc import SQLAlchemyError

from taskflow.models import VALID_PRIORITIES, VALID_STATUSES, Task, db


class ValidationError(ValueError):
    """Raised when client-supplied task data fails validation."""


class TaskNotFoundError(LookupError):
    """Raised when a requested task does not exist."""


class DatabaseOperationError(RuntimeError):
    """Raised when a database operation fails unexpectedly."""


def _parse_due_date(raw_due_date: str | None) -> date | None:
    if raw_due_date is None or raw_due_date == "":
        return None
    if isinstance(raw_due_date, date):
        return raw_due_date
    if not isinstance(raw_due_date, str):
        raise ValidationError("Due date must be an ISO date string (YYYY-MM-DD).")
    try:
        return date.fromisoformat(raw_due_date.strip())
    except ValueError as exc:
        raise ValidationError("Due date must be in YYYY-MM-DD format.") from exc


def _validate_title(title: object) -> str:
    if not isinstance(title, str):
        raise ValidationError("Task title must be a string.")
    cleaned = title.strip()
    if not cleaned:
        raise ValidationError("Task title is required.")
    if len(cleaned) > 140:
        raise ValidationError("Task title must not exceed 140 characters.")
    return cleaned


def _validate_description(description: object) -> str:
    if description is None:
        return ""
    if not isinstance(description, str):
        raise ValidationError("Task description must be a string.")
    cleaned = description.strip()
    if len(cleaned) > 2000:
        raise ValidationError("Task description must not exceed 2000 characters.")
    return cleaned


def _validate_status(status: object) -> str:
    if not isinstance(status, str) or status.strip().lower() not in VALID_STATUSES:
        raise ValidationError(f"Status must be one of: {', '.join(VALID_STATUSES)}.")
    return status.strip().lower()


def _validate_priority(priority: object) -> str:
    if not isinstance(priority, str) or priority.strip().lower() not in VALID_PRIORITIES:
        raise ValidationError(f"Priority must be one of: {', '.join(VALID_PRIORITIES)}.")
    return priority.strip().lower()


def list_tasks(
    search_query: str = "",
    status: str = "all",
    priority: str = "all",
) -> list[Task]:
    """Return tasks filtered by optional search text, status, and priority."""
    query = Task.query

    if search_query and search_query.strip():
        pattern = f"%{search_query.strip()}%"
        query = query.filter(
            or_(
                Task.title.ilike(pattern),
                Task.description.ilike(pattern),
            )
        )

    if status and status != "all":
        validated_status = _validate_status(status)
        query = query.filter(Task.status == validated_status)

    if priority and priority != "all":
        validated_priority = _validate_priority(priority)
        query = query.filter(Task.priority == validated_priority)

    return query.order_by(Task.created_at.desc(), Task.id.desc()).all()


def get_task_by_id(task_id: int) -> Task:
    """Fetch a single task by primary key or raise TaskNotFoundError."""
    task = db.session.get(Task, task_id)
    if task is None:
        raise TaskNotFoundError(f"Task with ID {task_id} was not found.")
    return task


def create_task(payload: dict) -> Task:
    """Validate payload and persist a new task."""
    if not isinstance(payload, dict):
        raise ValidationError("Request payload must be a JSON object.")

    title = _validate_title(payload.get("title"))
    description = _validate_description(payload.get("description", ""))
    priority = _validate_priority(payload.get("priority", "medium"))
    status = _validate_status(payload.get("status", "pending"))
    due_date = _parse_due_date(payload.get("due_date"))

    task = Task(
        title=title,
        description=description,
        priority=priority,
        status=status,
        due_date=due_date,
    )

    try:
        db.session.add(task)
        db.session.commit()
        return task
    except SQLAlchemyError as exc:
        db.session.rollback()
        raise DatabaseOperationError("Failed to save task to the database.") from exc


def update_task(task_id: int, payload: dict) -> Task:
    """Update an existing task with validated fields."""
    if not isinstance(payload, dict):
        raise ValidationError("Request payload must be a JSON object.")

    task = get_task_by_id(task_id)

    if "title" in payload:
        task.title = _validate_title(payload["title"])
    if "description" in payload:
        task.description = _validate_description(payload["description"])
    if "priority" in payload:
        task.priority = _validate_priority(payload["priority"])
    if "status" in payload:
        task.status = _validate_status(payload["status"])
    if "due_date" in payload:
        task.due_date = _parse_due_date(payload["due_date"])

    try:
        db.session.commit()
        return task
    except SQLAlchemyError as exc:
        db.session.rollback()
        raise DatabaseOperationError("Failed to update task in the database.") from exc


def toggle_task_status(task_id: int) -> Task:
    """Toggle task status between 'pending' and 'completed'."""
    task = get_task_by_id(task_id)
    task.status = "completed" if task.status == "pending" else "pending"

    try:
        db.session.commit()
        return task
    except SQLAlchemyError as exc:
        db.session.rollback()
        raise DatabaseOperationError("Failed to toggle task status.") from exc


def delete_task(task_id: int) -> None:
    """Delete an existing task from the database."""
    task = get_task_by_id(task_id)

    try:
        db.session.delete(task)
        db.session.commit()
    except SQLAlchemyError as exc:
        db.session.rollback()
        raise DatabaseOperationError("Failed to delete task from the database.") from exc


def get_task_stats() -> dict:
    """Compute aggregate task counts and completion percentage."""
    row = db.session.query(
        func.count(Task.id).label("total"),
        func.coalesce(
            func.sum(case((Task.status == "completed", 1), else_=0)),
            0,
        ).label("completed"),
        func.coalesce(
            func.sum(case((Task.status == "pending", 1), else_=0)),
            0,
        ).label("pending"),
        func.coalesce(
            func.sum(
                case(
                    ((Task.priority == "high") & (Task.status == "pending"), 1),
                    else_=0,
                )
            ),
            0,
        ).label("high_priority_pending"),
    ).one()

    total = int(row.total or 0)
    completed = int(row.completed or 0)
    pending = int(row.pending or 0)
    high_priority_pending = int(row.high_priority_pending or 0)
    completion_rate = round((completed / total) * 100, 1) if total > 0 else 0.0

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "high_priority_pending": high_priority_pending,
        "completion_rate": completion_rate,
    }
