from marshmallow import Schema, fields, validate

from app.schemas.category import CategorySchema
from app.schemas.user import UserSchema


class PostCreateUpdateSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=1, max=500))
    body = fields.Str(required=True, validate=validate.Length(min=1))
    category_id = fields.Int(allow_none=True)


class PostSchema(Schema):
    id = fields.Int(dump_only=True)
    title = fields.Str()
    body = fields.Str()
    author_id = fields.Int(dump_only=True)
    category_id = fields.Int(allow_none=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    author = fields.Nested(UserSchema, only=("id", "email", "name", "created_at"))
    category = fields.Nested(CategorySchema, allow_none=True)
