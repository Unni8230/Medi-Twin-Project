from marshmallow import Schema, ValidationError, fields, validates, validates_schema
from marshmallow.validate import Length, OneOf, Regexp

from app.auth.schemas import DMYDate, NON_EMPTY_PASSWORD, validate_indian_phone
from app.models.patient_link import RELATIONSHIPS


class CreateDependentSchema(Schema):
    name = fields.String(required=True, validate=Length(min=1, max=120))
    gender = fields.String(required=True, validate=OneOf(["male", "female", "other"]))
    date_of_birth = DMYDate(required=True)
    phone_number = fields.String(required=True, validate=validate_indian_phone)
    email = fields.Email(required=True, validate=Length(max=255))
    password = fields.String(required=True, validate=NON_EMPTY_PASSWORD)
    relationship = fields.String(required=True, validate=OneOf(list(RELATIONSHIPS)))

    @validates("name")
    def name_not_blank(self, value, **_kwargs):
        if not value.strip():
            raise ValidationError("Name is required.")


class LinkDependentSchema(Schema):
    email = fields.Email(required=True, validate=Length(max=255))
    relationship = fields.String(required=True, validate=OneOf(list(RELATIONSHIPS)))


class ConfirmDependentLinkSchema(Schema):
    otp = fields.String(required=True, validate=Regexp(r"^\d{6}$"))
    email = fields.Email(required=False, validate=Length(max=255))
    link_id = fields.String(required=False, validate=Length(min=1, max=36))

    @validates_schema
    def email_or_link_id(self, data, **_kwargs):
        if not data.get("email") and not data.get("link_id"):
            raise ValidationError(
                "Provide email or link_id.",
                field_name="email",
            )
