import uuid
from datetime import date

from app.extensions import db
from app.security.time import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    role = db.Column(db.String(20), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    gender = db.Column(db.String(20), nullable=True)
    date_of_birth = db.Column(db.Date, nullable=True)
    phone_number = db.Column(db.String(13), nullable=True, unique=True, index=True)
    specialization = db.Column(db.String(120), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    refresh_tokens = db.relationship("RefreshToken", back_populates="user")

    def to_public(self, *, include_id: bool = True) -> dict:
        payload = {
            "role": self.role,
            "name": self.name,
            "email": self.email,
            "gender": self.gender,
            "date_of_birth": _format_date(self.date_of_birth),
            "phone_number": self.phone_number,
            "specialization": self.specialization,
            "is_active": self.is_active,
        }
        if include_id:
            payload = {"id": self.id, **payload}
        return payload


def _format_date(value: date | None) -> str | None:
    if value is None:
        return None
    return value.strftime("%d/%m/%Y")
