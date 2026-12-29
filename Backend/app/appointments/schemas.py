from datetime import date, time

from marshmallow import Schema, ValidationError, fields, validates, validates_schema
from marshmallow.validate import Length, Range

from app.security.ist import (
    DEFAULT_BOOKING_HORIZON_DAYS,
    format_hhmm,
    format_ist_date,
    minutes_between,
    now_ist,
    parse_hhmm,
    parse_ist_date,
)


class HHMMField(fields.Field):
    def _deserialize(self, value, attr, data, **kwargs):
        if not isinstance(value, str):
            raise ValidationError("Time must be HH:MM.")
        try:
            return parse_hhmm(value)
        except ValueError as exc:
            raise ValidationError("Time must be HH:MM.") from exc

    def _serialize(self, value, attr, obj, **kwargs):
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return format_hhmm(value)


class DMYField(fields.Field):
    def _deserialize(self, value, attr, data, **kwargs):
        if not isinstance(value, str):
            raise ValidationError("Date must be DD/MM/YYYY.")
        try:
            return parse_ist_date(value)
        except ValueError as exc:
            raise ValidationError("Date must be a real DD/MM/YYYY date.") from exc

    def _serialize(self, value, attr, obj, **kwargs):
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return format_ist_date(value)


class AvailabilityWindowSchema(Schema):
    day_of_week = fields.Integer(required=True, validate=Range(min=0, max=6))
    start_time = HHMMField(required=True)
    end_time = HHMMField(required=True)

    @validates_schema
    def validate_window(self, data, **_kwargs):
        start = data["start_time"]
        end = data["end_time"]
        if end <= start:
            raise ValidationError("end_time must be after start_time.", field_name="end_time")
        if minutes_between(start, end) <= 0:
            raise ValidationError("Invalid availability window.", field_name="end_time")


class AvailabilityReplaceSchema(Schema):
    windows = fields.List(fields.Nested(AvailabilityWindowSchema), required=True)

    @validates_schema
    def no_overlaps(self, data, **_kwargs):
        by_day: dict[int, list[tuple[time, time]]] = {}
        for window in data.get("windows", []):
            day = window["day_of_week"]
            start = window["start_time"]
            end = window["end_time"]
            for existing_start, existing_end in by_day.get(day, []):
                if start < existing_end and end > existing_start:
                    raise ValidationError(
                        "Availability windows overlap on the same day.",
                        field_name="windows",
                    )
            by_day.setdefault(day, []).append((start, end))


class ScheduleSettingsSchema(Schema):
    slot_duration_minutes = fields.Integer(
        required=False, validate=Range(min=15, max=120)
    )
    slot_capacity = fields.Integer(required=False, validate=Range(min=1, max=999))
    booking_horizon_days = fields.Integer(
        required=False, validate=Range(min=1, max=60)
    )

    @validates_schema
    def at_least_one(self, data, **_kwargs):
        if not data:
            raise ValidationError("At least one setting field is required.")


class BookAppointmentSchema(Schema):
    doctor_id = fields.String(required=True, validate=Length(min=1, max=36))
    date = DMYField(required=True)
    time = HHMMField(required=True)
    patient_id = fields.String(required=False, validate=Length(min=1, max=36))

    @validates("date")
    def date_not_past(self, value: date, **_kwargs):
        if value < now_ist().date():
            raise ValidationError("Date cannot be in the past.")


class RescheduleAppointmentSchema(Schema):
    date = DMYField(required=True)
    time = HHMMField(required=True)

    @validates("date")
    def date_not_past(self, value: date, **_kwargs):
        if value < now_ist().date():
            raise ValidationError("Date cannot be in the past.")


class DoctorSearchSchema(Schema):
    name = fields.String(load_default=None, validate=Length(max=120))
    specialization = fields.String(load_default=None, validate=Length(max=120))
    date = DMYField(load_default=None)
    from_time = HHMMField(load_default=None)
    to_time = HHMMField(load_default=None)

    @validates_schema
    def time_requires_date(self, data, **_kwargs):
        if (data.get("from_time") or data.get("to_time")) and not data.get("date"):
            raise ValidationError(
                "date is required when from_time or to_time is provided.",
                field_name="date",
            )
        if data.get("from_time") and data.get("to_time"):
            if data["to_time"] <= data["from_time"]:
                raise ValidationError(
                    "to_time must be after from_time.", field_name="to_time"
                )


class SlotsQuerySchema(Schema):
    date = DMYField(required=True)

    @validates("date")
    def date_not_past(self, value: date, **_kwargs):
        if value < now_ist().date():
            raise ValidationError("Date cannot be in the past.")
        # Horizon is enforced per-doctor in the service/slots layer.
        max_days = DEFAULT_BOOKING_HORIZON_DAYS + 60
        if (value - now_ist().date()).days > max_days:
            raise ValidationError("Date is too far in the future.")
