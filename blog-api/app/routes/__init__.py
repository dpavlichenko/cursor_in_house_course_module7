from flask import Blueprint
from flask_restx import Api


def register_api(app):
    from app.routes.auth_ns import ns as auth_ns
    from app.routes.categories_ns import ns as categories_ns
    from app.routes.posts_ns import ns as posts_ns
    from app.routes.search_ns import ns as search_ns

    api_bp = Blueprint("api", __name__, url_prefix="/api")
    api = Api(
        api_bp,
        title="Blog API",
        version="1.0",
        description=(
            "Blog REST API with JWT authentication, posts, comments, categories, "
            "and keyword search. **Authorization:** use Authorize with value "
            "`Bearer <access_token>` after login."
        ),
        doc="/docs/",
        authorizations={
            "Bearer": {
                "type": "apiKey",
                "in": "header",
                "name": "Authorization",
                "description": "JWT: `Bearer <access_token>`",
            }
        },
        security="Bearer",
        validate=False,
    )
    api.add_namespace(auth_ns)
    api.add_namespace(posts_ns)
    api.add_namespace(categories_ns)
    api.add_namespace(search_ns)
    app.register_blueprint(api_bp)
