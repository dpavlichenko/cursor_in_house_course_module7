from marshmallow import Schema, fields, validate

from app.schemas.user import UserSchema


class CommentCreateSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1, max=5000))


class CommentSchema(Schema):
    id = fields.Int(dump_only=True)
    post_id = fields.Int(dump_only=True)
    content = fields.Str()
    created_at = fields.DateTime(dump_only=True)
    user = fields.Nested(UserSchema, only=("id", "email", "name", "created_at"))
