import uuid

from app.extensions import db
from app.security.ist import format_hhmm, format_ist_date, utc_naive_to_ist
from app.security.time import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


def format_token(seq: int | None) -> str | None:
    if seq is None:
        return None
    return f"TKN#{seq:03d}"


class Appointment(db.Model):
    __tablename__ = "appointments"
    __table_args__ = (
        db.Index("ix_appointments_doctor_start", "doctor_id", "start_at"),
        db.Index("ix_appointments_patient_start", "patient_id", "start_at"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    patient_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    doctor_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    booked_by_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=True)
    start_at = db.Column(db.DateTime, nullable=False)
    end_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="scheduled", index=True)
    token_seq = db.Column(db.Integer, nullable=True)
    cancelled_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    patient = db.relationship("User", foreign_keys=[patient_id])
    doctor = db.relationship("User", foreign_keys=[doctor_id])
    booked_by = db.relationship("User", foreign_keys=[booked_by_id])

    def to_public(self) -> dict:
        start_ist = utc_naive_to_ist(self.start_at)
        end_ist = utc_naive_to_ist(self.end_at)
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "doctor_id": self.doctor_id,
            "booked_by_id": self.booked_by_id,
            "date": format_ist_date(start_ist.date()),
            "time": format_hhmm(start_ist.time()),
            "end_time": format_hhmm(end_ist.time()),
            "status": self.status,
            "token": format_token(self.token_seq),
            "token_seq": self.token_seq,
            "cancelled_at": (
                format_ist_date(utc_naive_to_ist(self.cancelled_at).date())
                + " "
                + format_hhmm(utc_naive_to_ist(self.cancelled_at).time())
                if self.cancelled_at
                else None
            ),
            "patient": self.patient.to_public() if self.patient else None,
            "doctor": _doctor_card(self.doctor) if self.doctor else None,
        }


def _doctor_card(doctor) -> dict:
    return {
        "id": doctor.id,
        "name": doctor.name,
        "email": doctor.email,
        "phone_number": doctor.phone_number,
        "specialization": doctor.specialization,
        "is_active": doctor.is_active,
    }
