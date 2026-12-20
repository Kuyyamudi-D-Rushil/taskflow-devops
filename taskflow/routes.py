from datetime import UTC, datetime

from flask import Blueprint, current_app, jsonify, render_template, request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from taskflow.models import db
from taskflow.services.task_service import (
    DatabaseOperationError,
    TaskNotFoundError,
    ValidationError,
    create_task,
    delete_task,
    get_task_by_id,
    get_task_stats,
    list_tasks,
    toggle_task_status,
    update_task,
)

main_bp = Blueprint("main", __name__)


@main_bp.route("/", methods=["GET"])
def index():
    """Render the main TaskFlow dashboard."""
    tasks = list_tasks()
    stats = get_task_stats()
    return render_template(
        "index.html",
        tasks=[task.to_dict() for task in tasks],
        stats=stats,
        app_version=current_app.config.get("APP_VERSION", "1.0.0"),
        git_sha=current_app.config.get("GIT_SHA", "local"),
    )


@main_bp.route("/health", methods=["GET"])
def health_check():
    """Verify application and database connectivity."""
    payload = {
        "status": "healthy",
        "database": "connected",
        "version": current_app.config.get("APP_VERSION", "1.0.0"),
        "commit": current_app.config.get("GIT_SHA", "local"),
        "timestamp": datetime.now(UTC).isoformat(),
    }
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(payload), 200
    except SQLAlchemyError:
        current_app.logger.exception("Database health check failed")
        payload["status"] = "unhealthy"
        payload["database"] = "disconnected"
        return jsonify(payload), 503


@main_bp.route("/api/tasks", methods=["GET"])
def api_list_tasks():
    """Return filtered tasks and summary statistics."""
    search_query = request.args.get("q", "")
    status = request.args.get("status", "all")
    priority = request.args.get("priority", "all")

    try:
        tasks = list_tasks(search_query=search_query, status=status, priority=priority)
        stats = get_task_stats()
        return jsonify(
            {
                "tasks": [task.to_dict() for task in tasks],
                "stats": stats,
            }
        ), 200
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400


@main_bp.route("/api/tasks", methods=["POST"])
def api_create_task():
    """Create a new task from JSON payload."""
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid or missing JSON payload."}), 400

    try:
        task = create_task(payload)
        stats = get_task_stats()
        return jsonify(
            {
                "message": "Task created successfully.",
                "task": task.to_dict(),
                "stats": stats,
            }
        ), 201
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseOperationError as exc:
        current_app.logger.exception("Database error while creating task")
        return jsonify({"error": str(exc)}), 500


@main_bp.route("/api/tasks/<int:task_id>", methods=["GET"])
def api_get_task(task_id: int):
    """Retrieve a single task by ID."""
    try:
        task = get_task_by_id(task_id)
        return jsonify({"task": task.to_dict()}), 200
    except TaskNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404


@main_bp.route("/api/tasks/<int:task_id>", methods=["PUT", "PATCH"])
def api_update_task(task_id: int):
    """Update an existing task."""
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid or missing JSON payload."}), 400

    try:
        task = update_task(task_id, payload)
        stats = get_task_stats()
        return jsonify(
            {
                "message": "Task updated successfully.",
                "task": task.to_dict(),
                "stats": stats,
            }
        ), 200
    except TaskNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseOperationError as exc:
        current_app.logger.exception("Database error while updating task %s", task_id)
        return jsonify({"error": str(exc)}), 500


@main_bp.route("/api/tasks/<int:task_id>/toggle", methods=["PATCH"])
def api_toggle_task(task_id: int):
    """Toggle a task between pending and completed."""
    try:
        task = toggle_task_status(task_id)
        stats = get_task_stats()
        return jsonify(
            {
                "message": f"Task marked as {task.status}.",
                "task": task.to_dict(),
                "stats": stats,
            }
        ), 200
    except TaskNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except DatabaseOperationError as exc:
        current_app.logger.exception("Database error while toggling task %s", task_id)
        return jsonify({"error": str(exc)}), 500


@main_bp.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def api_delete_task(task_id: int):
    """Delete an existing task."""
    try:
        delete_task(task_id)
        stats = get_task_stats()
        return jsonify(
            {
                "message": "Task deleted successfully.",
                "stats": stats,
            }
        ), 200
    except TaskNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except DatabaseOperationError as exc:
        current_app.logger.exception("Database error while deleting task %s", task_id)
        return jsonify({"error": str(exc)}), 500


@main_bp.route("/api/stats", methods=["GET"])
def api_stats():
    """Return task summary statistics."""
    return jsonify({"stats": get_task_stats()}), 200
