import uuid

from app.extensions import db
from app.security.time import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class RefreshToken(db.Model):
    __tablename__ = "refresh_tokens"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    jti_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    revoked_at = db.Column(db.DateTime, nullable=True)
    replaced_by_id = db.Column(db.String(36), db.ForeignKey("refresh_tokens.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="refresh_tokens")
    replaced_by = db.relationship("RefreshToken", remote_side=[id])


class AccessTokenBlocklist(db.Model):
    __tablename__ = "access_token_blocklist"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    jti_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
