import re
from datetime import date, datetime

from marshmallow import Schema, ValidationError, fields, validates, validates_schema
from marshmallow.validate import Length, OneOf, Regexp

DATE_MESSAGE = "Date of birth must be a real date in DD/MM/YYYY format."
PHONE_MESSAGE = "Phone number must be an Indian number in +91XXXXXXXXXX format."
INDIAN_PHONE = r"^\+91\d{10}$"

# Password strength is not validated on the backend. Only require a non-empty value.
NON_EMPTY_PASSWORD = Length(min=1, max=128)


def validate_indian_phone(value: str) -> None:
    if not re.fullmatch(INDIAN_PHONE, value):
        raise ValidationError(PHONE_MESSAGE)


class DMYDate(fields.Field):
    def _deserialize(self, value, attr, data, **kwargs):
        if not isinstance(value, str):
            raise ValidationError(DATE_MESSAGE)
        try:
            parsed = datetime.strptime(value, "%d/%m/%Y").date()
        except ValueError as exc:
            raise ValidationError(DATE_MESSAGE) from exc
        if parsed > date.today():
            raise ValidationError("Date of birth cannot be in the future.")
        return parsed

    def _serialize(self, value, attr, obj, **kwargs):
        if value is None:
            return None
        return value.strftime("%d/%m/%Y")


class SignupSchema(Schema):
    name = fields.String(required=True, validate=Length(min=1, max=120))
    gender = fields.String(required=True, validate=OneOf(["male", "female", "other"]))
    date_of_birth = DMYDate(required=True)
    phone_number = fields.String(required=True, validate=validate_indian_phone)
    email = fields.Email(required=True, validate=Length(max=255))
    role = fields.String(required=True, validate=OneOf(["patient"]))

    @validates("name")
    def name_not_blank(self, value, **_kwargs):
        if not value.strip():
            raise ValidationError("Name is required.")


class ProfileUpdateSchema(Schema):
    """Self-service profile edit. Email and role are not editable here."""

    name = fields.String(required=False, validate=Length(min=1, max=120))
    gender = fields.String(required=False, validate=OneOf(["male", "female", "other"]))
    date_of_birth = DMYDate(required=False)
    phone_number = fields.String(required=False, validate=validate_indian_phone)

    @validates("name")
    def name_not_blank(self, value, **_kwargs):
        if not value.strip():
            raise ValidationError("Name is required.")

    @validates_schema
    def at_least_one_field(self, data, **_kwargs):
        if not data:
            raise ValidationError("At least one field is required.")


class LoginOtpRequestSchema(Schema):
    email = fields.Email(required=True, validate=Length(max=255))


class LoginSchema(Schema):
    email = fields.Email(required=True, validate=Length(max=255))
    otp = fields.String(required=True, validate=Regexp(r"^\d{6}$"))


class RefreshSchema(Schema):
    refresh_token = fields.String(required=True, validate=Length(min=1))


class ChangePasswordSchema(Schema):
    current_password = fields.String(required=True, validate=Length(min=1, max=128))
    new_password = fields.String(required=True, validate=NON_EMPTY_PASSWORD)

    @validates_schema
    def passwords_differ(self, data, **_kwargs):
        if data.get("current_password") == data.get("new_password"):
            raise ValidationError(
                "New password must be different from the current password.",
                field_name="new_password",
            )


class ForgotPasswordSchema(Schema):
    email = fields.Email(required=True, validate=Length(max=255))


class ResetPasswordSchema(Schema):
    email = fields.Email(required=True, validate=Length(max=255))
    otp = fields.String(required=True, validate=Regexp(r"^\d{6}$"))
    new_password = fields.String(required=True, validate=NON_EMPTY_PASSWORD)


class DoctorCreateSchema(Schema):
    name = fields.String(required=True, validate=Length(min=1, max=120))
    gender = fields.String(required=True, validate=OneOf(["male", "female", "other"]))
    date_of_birth = DMYDate(required=True)
    phone_number = fields.String(required=True, validate=validate_indian_phone)
    email = fields.Email(required=True, validate=Length(max=255))
    specialization = fields.String(required=True, validate=Length(min=1, max=120))
    password = fields.String(required=False, validate=NON_EMPTY_PASSWORD)

    @validates("name")
    def name_not_blank(self, value, **_kwargs):
        if not value.strip():
            raise ValidationError("Name is required.")

    @validates("specialization")
    def specialization_not_blank(self, value, **_kwargs):
        if not value.strip():
            raise ValidationError("Specialization is required.")


class DoctorUpdateSchema(Schema):
    name = fields.String(required=False, validate=Length(min=1, max=120))
    gender = fields.String(required=False, validate=OneOf(["male", "female", "other"]))
    date_of_birth = DMYDate(required=False)
    phone_number = fields.String(required=False, validate=validate_indian_phone)
    email = fields.Email(required=False, validate=Length(max=255))
    specialization = fields.String(required=False, validate=Length(min=1, max=120))
    password = fields.String(required=False, validate=NON_EMPTY_PASSWORD)

    @validates("name")
    def name_not_blank(self, value, **_kwargs):
        if not value.strip():
            raise ValidationError("Name is required.")

    @validates("specialization")
    def specialization_not_blank(self, value, **_kwargs):
        if not value.strip():
            raise ValidationError("Specialization is required.")

    @validates_schema
    def at_least_one_field(self, data, **_kwargs):
        if not data:
            raise ValidationError("At least one field is required.")
