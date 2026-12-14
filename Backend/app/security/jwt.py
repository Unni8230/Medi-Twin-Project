from flask_jwt_extended import JWTManager

from app.errors import api_error
from app.extensions import db
from app.models.token import AccessTokenBlocklist
from app.security.tokens import hash_jti


def register_jwt_callbacks(jwt: JWTManager) -> None:
    @jwt.token_in_blocklist_loader
    def token_revoked(_header, payload):
        if payload.get("type") != "access":
            return False
        jti_hash = hash_jti(payload["jti"])
        return (
            db.session.query(AccessTokenBlocklist.id)
            .filter_by(jti_hash=jti_hash)
            .first()
            is not None
        )

    @jwt.unauthorized_loader
    def missing_token(_reason):
        return api_error("unauthorized", "Authentication is required.", 401)

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return api_error("unauthorized", "Authentication is required.", 401)

    @jwt.expired_token_loader
    def expired_token(_header, _payload):
        return api_error("unauthorized", "Access token has expired.", 401)

    @jwt.revoked_token_loader
    def revoked_token(_header, _payload):
        return api_error("unauthorized", "Token has been revoked.", 401)

    @jwt.user_lookup_error_loader
    def missing_user(_header, _payload):
        return api_error("unauthorized", "Authentication is required.", 401)
