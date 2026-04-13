from marshmallow import Schema, fields, validate


class CommentCreateSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1, max=10000))
    is_internal = fields.Bool(load_default=False)


class CommentDumpSchema(Schema):
    id = fields.Int()
    ticket_id = fields.Int()
    user_id = fields.Int()
    content = fields.Str()
    is_internal = fields.Bool()
    created_at = fields.DateTime()
