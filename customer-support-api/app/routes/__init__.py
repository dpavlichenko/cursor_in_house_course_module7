from flask import Blueprint
from flask_restx import Api


def register_api(app):
    from app.routes.admin_ns import ns as admin_ns
    from app.routes.agents_ns import ns as agents_ns
    from app.routes.auth_ns import ns as auth_ns
    from app.routes.tickets_ns import ns as tickets_ns
    from app.routes.users_ns import ns as users_ns

    api_bp = Blueprint("api", __name__, url_prefix="/api")
    api = Api(
        api_bp,
        title="Customer Support API",
        version="1.0",
        description=(
            "Ticket system per PRD. Use Authorize with `Bearer <access_token>`."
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
    api.add_namespace(tickets_ns)
    api.add_namespace(users_ns)
    api.add_namespace(agents_ns)
    api.add_namespace(admin_ns)
    app.register_blueprint(api_bp)
