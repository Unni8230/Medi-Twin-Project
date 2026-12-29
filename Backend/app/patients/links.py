import secrets
from datetime import timedelta

from flask import current_app
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.auth.service import AuthError, create_user, issue_caregiver_invite
from app.extensions import db
from app.models.patient_link import RELATIONSHIPS, PatientLink, PatientLinkOtp
from app.models.user import User
from app.security.passwords import hash_password, verify_password
from app.security.time import utcnow
from app.services.email import send_patient_link_otp
from app.utils.pagination import paginate

INVALID_OTP = "Invalid or expired verification code."
ALREADY_HAS_CAREGIVER = "This patient already has a caregiver."


class PatientLinkError(Exception):
    def __init__(self, code: str, message: str, status: int, details: dict | None = None):
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}


def _format_dob(value) -> str | None:
    if value is None:
        return None
    return value.strftime("%d/%m/%Y")


def _validate_relationship(relationship: str) -> str:
    value = relationship.strip().lower()
    if value not in RELATIONSHIPS:
        raise PatientLinkError(
            "validation_error",
            "Invalid relationship.",
            422,
            {"relationship": [f"Must be one of: {', '.join(RELATIONSHIPS)}."]},
        )
    return value


def _active_patient(user_id: str) -> User:
    user = db.session.get(User, user_id)
    if user is None or user.role != "patient" or not user.is_active:
        raise PatientLinkError("forbidden", "Patient account is required.", 403)
    return user


def _active_caregiver(user_id: str) -> User:
    user = db.session.get(User, user_id)
    if user is None or user.role != "caregiver" or not user.is_active:
        raise PatientLinkError("forbidden", "Caregiver account is required.", 403)
    return user


def _link_summary(link: PatientLink) -> dict:
    return {
        "id": link.id,
        "relationship": link.relationship,
        "status": link.status,
    }


def _caregiver_item(link: PatientLink) -> dict:
    caregiver = link.manager
    return {
        "id": link.id,
        "user_id": caregiver.id,
        "name": caregiver.name,
        "email": caregiver.email,
        "gender": caregiver.gender,
        "date_of_birth": _format_dob(caregiver.date_of_birth),
        "phone_number": caregiver.phone_number,
        "relationship": link.relationship,
        "status": link.status,
    }


def _patient_item(link: PatientLink) -> dict:
    patient = link.dependent
    return {
        "id": link.id,
        "user_id": patient.id,
        "name": patient.name,
        "email": patient.email,
        "gender": patient.gender,
        "date_of_birth": _format_dob(patient.date_of_birth),
        "phone_number": patient.phone_number,
        "relationship": link.relationship,
    }


def _patient_profile_item(patient: User, *, relationship: str | None = None) -> dict:
    payload = {
        "id": patient.id,
        "name": patient.name,
        "email": patient.email,
        "gender": patient.gender,
        "date_of_birth": _format_dob(patient.date_of_birth),
        "phone_number": patient.phone_number,
    }
    if relationship is not None:
        payload["relationship"] = relationship
    return payload


def _open_link_for_patient(patient_id: str) -> PatientLink | None:
    return (
        PatientLink.query.filter(
            PatientLink.dependent_id == patient_id,
            PatientLink.status.in_(("pending", "active")),
        )
        .order_by(PatientLink.created_at.desc())
        .first()
    )


def _assert_no_open_caregiver(patient_id: str) -> None:
    if _open_link_for_patient(patient_id) is not None:
        raise PatientLinkError("conflict", ALREADY_HAS_CAREGIVER, 409)


def is_active_caregiver_of(caregiver_id: str, patient_id: str) -> bool:
    return (
        PatientLink.query.filter_by(
            manager_id=caregiver_id,
            dependent_id=patient_id,
            status="active",
        ).first()
        is not None
    )


def assert_can_act_for_patient(actor_id: str, actor_role: str, patient_id: str) -> User:
    patient = db.session.get(User, patient_id)
    if patient is None or patient.role != "patient" or not patient.is_active:
        raise PatientLinkError("not_found", "Patient not found.", 404)
    if actor_role == "patient":
        if actor_id != patient_id:
            raise PatientLinkError(
                "forbidden", "You cannot act on another patient's behalf.", 403
            )
        return patient
    if actor_role == "caregiver":
        if not is_active_caregiver_of(actor_id, patient_id):
            raise PatientLinkError(
                "forbidden", "You are not this patient's caregiver.", 403
            )
        return patient
    raise PatientLinkError("forbidden", "You cannot act on this patient's behalf.", 403)


def create_caregiver(patient_id: str, payload: dict) -> dict:
    patient = _active_patient(patient_id)
    _assert_no_open_caregiver(patient.id)
    relationship = _validate_relationship(payload["relationship"])

    try:
        caregiver = create_user(
            role="caregiver",
            name=payload["name"],
            email=payload["email"],
            password=secrets.token_urlsafe(32),
            gender=payload["gender"],
            date_of_birth=payload["date_of_birth"],
            phone_number=payload["phone_number"],
            commit=False,
        )
    except AuthError as exc:
        raise PatientLinkError(exc.code, exc.message, exc.status) from exc

    now = utcnow()
    link = PatientLink(
        manager_id=caregiver.id,
        dependent_id=patient.id,
        relationship=relationship,
        status="active",
        accepted_at=now,
    )
    db.session.add(link)
    issue_caregiver_invite(caregiver, patient.name)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise PatientLinkError("conflict", ALREADY_HAS_CAREGIVER, 409) from exc

    return {
        **_caregiver_item(link),
        "message": "Caregiver invited. They log in with email and OTP.",
    }


def request_caregiver_link(patient_id: str, email: str, relationship: str) -> dict:
    patient = _active_patient(patient_id)
    relationship = _validate_relationship(relationship)
    _assert_no_open_caregiver(patient.id)

    normalized = email.strip().lower()
    caregiver = User.query.filter_by(email=normalized).first()
    if caregiver is None:
        raise PatientLinkError(
            "not_found",
            "No caregiver account found for that email.",
            404,
        )
    if caregiver.role != "caregiver":
        raise PatientLinkError(
            "validation_error",
            "That account is not a caregiver.",
            422,
        )
    if not caregiver.is_active:
        raise PatientLinkError(
            "validation_error",
            "That caregiver account is inactive.",
            422,
        )

    now = utcnow()
    link = PatientLink(
        manager_id=caregiver.id,
        dependent_id=patient.id,
        relationship=relationship,
        status="pending",
    )
    db.session.add(link)
    try:
        db.session.flush()
    except IntegrityError as exc:
        db.session.rollback()
        raise PatientLinkError("conflict", ALREADY_HAS_CAREGIVER, 409) from exc

    otp = f"{secrets.randbelow(1_000_000):06d}"
    minutes = int(current_app.config["PASSWORD_RESET_OTP_MINUTES"])
    db.session.add(
        PatientLinkOtp(
            link_id=link.id,
            otp_hash=hash_password(otp),
            expires_at=now + timedelta(minutes=minutes),
            attempt_count=0,
        )
    )
    db.session.commit()
    send_patient_link_otp(caregiver.email, otp, patient.name)
    response = {
        "message": "Verification code sent to the caregiver's email.",
        **_link_summary(link),
        "email": caregiver.email,
    }
    if current_app.debug:
        response["otp"] = otp
    return response


def confirm_caregiver_link(
    patient_id: str,
    *,
    otp: str,
    email: str | None = None,
    link_id: str | None = None,
) -> dict:
    patient = _active_patient(patient_id)

    link = None
    if link_id:
        link = PatientLink.query.filter_by(
            id=link_id, dependent_id=patient.id, status="pending"
        ).first()
    elif email:
        caregiver = User.query.filter_by(email=email.strip().lower()).first()
        if caregiver is None:
            raise PatientLinkError(
                "not_found",
                "No caregiver account found for that email.",
                404,
            )
        link = (
            PatientLink.query.filter_by(
                manager_id=caregiver.id,
                dependent_id=patient.id,
                status="pending",
            )
            .order_by(PatientLink.created_at.desc())
            .first()
        )

    if link is None:
        raise PatientLinkError("not_found", "Pending link not found.", 404)

    caregiver = db.session.get(User, link.manager_id)
    if (
        caregiver is None
        or caregiver.role != "caregiver"
        or not caregiver.is_active
        or not patient.is_active
    ):
        raise PatientLinkError(
            "validation_error",
            "Link cannot be confirmed for an inactive account.",
            422,
        )

    record = (
        PatientLinkOtp.query.filter_by(link_id=link.id, used_at=None)
        .order_by(PatientLinkOtp.created_at.desc())
        .first()
    )
    if record is None or record.expires_at <= utcnow():
        raise PatientLinkError("unauthorized", INVALID_OTP, 401)

    max_attempts = int(current_app.config["PASSWORD_RESET_OTP_MAX_ATTEMPTS"])
    if record.attempt_count >= max_attempts:
        raise PatientLinkError("unauthorized", INVALID_OTP, 401)

    if not verify_password(record.otp_hash, otp):
        record.attempt_count += 1
        if record.attempt_count >= max_attempts:
            record.used_at = utcnow()
            link.status = "revoked"
            link.revoked_at = utcnow()
        db.session.commit()
        raise PatientLinkError("unauthorized", INVALID_OTP, 401)

    now = utcnow()
    record.used_at = now
    link.status = "active"
    link.accepted_at = now
    db.session.commit()
    return {**_caregiver_item(link)}


def get_my_caregiver(patient_id: str) -> dict:
    _active_patient(patient_id)
    link = (
        PatientLink.query.options(joinedload(PatientLink.manager))
        .filter(
            PatientLink.dependent_id == patient_id,
            PatientLink.status.in_(("pending", "active")),
        )
        .order_by(PatientLink.created_at.desc())
        .first()
    )
    if link is None or link.manager is None or not link.manager.is_active:
        return {"caregiver": None}
    return {"caregiver": _caregiver_item(link)}


def list_patients_for_caregiver(caregiver_id: str, *, page: int, page_size: int) -> dict:
    _active_caregiver(caregiver_id)
    query = (
        PatientLink.query.options(joinedload(PatientLink.dependent))
        .join(User, User.id == PatientLink.dependent_id)
        .filter(
            PatientLink.manager_id == caregiver_id,
            PatientLink.status == "active",
            User.is_active.is_(True),
            User.role == "patient",
        )
        .order_by(PatientLink.accepted_at.desc(), PatientLink.created_at.desc())
    )
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [_patient_item(link) for link in result["items"]]
    return result


def revoke_my_caregiver(patient_id: str) -> dict:
    _active_patient(patient_id)
    link = _open_link_for_patient(patient_id)
    if link is None:
        raise PatientLinkError("not_found", "No caregiver is linked.", 404)
    return _revoke_link(link)


def revoke_as_caregiver(caregiver_id: str, link_id: str) -> dict:
    _active_caregiver(caregiver_id)
    link = PatientLink.query.filter_by(id=link_id, manager_id=caregiver_id).first()
    if link is None:
        raise PatientLinkError("not_found", "Link not found.", 404)
    return _revoke_link(link)


def revoke_as_admin(link_id: str) -> dict:
    link = db.session.get(PatientLink, link_id)
    if link is None:
        raise PatientLinkError("not_found", "Link not found.", 404)
    return _revoke_link(link)


def _revoke_link(link: PatientLink) -> dict:
    if link.status == "revoked":
        return {**_link_summary(link), "message": "Link already revoked."}
    now = utcnow()
    link.status = "revoked"
    link.revoked_at = now
    PatientLinkOtp.query.filter(
        PatientLinkOtp.link_id == link.id,
        PatientLinkOtp.used_at.is_(None),
    ).update({PatientLinkOtp.used_at: now}, synchronize_session=False)
    db.session.commit()
    return {**_link_summary(link), "message": "Link revoked."}


def list_links_admin(*, page: int, page_size: int, status: str | None = None) -> dict:
    query = (
        PatientLink.query.options(
            joinedload(PatientLink.manager),
            joinedload(PatientLink.dependent),
        )
        .order_by(PatientLink.created_at.desc())
    )
    if status:
        query = query.filter(PatientLink.status == status)
    result = paginate(query, page=page, page_size=page_size)
    items = []
    for row in result["items"]:
        items.append(
            {
                "id": row.id,
                "relationship": row.relationship,
                "status": row.status,
                "caregiver_name": row.manager.name if row.manager else None,
                "patient_name": row.dependent.name if row.dependent else None,
            }
        )
    result["items"] = items
    return result


def assert_can_view_patient(actor_id: str, patient_id: str) -> User:
    actor = db.session.get(User, actor_id)
    if actor is None or not actor.is_active:
        raise PatientLinkError("forbidden", "You cannot view this patient profile.", 403)

    patient = db.session.get(User, patient_id)
    if patient is None or patient.role != "patient":
        raise PatientLinkError("not_found", "Patient not found.", 404)

    if actor_id == patient_id:
        return patient
    if actor.role == "caregiver" and is_active_caregiver_of(actor_id, patient_id):
        if not patient.is_active:
            raise PatientLinkError("not_found", "Patient not found.", 404)
        return patient
    raise PatientLinkError("forbidden", "You cannot view this patient profile.", 403)


def get_viewable_patient_profile(actor_id: str, patient_id: str) -> dict:
    actor = db.session.get(User, actor_id)
    if actor is None or actor.role not in ("patient", "caregiver") or not actor.is_active:
        raise PatientLinkError("forbidden", "You cannot view this patient profile.", 403)
    patient = assert_can_view_patient(actor_id, patient_id)
    relationship = None
    if actor_id != patient_id:
        link = PatientLink.query.filter_by(
            manager_id=actor_id,
            dependent_id=patient_id,
            status="active",
        ).first()
        if link is not None:
            relationship = link.relationship
    return {"patient": _patient_profile_item(patient, relationship=relationship)}


def delete_links_for_user(user_id: str) -> None:
    link_ids = [
        row.id
        for row in PatientLink.query.filter(
            (PatientLink.manager_id == user_id) | (PatientLink.dependent_id == user_id)
        ).all()
    ]
    if link_ids:
        PatientLinkOtp.query.filter(PatientLinkOtp.link_id.in_(link_ids)).delete(
            synchronize_session=False
        )
        PatientLink.query.filter(PatientLink.id.in_(link_ids)).delete(
            synchronize_session=False
        )
