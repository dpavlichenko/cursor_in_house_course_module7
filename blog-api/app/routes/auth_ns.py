from flask import request
from flask_jwt_extended import create_access_token
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import User
from app.schemas import LoginSchema, RegisterSchema, UserSchema
from app.utils.errors import json_error

ns = Namespace("auth", description="Authentication", path="/auth")

register_model = ns.model(
    "RegisterRequest",
    {
        "email": fields.String(required=True, description="User email"),
        "password": fields.String(required=True, description="Password (min 8 chars)"),
        "name": fields.String(required=True, description="Display name"),
    },
)

login_model = ns.model(
    "LoginRequest",
    {
        "email": fields.String(required=True),
        "password": fields.String(required=True),
    },
)

token_response = ns.model(
    "TokenResponse",
    {
        "access_token": fields.String(description="JWT access token"),
        "user": fields.Raw(description="User object"),
    },
)


@ns.route("/register")
class Register(Resource):
    @ns.expect(register_model, validate=False)
    @ns.doc(
        responses={
            201: "User created",
            400: "Validation or duplicate email",
            422: "Schema validation failed",
        }
    )
    def post(self):
        try:
            data = RegisterSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return json_error("Validation error", err.messages, 422)

        if User.query.filter_by(email=data["email"].lower()).first():
            return json_error("Email already registered", {"email": ["already exists"]}, 400)

        user = User(
            email=data["email"].lower(),
            password_hash=generate_password_hash(data["password"]),
            name=data["name"],
        )
        db.session.add(user)
        db.session.commit()

        token = create_access_token(identity=str(user.id))
        user_dump = UserSchema().dump(user)
        return {"access_token": token, "user": user_dump}, 201


@ns.route("/login")
class Login(Resource):
    @ns.expect(login_model, validate=False)
    @ns.doc(
        responses={
            200: "OK",
            401: "Invalid credentials",
            422: "Schema validation failed",
        }
    )
    def post(self):
        try:
            data = LoginSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return json_error("Validation error", err.messages, 422)

        user = User.query.filter_by(email=data["email"].lower()).first()
        if not user or not check_password_hash(user.password_hash, data["password"]):
            return json_error("Invalid email or password", {}, 401)

        token = create_access_token(identity=str(user.id))
        return {"access_token": token, "user": UserSchema().dump(user)}, 200
