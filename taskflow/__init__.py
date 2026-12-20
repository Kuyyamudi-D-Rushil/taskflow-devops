import logging
import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from taskflow.config import CONFIG_MAP, ProductionConfig
from taskflow.models import db
from taskflow.routes import main_bp


def _configure_logging(app: Flask) -> None:
    log_level_name = str(app.config.get("LOG_LEVEL", "INFO")).upper()
    log_level = getattr(logging, log_level_name, logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    app.logger.setLevel(log_level)


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def handle_not_found(error: HTTPException):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Requested resource was not found."}), 404
        return jsonify({"error": "Page not found."}), 404

    @app.errorhandler(500)
    def handle_internal_error(error: Exception):
        app.logger.exception("Unhandled application error")
        return jsonify({"error": "An unexpected internal error occurred."}), 500


def create_app(config_name: str | None = None) -> Flask:
    """Application factory for TaskFlow."""
    app = Flask(__name__)

    env_name = config_name or os.environ.get("FLASK_ENV", "production")
    config_cls = CONFIG_MAP.get(env_name, ProductionConfig)
    app.config.from_object(config_cls)

    _configure_logging(app)

    db.init_app(app)
    app.register_blueprint(main_bp)
    _register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app
