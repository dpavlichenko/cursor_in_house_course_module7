from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_mail import Mail
from flask_marshmallow import Marshmallow
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
ma = Marshmallow()
jwt = JWTManager()
migrate = Migrate()
mail = Mail()


def rate_limit_key():
    try:
        from flask_jwt_extended import get_jwt_identity

        uid = get_jwt_identity()
        if uid is not None:
            return f"jwt:{uid}"
    except RuntimeError:
        pass
    return get_remote_address()


limiter = Limiter(key_func=rate_limit_key)
