import os

from flask import Flask
from flask_cors import CORS
from marshmallow import ValidationError
from werkzeug.exceptions import RequestEntityTooLarge

from config import config_by_name
from app.extensions import db, jwt, limiter, mail, ma, migrate
from app.utils.errors import prd_error, prd_validation_errors


def _register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation(err):
        return prd_validation_errors("Validation failed", err.messages)

    @app.errorhandler(RequestEntityTooLarge)
    def handle_too_large(_e):
        return prd_error(
            "Request body or file too large",
            "VALIDATION_ERROR",
            413,
            {"file": ["exceeds maximum allowed size"]},
        )

    @app.errorhandler(404)
    def handle_not_found(_e):
        return prd_error("Resource not found", "NOT_FOUND", 404)

    @app.errorhandler(403)
    def handle_forbidden(_e):
        return prd_error("Insufficient permissions", "FORBIDDEN", 403)

    @app.errorhandler(429)
    def handle_ratelimit(_e):
        return prd_error(
            "Too many requests", "RATE_LIMIT_EXCEEDED", 429
        )

    @app.errorhandler(500)
    def handle_internal(_e):
        return prd_error(
            "Internal server error", "INTERNAL_ERROR", 500
        )


def _register_jwt_handlers(app):
    @jwt.expired_token_loader
    def expired_token(_a, _b):
        return prd_error("Token has expired", "UNAUTHORIZED", 401)

    @jwt.invalid_token_loader
    def invalid_token(_e):
        return prd_error("Invalid token", "UNAUTHORIZED", 401)

    @jwt.unauthorized_loader
    def missing_token(_e):
        return prd_error("Authentication required", "UNAUTHORIZED", 401)


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    ma.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    app.config.setdefault("RATELIMIT_DEFAULT", "100 per minute")
    limiter.init_app(app)
    CORS(app)

    from app import models  # noqa: F401

    _register_error_handlers(app)
    _register_jwt_handlers(app)

    from app.routes import register_api

    register_api(app)

    @app.route("/health")
    def health():
        return {"status": "ok"}, 200

    @app.route("/")
    def root():
        return {
            "service": "customer-support-api",
            "docs": "/api/docs",
        }, 200

    with app.app_context():
        db.create_all()
        upload = app.config.get("UPLOAD_FOLDER", "uploads")
        os.makedirs(upload, exist_ok=True)

    return app
