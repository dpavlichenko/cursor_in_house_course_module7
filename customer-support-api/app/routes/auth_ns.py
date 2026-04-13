from flask import request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from flask_restx import Namespace, Resource
from marshmallow import ValidationError

from app.extensions import db
from app.models import User
from app.schemas import LoginSchema, RegisterSchema, UserDumpSchema
from app.utils.errors import prd_error, prd_validation_errors
from app.utils.passwords import hash_password, verify_password

ns = Namespace("auth", description="Authentication", path="/auth")


@ns.route("/register")
class Register(Resource):
    def post(self):
        try:
            data = RegisterSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)

        if User.query.filter_by(email=data["email"].lower()).first():
            return prd_error(
                "Email already registered",
                "CONFLICT",
                409,
                {"email": ["already exists"]},
            )

        user = User(
            name=data["name"],
            email=data["email"].lower(),
            password_hash=hash_password(data["password"]),
            role="customer",
            availability_status="offline",
            expertise_areas=[],
        )
        db.session.add(user)
        db.session.commit()

        token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role},
        )
        return {
            "access_token": token,
            "user": UserDumpSchema().dump(user),
        }, 201


@ns.route("/login")
class Login(Resource):
    def post(self):
        try:
            data = LoginSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)

        user = User.query.filter_by(email=data["email"].lower()).first()
        if not user or not verify_password(data["password"], user.password_hash):
            return prd_error(
                "Invalid email or password",
                "UNAUTHORIZED",
                401,
            )

        token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role},
        )
        return {
            "access_token": token,
            "user": UserDumpSchema().dump(user),
        }, 200


@ns.route("/logout")
class Logout(Resource):
    @jwt_required()
    def post(self):
        return {"message": "Logged out (discard client token)"}, 200


@ns.route("/me")
class Me(Resource):
    @jwt_required()
    def get(self):
        uid = int(get_jwt_identity())
        user = db.session.get(User, uid)
        if not user:
            return prd_error("User not found", "NOT_FOUND", 404)
        return UserDumpSchema().dump(user), 200
