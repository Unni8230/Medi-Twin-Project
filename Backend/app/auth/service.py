import secrets
from datetime import timedelta

from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token, decode_token
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import PyJWTError

from app.extensions import db
from app.models.password_reset import PasswordResetOtp
from app.models.pending_signup import PendingSignup
from app.models.token import AccessTokenBlocklist, RefreshToken
from app.models.user import User
from app.security.passwords import dummy_verify, hash_password, verify_password
from app.security.time import from_timestamp, utcnow
from app.security.tokens import hash_jti
from app.services.email import send_caregiver_added, send_login_otp

INVALID_LOGIN = "Invalid or expired verification code."
INVALID_REFRESH = "Refresh token is invalid."
LOGIN_OTP_MESSAGE = "A login code has been sent to your email."
SIGNUP_OTP_MESSAGE = "A verification code has been sent to your email."
NO_ACCOUNT_FOR_EMAIL = "No account found with that email."
INVALID_OTP = "Invalid or expired verification code."


class AuthError(Exception):
    def __init__(self, code: str, message: str, status: int):
        self.code = code
        self.message = message
        self.status = status


def create_user(
    *,
    role: str,
    name: str,
    email: str,
    password: str | None = None,
    gender: str | None = None,
    date_of_birth=None,
    phone_number: str | None = None,
    specialization: str | None = None,
    commit: bool = True,
) -> User:
    normalized_email = email.strip().lower()
    if User.query.filter_by(email=normalized_email).first() is not None:
        raise AuthError("conflict", "An account with this email already exists.", 409)
    if phone_number:
        existing_phone = User.query.filter_by(phone_number=phone_number).first()
        if existing_phone is not None:
            raise AuthError("conflict", "An account with this phone number already exists.", 409)

    user = User(
        role=role,
        name=name.strip(),
        email=normalized_email,
        gender=gender,
        date_of_birth=date_of_birth,
        phone_number=phone_number,
        specialization=specialization.strip() if specialization else None,
        password_hash=hash_password(password or secrets.token_urlsafe(32)),
        is_active=True,
    )
    db.session.add(user)
    db.session.flush()
    if role == "doctor":
        from app.models.schedule_settings import DoctorScheduleSettings

        db.session.add(DoctorScheduleSettings(doctor_id=user.id))
    if commit:
        db.session.commit()
    return user


def get_doctor(doctor_id: str) -> User:
    doctor = User.query.filter_by(id=doctor_id, role="doctor").first()
    if doctor is None:
        raise AuthError("not_found", "Doctor not found.", 404)
    return doctor


def update_doctor(doctor_id: str, payload: dict) -> User:
    doctor = get_doctor(doctor_id)
    email = payload.get("email")
    if email is not None:
        normalized_email = email.strip().lower()
        existing = User.query.filter(
            User.email == normalized_email, User.id != doctor.id
        ).first()
        if existing is not None:
            raise AuthError("conflict", "An account with this email already exists.", 409)
        doctor.email = normalized_email

    if "phone_number" in payload:
        phone_number = payload["phone_number"]
        existing_phone = User.query.filter(
            User.phone_number == phone_number,
            User.id != doctor.id,
        ).first()
        if existing_phone is not None:
            raise AuthError(
                "conflict", "An account with this phone number already exists.", 409
            )
        doctor.phone_number = phone_number

    if "name" in payload:
        doctor.name = payload["name"].strip()
    if "gender" in payload:
        doctor.gender = payload["gender"]
    if "date_of_birth" in payload:
        doctor.date_of_birth = payload["date_of_birth"]
    if "specialization" in payload:
        doctor.specialization = payload["specialization"].strip()
    if "password" in payload:
        doctor.password_hash = hash_password(payload["password"])

    doctor.updated_at = utcnow()
    db.session.commit()
    return doctor


def deactivate_doctor(doctor_id: str) -> User:
    doctor = get_doctor(doctor_id)
    if not doctor.is_active:
        return doctor
    doctor.is_active = False
    doctor.updated_at = utcnow()
    db.session.flush()
    _revoke_all(doctor.id)
    return doctor


def request_login_otp(email: str) -> dict:
    normalized = email.strip().lower()
    user = User.query.filter_by(email=normalized).first()
    if user is not None and user.is_active:
        otp = create_password_reset_otp(user)
        db.session.commit()
        send_login_otp(user.email, otp)
        return _otp_payload(LOGIN_OTP_MESSAGE, user.email, otp)

    pending = PendingSignup.query.filter_by(email=normalized).first()
    if pending is not None:
        otp = _set_pending_otp(pending)
        db.session.commit()
        send_login_otp(pending.email, otp)
        return _otp_payload(LOGIN_OTP_MESSAGE, pending.email, otp)

    raise AuthError("not_found", NO_ACCOUNT_FOR_EMAIL, 404)


def start_patient_signup(payload: dict) -> dict:
    email = payload["email"].strip().lower()
    phone_number = payload["phone_number"]
    if User.query.filter_by(email=email).first() is not None:
        raise AuthError("conflict", "An account with this email already exists.", 409)
    if User.query.filter_by(phone_number=phone_number).first() is not None:
        raise AuthError(
            "conflict", "An account with this phone number already exists.", 409
        )

    other_phone = PendingSignup.query.filter(
        PendingSignup.phone_number == phone_number,
        PendingSignup.email != email,
    ).first()
    if other_phone is not None:
        raise AuthError(
            "conflict", "An account with this phone number already exists.", 409
        )

    pending = PendingSignup.query.filter_by(email=email).first()
    if pending is None:
        pending = PendingSignup(email=email, phone_number=phone_number)
        db.session.add(pending)
    pending.name = payload["name"].strip()
    pending.gender = payload["gender"]
    pending.date_of_birth = payload["date_of_birth"]
    pending.phone_number = phone_number
    pending.role = payload["role"]
    otp = _set_pending_otp(pending)
    db.session.commit()
    send_login_otp(pending.email, otp)
    return _otp_payload(SIGNUP_OTP_MESSAGE, pending.email, otp)


def login_with_otp(email: str, otp: str) -> dict:
    normalized = email.strip().lower()
    user = User.query.filter_by(email=normalized).first()
    if user is not None:
        if not user.is_active:
            dummy_verify(otp)
            raise AuthError("unauthorized", INVALID_LOGIN, 401)
        return _login_existing_user(user, otp)

    pending = PendingSignup.query.filter_by(email=normalized).first()
    if pending is None:
        dummy_verify(otp)
        raise AuthError("unauthorized", INVALID_LOGIN, 401)
    return _complete_pending_signup(pending, otp)


def _otp_payload(message: str, email: str, otp: str) -> dict:
    response = {"message": message, "email": email}
    if current_app.debug:
        response["otp"] = otp
    return response


def _set_pending_otp(pending: PendingSignup) -> str:
    now = utcnow()
    otp = f"{secrets.randbelow(1_000_000):06d}"
    minutes = int(current_app.config["PASSWORD_RESET_OTP_MINUTES"])
    pending.otp_hash = hash_password(otp)
    pending.expires_at = now + timedelta(minutes=minutes)
    pending.attempt_count = 0
    pending.updated_at = now
    return otp


def _login_existing_user(user: User, otp: str) -> dict:
    record = (
        PasswordResetOtp.query.filter_by(user_id=user.id, used_at=None)
        .order_by(PasswordResetOtp.created_at.desc())
        .first()
    )
    if record is None or record.expires_at <= utcnow():
        raise AuthError("unauthorized", INVALID_LOGIN, 401)

    max_attempts = int(current_app.config["PASSWORD_RESET_OTP_MAX_ATTEMPTS"])
    if record.attempt_count >= max_attempts:
        raise AuthError("unauthorized", INVALID_LOGIN, 401)

    if not verify_password(record.otp_hash, otp):
        record.attempt_count += 1
        if record.attempt_count >= max_attempts:
            record.used_at = utcnow()
        db.session.commit()
        raise AuthError("unauthorized", INVALID_LOGIN, 401)

    record.used_at = utcnow()
    db.session.flush()
    return issue_token_pair(user)


def _complete_pending_signup(pending: PendingSignup, otp: str) -> dict:
    if pending.expires_at <= utcnow():
        raise AuthError("unauthorized", INVALID_LOGIN, 401)

    max_attempts = int(current_app.config["PASSWORD_RESET_OTP_MAX_ATTEMPTS"])
    if pending.attempt_count >= max_attempts:
        raise AuthError("unauthorized", INVALID_LOGIN, 401)

    if not verify_password(pending.otp_hash, otp):
        pending.attempt_count += 1
        db.session.commit()
        raise AuthError("unauthorized", INVALID_LOGIN, 401)

    user = create_user(
        role=pending.role,
        name=pending.name,
        email=pending.email,
        gender=pending.gender,
        date_of_birth=pending.date_of_birth,
        phone_number=pending.phone_number,
        commit=False,
    )
    db.session.delete(pending)
    db.session.flush()
    return issue_token_pair(user)


def issue_token_pair(user: User, replaced: RefreshToken | None = None) -> dict:
    access_token = create_access_token(
        identity=user.id, additional_claims={"role": user.role}
    )
    refresh_token = create_refresh_token(
        identity=user.id, additional_claims={"role": user.role}
    )
    payload = _decode_refresh(refresh_token)
    record = RefreshToken(
        jti_hash=hash_jti(payload["jti"]),
        user_id=user.id,
        expires_at=from_timestamp(payload["exp"]),
    )
    db.session.add(record)
    db.session.flush()
    if replaced is not None:
        replaced.revoked_at = utcnow()
        replaced.replaced_by_id = record.id
    db.session.commit()
    expires_in = int(current_app.config["JWT_ACCESS_TOKEN_EXPIRES"].total_seconds())
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "expires_in": expires_in,
        "user": user.to_public(include_id=False),
    }


def rotate_refresh_token(raw_token: str) -> dict:
    payload = _decode_refresh(raw_token)
    record = _get_refresh_record(payload)
    if record.revoked_at is not None:
        _revoke_all(record.user_id)
        raise AuthError("unauthorized", INVALID_REFRESH, 401)
    if record.expires_at <= utcnow():
        raise AuthError("unauthorized", INVALID_REFRESH, 401)
    user = db.session.get(User, payload["sub"])
    if user is None or not user.is_active:
        raise AuthError("unauthorized", INVALID_REFRESH, 401)
    return issue_token_pair(user, replaced=record)


PROFILE_EDITABLE_ROLES = ("patient", "doctor", "caregiver")


def update_profile(user_id: str, payload: dict) -> User:
    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("unauthorized", "Authentication is required.", 401)
    if user.role not in PROFILE_EDITABLE_ROLES:
        raise AuthError("forbidden", "You do not have access to this resource.", 403)

    if "phone_number" in payload:
        phone_number = payload["phone_number"]
        existing_phone = User.query.filter(
            User.phone_number == phone_number,
            User.id != user.id,
        ).first()
        if existing_phone is not None:
            raise AuthError(
                "conflict", "An account with this phone number already exists.", 409
            )
        user.phone_number = phone_number

    if "name" in payload:
        user.name = payload["name"].strip()
    if "gender" in payload:
        user.gender = payload["gender"]
    if "date_of_birth" in payload:
        user.date_of_birth = payload["date_of_birth"]

    user.updated_at = utcnow()
    db.session.commit()
    return user


def change_password(user_id: str, current_password: str, new_password: str) -> None:
    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("unauthorized", "Authentication is required.", 401)
    if not verify_password(user.password_hash, current_password):
        raise AuthError("unauthorized", "Current password is incorrect.", 401)
    if verify_password(user.password_hash, new_password):
        raise AuthError(
            "validation_error",
            "New password must be different from the current password.",
            422,
        )
    user.password_hash = hash_password(new_password)
    user.updated_at = utcnow()
    db.session.flush()
    _revoke_all(user.id)


def create_password_reset_otp(user: User) -> str:
    now = utcnow()
    PasswordResetOtp.query.filter(
        PasswordResetOtp.user_id == user.id,
        PasswordResetOtp.used_at.is_(None),
    ).update({PasswordResetOtp.used_at: now}, synchronize_session=False)

    otp = f"{secrets.randbelow(1_000_000):06d}"
    minutes = int(current_app.config["PASSWORD_RESET_OTP_MINUTES"])
    db.session.add(
        PasswordResetOtp(
            user_id=user.id,
            otp_hash=hash_password(otp),
            expires_at=now + timedelta(minutes=minutes),
            attempt_count=0,
        )
    )
    return otp


def request_password_reset(email: str) -> dict:
    return request_login_otp(email)


def issue_caregiver_invite(user: User, patient_name: str) -> str:
    send_caregiver_added(user.email, patient_name)
    return ""


def reset_password_with_otp(email: str, otp: str, new_password: str) -> dict:
    normalized = email.strip().lower()
    user = User.query.filter_by(email=normalized).first()
    if user is None or not user.is_active:
        dummy_verify(otp)
        raise AuthError("unauthorized", INVALID_OTP, 401)

    record = (
        PasswordResetOtp.query.filter_by(user_id=user.id, used_at=None)
        .order_by(PasswordResetOtp.created_at.desc())
        .first()
    )
    if record is None or record.expires_at <= utcnow():
        raise AuthError("unauthorized", INVALID_OTP, 401)

    max_attempts = int(current_app.config["PASSWORD_RESET_OTP_MAX_ATTEMPTS"])
    if record.attempt_count >= max_attempts:
        raise AuthError("unauthorized", INVALID_OTP, 401)

    if not verify_password(record.otp_hash, otp):
        record.attempt_count += 1
        if record.attempt_count >= max_attempts:
            record.used_at = utcnow()
        db.session.commit()
        raise AuthError("unauthorized", INVALID_OTP, 401)

    record.used_at = utcnow()
    user.password_hash = hash_password(new_password)
    user.updated_at = utcnow()
    db.session.flush()
    _revoke_all(user.id)
    return {"message": "Password has been reset. You can log in with the new password."}


def logout(user_id: str, access_payload: dict, raw_refresh: str) -> None:
    payload = _decode_refresh(raw_refresh)
    if payload.get("sub") != user_id:
        raise AuthError("unauthorized", INVALID_REFRESH, 401)
    record = _get_refresh_record(payload)
    if record.user_id != user_id:
        raise AuthError("unauthorized", INVALID_REFRESH, 401)
    if record.revoked_at is None:
        record.revoked_at = utcnow()
    db.session.add(
        AccessTokenBlocklist(
            jti_hash=hash_jti(access_payload["jti"]),
            expires_at=from_timestamp(access_payload["exp"]),
        )
    )
    db.session.commit()


def _decode_refresh(raw_token: str) -> dict:
    try:
        payload = decode_token(raw_token)
    except (JWTExtendedException, PyJWTError) as exc:
        raise AuthError("unauthorized", INVALID_REFRESH, 401) from exc
    if payload.get("type") != "refresh":
        raise AuthError("unauthorized", INVALID_REFRESH, 401)
    return payload


def _get_refresh_record(payload: dict) -> RefreshToken:
    record = RefreshToken.query.filter_by(jti_hash=hash_jti(payload["jti"])).first()
    if record is None:
        raise AuthError("unauthorized", INVALID_REFRESH, 401)
    return record


def _revoke_all(user_id: str) -> None:
    now = utcnow()
    RefreshToken.query.filter(
        RefreshToken.user_id == user_id,
        RefreshToken.revoked_at.is_(None),
    ).update({RefreshToken.revoked_at: now}, synchronize_session=False)
    db.session.commit()
