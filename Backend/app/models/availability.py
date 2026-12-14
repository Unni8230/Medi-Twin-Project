import uuid

from app.extensions import db
from app.security.ist import format_hhmm
from app.security.time import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class DoctorAvailability(db.Model):
    __tablename__ = "doctor_availability"
    __table_args__ = (
        db.Index("ix_doctor_availability_doctor_day", "doctor_id", "day_of_week"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    doctor_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    doctor = db.relationship("User", foreign_keys=[doctor_id])

    def to_public(self) -> dict:
        return {
            "id": self.id,
            "day_of_week": self.day_of_week,
            "start_time": format_hhmm(self.start_time),
            "end_time": format_hhmm(self.end_time),
        }
