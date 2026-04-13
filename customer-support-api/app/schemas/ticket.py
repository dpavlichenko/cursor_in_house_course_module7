import re

from marshmallow import Schema, fields, post_dump, validate

PRIORITIES = ("low", "medium", "high", "urgent")
CATEGORIES = ("technical", "billing", "general", "feature_request")
STATUSES = (
    "open",
    "assigned",
    "in_progress",
    "waiting",
    "resolved",
    "closed",
    "reopened",
)

SUBJECT_RE = re.compile(r"^[a-zA-Z0-9\s\-_.,!?'\"():;/]+$")


def _subject_validate(value):
    if not SUBJECT_RE.match(value):
        raise validate.ValidationError(
            "Only alphanumeric and common punctuation allowed."
        )


class TicketCreateSchema(Schema):
    subject = fields.Str(
        required=True,
        validate=[
            validate.Length(min=5, max=200),
            _subject_validate,
        ],
    )
    description = fields.Str(
        required=True, validate=validate.Length(min=20, max=5000)
    )
    priority = fields.Str(
        required=True, validate=validate.OneOf(PRIORITIES)
    )
    category = fields.Str(
        required=True, validate=validate.OneOf(CATEGORIES)
    )
    customer_email = fields.Email(required=True)
    auto_assign = fields.Bool(load_default=False)


class TicketUpdateSchema(Schema):
    subject = fields.Str(
        validate=[
            validate.Length(min=5, max=200),
            _subject_validate,
        ],
        allow_none=True,
    )
    description = fields.Str(
        validate=validate.Length(min=20, max=5000), allow_none=True
    )


class StatusUpdateSchema(Schema):
    new_status = fields.Str(required=True, validate=validate.OneOf(STATUSES))


class PriorityUpdateSchema(Schema):
    new_priority = fields.Str(
        required=True, validate=validate.OneOf(PRIORITIES)
    )
    reason = fields.Str(required=True, validate=validate.Length(min=3, max=2000))


class AssignSchema(Schema):
    agent_id = fields.Int(required=True)


class TicketDumpSchema(Schema):
    id = fields.Int()
    ticket_number = fields.Str()
    subject = fields.Str()
    description = fields.Str()
    status = fields.Str()
    priority = fields.Str()
    category = fields.Str()
    customer_email = fields.Str()
    customer_id = fields.Int(allow_none=True)
    assigned_to_id = fields.Int(allow_none=True)
    created_at = fields.DateTime()
    updated_at = fields.DateTime()
    resolved_at = fields.DateTime(allow_none=True)
    closed_at = fields.DateTime(allow_none=True)
    reopened_at = fields.DateTime(allow_none=True)
    first_response_at = fields.DateTime(allow_none=True)
    sla_response_due_at = fields.DateTime(allow_none=True)
    sla_resolution_due_at = fields.DateTime(allow_none=True)
    sla_breached_at = fields.DateTime(allow_none=True)
    sla_warning_sent_at = fields.DateTime(allow_none=True)

    @post_dump(pass_original=True)
    def add_sla_at_risk(self, data, original, **kwargs):
        from datetime import datetime, timezone

        from app.services.sla import is_sla_at_risk, is_sla_breached

        now = datetime.now(timezone.utc)
        res_due = original.sla_resolution_due_at
        breached = is_sla_breached(now, res_due)
        data["sla_at_risk"] = bool(
            (not breached) and is_sla_at_risk(now, res_due)
        )
        return data
