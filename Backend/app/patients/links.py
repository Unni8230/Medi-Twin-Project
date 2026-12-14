import secrets
from datetime import timedelta

from flask import current_app
from sqlalchemy.orm import joinedload

from app.auth.service import AuthError, create_user
from app.extensions import db
from app.models.patient_link import RELATIONSHIPS, PatientLink, PatientLinkOtp
from app.models.user import User
from app.security.passwords import hash_password, verify_password
from app.security.time import utcnow
from app.services.email import send_patient_link_otp
from app.utils.pagination import paginate

INVALID_OTP = "Invalid or expired verification code."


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


def _dependent_item(link: PatientLink) -> dict:
    dependent = link.dependent
    return {
        "id": link.id,
        "name": dependent.name,
        "email": dependent.email,
        "gender": dependent.gender,
        "date_of_birth": _format_dob(dependent.date_of_birth),
        "phone_number": dependent.phone_number,
        "relationship": link.relationship,
    }


def _parent_item(link: PatientLink) -> dict:
    return {
        "id": link.id,
        "name": link.manager.name,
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


def _link_summary(link: PatientLink) -> dict:
    return {
        "id": link.id,
        "relationship": link.relationship,
        "status": link.status,
    }


def _active_patient(user_id: str) -> User:
    user = db.session.get(User, user_id)
    if user is None or user.role != "patient" or not user.is_active:
        raise PatientLinkError("forbidden", "Patient account is required.", 403)
    return user


def _find_open_link(manager_id: str, dependent_id: str) -> PatientLink | None:
    return (
        PatientLink.query.filter(
            PatientLink.manager_id == manager_id,
            PatientLink.dependent_id == dependent_id,
            PatientLink.status.in_(("pending", "active")),
        )
        .order_by(PatientLink.created_at.desc())
        .first()
    )


def create_dependent(manager_id: str, payload: dict) -> dict:
    manager = _active_patient(manager_id)
    relationship = payload["relationship"].strip().lower()
    if relationship not in RELATIONSHIPS:
        raise PatientLinkError(
            "validation_error",
            "Invalid relationship.",
            422,
            {"relationship": [f"Must be one of: {', '.join(RELATIONSHIPS)}."]},
        )

    try:
        dependent = create_user(
            role="patient",
            name=payload["name"],
            email=payload["email"],
            password=payload["password"],
            gender=payload["gender"],
            date_of_birth=payload["date_of_birth"],
            phone_number=payload["phone_number"],
            commit=False,
        )
    except AuthError as exc:
        raise PatientLinkError(exc.code, exc.message, exc.status) from exc

    now = utcnow()
    link = PatientLink(
        manager_id=manager.id,
        dependent_id=dependent.id,
        relationship=relationship,
        status="active",
        accepted_at=now,
    )
    db.session.add(link)
    db.session.commit()
    return {**_dependent_item(link), "status": link.status}


def request_dependent_link(manager_id: str, email: str, relationship: str) -> dict:
    manager = _active_patient(manager_id)
    relationship = relationship.strip().lower()
    if relationship not in RELATIONSHIPS:
        raise PatientLinkError(
            "validation_error",
            "Invalid relationship.",
            422,
            {"relationship": [f"Must be one of: {', '.join(RELATIONSHIPS)}."]},
        )

    normalized = email.strip().lower()
    dependent = User.query.filter_by(email=normalized).first()
    if dependent is None:
        raise PatientLinkError(
            "not_found",
            "No patient account found for that email.",
            404,
        )
    if dependent.role != "patient":
        raise PatientLinkError(
            "validation_error",
            "That account is not a patient.",
            422,
        )
    if not dependent.is_active:
        raise PatientLinkError(
            "validation_error",
            "That patient account is inactive.",
            422,
        )
    if dependent.id == manager.id:
        raise PatientLinkError(
            "validation_error",
            "You cannot link your own account as a dependent.",
            422,
        )

    existing = _find_open_link(manager.id, dependent.id)
    if existing is not None:
        if existing.status == "active":
            raise PatientLinkError(
                "conflict",
                "An active link to that patient already exists.",
                409,
            )
        raise PatientLinkError(
            "conflict",
            "A pending link to that patient already exists.",
            409,
        )

    now = utcnow()
    link = PatientLink(
        manager_id=manager.id,
        dependent_id=dependent.id,
        relationship=relationship,
        status="pending",
    )
    db.session.add(link)
    db.session.flush()

    PatientLinkOtp.query.filter(
        PatientLinkOtp.link_id == link.id,
        PatientLinkOtp.used_at.is_(None),
    ).update({PatientLinkOtp.used_at: now}, synchronize_session=False)

    otp = f"{secrets.randbelow(1_000_000):06d}"
    minutes = int(current_app.config["PASSWORD_RESET_OTP_MINUTES"])
    record = PatientLinkOtp(
        link_id=link.id,
        otp_hash=hash_password(otp),
        expires_at=now + timedelta(minutes=minutes),
        attempt_count=0,
    )
    db.session.add(record)
    db.session.commit()
    send_patient_link_otp(dependent.email, otp, manager.name)
    response = {
        "message": "Verification code sent to the dependent's email.",
        **_link_summary(link),
        "email": dependent.email,
    }
    if current_app.debug:
        response["otp"] = otp
    return response


def confirm_dependent_link(
    manager_id: str,
    *,
    otp: str,
    email: str | None = None,
    link_id: str | None = None,
) -> dict:
    manager = _active_patient(manager_id)

    link = None
    if link_id:
        link = PatientLink.query.filter_by(
            id=link_id, manager_id=manager.id, status="pending"
        ).first()
    elif email:
        dependent = User.query.filter_by(email=email.strip().lower()).first()
        if dependent is None:
            raise PatientLinkError(
                "not_found",
                "No patient account found for that email.",
                404,
            )
        link = PatientLink.query.filter_by(
            manager_id=manager.id,
            dependent_id=dependent.id,
            status="pending",
        ).order_by(PatientLink.created_at.desc()).first()

    if link is None:
        raise PatientLinkError("not_found", "Pending link not found.", 404)

    dependent = db.session.get(User, link.dependent_id)
    if (
        dependent is None
        or dependent.role != "patient"
        or not dependent.is_active
        or not manager.is_active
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
    return {**_dependent_item(link), "status": link.status}


def list_dependents(manager_id: str, *, page: int, page_size: int) -> dict:
    _active_patient(manager_id)
    query = (
        PatientLink.query.options(joinedload(PatientLink.dependent))
        .join(User, User.id == PatientLink.dependent_id)
        .filter(
            PatientLink.manager_id == manager_id,
            PatientLink.status == "active",
            User.is_active.is_(True),
            User.role == "patient",
        )
        .order_by(PatientLink.accepted_at.desc(), PatientLink.created_at.desc())
    )
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [_dependent_item(link) for link in result["items"]]
    return result


def list_parents(dependent_id: str, *, page: int, page_size: int) -> dict:
    _active_patient(dependent_id)
    query = (
        PatientLink.query.options(joinedload(PatientLink.manager))
        .join(User, User.id == PatientLink.manager_id)
        .filter(
            PatientLink.dependent_id == dependent_id,
            PatientLink.status == "active",
            User.is_active.is_(True),
            User.role == "patient",
        )
        .order_by(PatientLink.accepted_at.desc(), PatientLink.created_at.desc())
    )
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [_parent_item(link) for link in result["items"]]
    return result


def revoke_as_manager(manager_id: str, link_id: str) -> dict:
    _active_patient(manager_id)
    link = PatientLink.query.filter_by(id=link_id, manager_id=manager_id).first()
    if link is None:
        raise PatientLinkError("not_found", "Link not found.", 404)
    return _revoke_link(link)


def revoke_as_dependent(dependent_id: str, link_id: str) -> dict:
    _active_patient(dependent_id)
    link = PatientLink.query.filter_by(id=link_id, dependent_id=dependent_id).first()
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
                "manager_name": row.manager.name if row.manager else None,
                "dependent_name": row.dependent.name if row.dependent else None,
            }
        )
    result["items"] = items
    return result


def assert_can_view_patient(actor_id: str, patient_id: str) -> User:
    if actor_id == patient_id:
        patient = db.session.get(User, patient_id)
        if patient is None or patient.role != "patient":
            raise PatientLinkError("not_found", "Patient not found.", 404)
        return patient

    link = PatientLink.query.filter_by(
        manager_id=actor_id,
        dependent_id=patient_id,
        status="active",
    ).first()
    if link is None:
        raise PatientLinkError("forbidden", "You cannot view this patient profile.", 403)

    patient = db.session.get(User, patient_id)
    if patient is None or patient.role != "patient" or not patient.is_active:
        raise PatientLinkError("not_found", "Patient not found.", 404)
    return patient


def get_viewable_patient_profile(actor_id: str, patient_id: str) -> dict:
    _active_patient(actor_id)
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
