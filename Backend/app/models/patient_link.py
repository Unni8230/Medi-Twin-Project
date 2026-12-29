import uuid

from app.extensions import db
from app.security.time import utcnow

RELATIONSHIPS = (
    "father",
    "mother",
    "son",
    "daughter",
    "spouse",
    "sibling",
    "other",
)


def _uuid() -> str:
    return str(uuid.uuid4())


class PatientLink(db.Model):
    __tablename__ = "patient_links"
    __table_args__ = (
        db.Index("ix_patient_links_manager", "manager_id"),
        db.Index("ix_patient_links_dependent", "dependent_id"),
        db.Index(
            "uq_patient_one_open_caregiver",
            "dependent_id",
            unique=True,
            sqlite_where=db.text("status IN ('pending', 'active')"),
            postgresql_where=db.text("status IN ('pending', 'active')"),
        ),
    )

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    manager_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    dependent_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    relationship = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    accepted_at = db.Column(db.DateTime, nullable=True)
    revoked_at = db.Column(db.DateTime, nullable=True)

    manager = db.relationship("User", foreign_keys=[manager_id])
    dependent = db.relationship("User", foreign_keys=[dependent_id])
    otps = db.relationship("PatientLinkOtp", back_populates="link", cascade="all, delete-orphan")

    def to_public(self) -> dict:
        return {
            "id": self.id,
            "manager_id": self.manager_id,
            "dependent_id": self.dependent_id,
            "relationship": self.relationship,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "accepted_at": self.accepted_at.isoformat() if self.accepted_at else None,
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
        }


class PatientLinkOtp(db.Model):
    __tablename__ = "patient_link_otps"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    link_id = db.Column(
        db.String(36), db.ForeignKey("patient_links.id"), nullable=False, index=True
    )
    otp_hash = db.Column(db.String(255), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    attempt_count = db.Column(db.Integer, nullable=False, default=0)
    used_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    link = db.relationship("PatientLink", back_populates="otps")
