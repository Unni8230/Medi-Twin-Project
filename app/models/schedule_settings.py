from app.extensions import db
from app.security.time import utcnow

DEFAULT_SLOT_DURATION = 60
DEFAULT_SLOT_CAPACITY = 1
DEFAULT_HORIZON_DAYS = 14


class DoctorScheduleSettings(db.Model):
    __tablename__ = "doctor_schedule_settings"

    doctor_id = db.Column(db.String(36), db.ForeignKey("users.id"), primary_key=True)
    slot_duration_minutes = db.Column(
        db.Integer, nullable=False, default=DEFAULT_SLOT_DURATION
    )
    slot_capacity = db.Column(db.Integer, nullable=False, default=DEFAULT_SLOT_CAPACITY)
    booking_horizon_days = db.Column(
        db.Integer, nullable=False, default=DEFAULT_HORIZON_DAYS
    )
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    doctor = db.relationship("User", foreign_keys=[doctor_id])

    def to_public(self) -> dict:
        return {
            "doctor_id": self.doctor_id,
            "slot_duration_minutes": self.slot_duration_minutes,
            "slot_capacity": self.slot_capacity,
            "booking_horizon_days": self.booking_horizon_days,
        }
