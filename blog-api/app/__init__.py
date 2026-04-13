from flask import Flask, jsonify
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from config import config_by_name
from app.extensions import cache, db, jwt, ma, migrate


def _register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(err):
        return jsonify({"error": "Validation error", "details": err.messages}), 422

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(err):
        return jsonify(
            {"error": "Database constraint violation", "details": {"_global": [str(err.orig)]}}
        ), 400

    @app.errorhandler(404)
    def handle_not_found(err):
        return jsonify({"error": "Not found", "details": {}}), 404

    @app.errorhandler(403)
    def handle_forbidden(err):
        return jsonify({"error": "Forbidden", "details": {}}), 403

    @app.errorhandler(401)
    def handle_unauthorized(err):
        return jsonify({"error": "Unauthorized", "details": {}}), 401

    @app.errorhandler(500)
    def handle_internal(err):
        return jsonify({"error": "Internal server error", "details": {}}), 500


def _register_jwt_handlers(app):
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token has expired", "details": {}}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({"error": "Invalid token", "details": {}}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({"error": "Authorization required", "details": {}}), 401


def _seed_categories_if_empty():
    from app.models import Category

    if Category.query.count() > 0:
        return
    seed = [
        ("Technology", "technology"),
        ("Lifestyle", "lifestyle"),
        ("News", "news"),
    ]
    for name, slug in seed:
        db.session.add(Category(name=name, slug=slug))
    db.session.commit()


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    ma.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    cache.init_app(app)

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
        return {"service": "blog-api", "docs": "/api/docs"}, 200

    with app.app_context():
        db.create_all()
        _seed_categories_if_empty()

    return app
