from datetime import timedelta

from sqlalchemy.orm import joinedload

from app.appointments.errors import AppointmentError
from app.appointments.slots import free_slots, get_or_create_settings, is_slot_available, list_availability
from app.extensions import db
from app.models.appointment import Appointment
from app.models.availability import DoctorAvailability
from app.models.password_reset import PasswordResetOtp
from app.models.schedule_settings import DoctorScheduleSettings
from app.models.token import RefreshToken
from app.models.user import User
from app.security.ist import (
    combine_ist,
    format_ist_date,
    ist_to_utc_naive,
    max_bookable_date,
    minutes_between,
    now_ist,
    now_utc_naive,
    weekday_monday0,
)
from app.security.time import utcnow
from app.utils.pagination import paginate


def get_active_doctor(doctor_id: str) -> User:
    doctor = User.query.filter_by(id=doctor_id, role="doctor").first()
    if doctor is None:
        raise AppointmentError("not_found", "Doctor not found.", 404)
    if not doctor.is_active:
        raise AppointmentError("conflict", "Doctor is not active.", 409)
    return doctor


def get_doctor_or_404(doctor_id: str) -> User:
    doctor = User.query.filter_by(id=doctor_id, role="doctor").first()
    if doctor is None:
        raise AppointmentError("not_found", "Doctor not found.", 404)
    return doctor


def doctor_card(doctor: User) -> dict:
    return {
        "id": doctor.id,
        "name": doctor.name,
        "email": doctor.email,
        "phone_number": doctor.phone_number,
        "specialization": doctor.specialization,
        "is_active": doctor.is_active,
    }


def availability_dates_for_doctor(doctor_id: str) -> dict:
    settings = get_or_create_settings(doctor_id)
    today = now_ist().date()
    last = max_bookable_date(settings.booking_horizon_days, today)
    open_weekdays = {row.day_of_week for row in list_availability(doctor_id)}
    dates = []
    day = today
    while day <= last:
        if weekday_monday0(day) in open_weekdays and free_slots(doctor_id, day):
            dates.append(format_ist_date(day))
        day += timedelta(days=1)
    return {
        "booking_horizon_days": settings.booking_horizon_days,
        "availability_dates": dates,
    }


def ensure_settings_for_doctor(doctor_id: str) -> DoctorScheduleSettings:
    return get_or_create_settings(doctor_id)


def get_schedule_settings(doctor_id: str) -> DoctorScheduleSettings:
    get_doctor_or_404(doctor_id)
    return get_or_create_settings(doctor_id)


def update_schedule_settings(doctor_id: str, payload: dict) -> DoctorScheduleSettings:
    get_doctor_or_404(doctor_id)
    settings = get_or_create_settings(doctor_id)
    duration = payload.get("slot_duration_minutes", settings.slot_duration_minutes)
    capacity = payload.get("slot_capacity", settings.slot_capacity)
    horizon = payload.get("booking_horizon_days", settings.booking_horizon_days)

    windows = list_availability(doctor_id)
    for window in windows:
        span = minutes_between(window.start_time, window.end_time)
        if span % duration != 0:
            raise AppointmentError(
                "validation_error",
                "Existing availability windows are not multiples of the new duration.",
                422,
                {
                    "day_of_week": window.day_of_week,
                    "start_time": str(window.start_time),
                    "end_time": str(window.end_time),
                    "slot_duration_minutes": duration,
                },
            )

    settings.slot_duration_minutes = duration
    settings.slot_capacity = capacity
    settings.booking_horizon_days = horizon
    settings.updated_at = utcnow()
    db.session.commit()
    return settings


def replace_availability(doctor_id: str, windows: list[dict]) -> list[DoctorAvailability]:
    get_doctor_or_404(doctor_id)
    settings = get_or_create_settings(doctor_id)
    duration = settings.slot_duration_minutes
    for window in windows:
        span = minutes_between(window["start_time"], window["end_time"])
        if span % duration != 0:
            raise AppointmentError(
                "validation_error",
                f"Window duration must be a multiple of {duration} minutes.",
                422,
            )
    DoctorAvailability.query.filter_by(doctor_id=doctor_id).delete()
    for window in windows:
        db.session.add(
            DoctorAvailability(
                doctor_id=doctor_id,
                day_of_week=window["day_of_week"],
                start_time=window["start_time"],
                end_time=window["end_time"],
            )
        )
    db.session.commit()
    return list_availability(doctor_id)


def search_doctors_query(
    *,
    name: str | None = None,
    specialization: str | None = None,
):
    query = User.query.filter_by(role="doctor", is_active=True)
    if name:
        query = query.filter(User.name.ilike(f"%{name.strip()}%"))
    if specialization:
        query = query.filter(User.specialization.ilike(f"%{specialization.strip()}%"))
    return query.order_by(User.name.asc())


def search_doctors(
    *,
    name: str | None = None,
    specialization: str | None = None,
    day=None,
    from_time=None,
    to_time=None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    doctors = search_doctors_query(name=name, specialization=specialization).all()
    if day is not None:
        doctors = [
            doctor
            for doctor in doctors
            if free_slots(doctor.id, day, from_time=from_time, to_time=to_time)
        ]
    total = len(doctors)
    start = (page - 1) * page_size
    page_items = doctors[start : start + page_size]
    from app.utils.pagination import paginated_response

    return paginated_response(
        [doctor_card(d) for d in page_items],
        page=page,
        page_size=page_size,
        total=total,
    )


def _patient_conflict(patient_id: str, start_utc, end_utc, *, ignore_id: str | None = None):
    query = Appointment.query.filter(
        Appointment.patient_id == patient_id,
        Appointment.status == "scheduled",
        Appointment.start_at < end_utc,
        Appointment.end_at > start_utc,
    )
    if ignore_id:
        query = query.filter(Appointment.id != ignore_id)
    return query.first() is not None


def _validate_booking_date(doctor_id: str, day) -> DoctorScheduleSettings:
    settings = get_or_create_settings(doctor_id)
    today = now_ist().date()
    if day < today:
        raise AppointmentError("validation_error", "Date cannot be in the past.", 422)
    if day > max_bookable_date(settings.booking_horizon_days, today):
        raise AppointmentError(
            "validation_error",
            f"Date cannot be more than {settings.booking_horizon_days} days ahead.",
            422,
        )
    return settings


def _next_token_seq(doctor_id: str, start_utc, *, ignore_id: str | None = None) -> int:
    query = Appointment.query.filter_by(
        doctor_id=doctor_id, start_at=start_utc, status="scheduled"
    )
    if ignore_id:
        query = query.filter(Appointment.id != ignore_id)
    return query.count() + 1


def _raise_link_error(exc) -> None:
    raise AppointmentError(exc.code, exc.message, exc.status, exc.details) from exc


def resolve_patient_for_actor(
    actor_id: str, actor_role: str, patient_id: str | None
) -> User:
    from app.patients.links import PatientLinkError, assert_can_act_for_patient

    if actor_role == "patient":
        target_id = patient_id or actor_id
        try:
            return assert_can_act_for_patient(actor_id, actor_role, target_id)
        except PatientLinkError as exc:
            _raise_link_error(exc)
    if actor_role == "caregiver":
        if not patient_id:
            raise AppointmentError(
                "validation_error",
                "patient_id is required when a caregiver acts for a patient.",
                422,
            )
        try:
            return assert_can_act_for_patient(actor_id, actor_role, patient_id)
        except PatientLinkError as exc:
            _raise_link_error(exc)
    raise AppointmentError("forbidden", "You cannot act on this patient's behalf.", 403)


def book_appointment(
    patient_id: str, doctor_id: str, day, when, *, booked_by_id: str | None = None
) -> Appointment:
    get_active_doctor(doctor_id)
    settings = _validate_booking_date(doctor_id, day)
    try:
        if not is_slot_available(doctor_id, day, when):
            raise AppointmentError("conflict", "Selected slot is not available.", 409)
        start_utc = ist_to_utc_naive(combine_ist(day, when))
        end_utc = start_utc + timedelta(minutes=settings.slot_duration_minutes)
        existing_same = Appointment.query.filter_by(
            patient_id=patient_id,
            doctor_id=doctor_id,
            start_at=start_utc,
            status="scheduled",
        ).first()
        if existing_same is not None:
            raise AppointmentError(
                "conflict", "You already booked this slot with this doctor.", 409
            )
        if _patient_conflict(patient_id, start_utc, end_utc):
            raise AppointmentError(
                "conflict", "You already have an overlapping appointment.", 409
            )
        token_seq = _next_token_seq(doctor_id, start_utc)
        if token_seq > settings.slot_capacity or token_seq > 999:
            raise AppointmentError("conflict", "Selected slot is full.", 409)
        appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            booked_by_id=booked_by_id or patient_id,
            start_at=start_utc,
            end_at=end_utc,
            status="scheduled",
            token_seq=token_seq,
        )
        db.session.add(appointment)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return (
        Appointment.query.options(
            joinedload(Appointment.patient), joinedload(Appointment.doctor)
        )
        .filter_by(id=appointment.id)
        .first()
    )


def _get_appointment(appointment_id: str) -> Appointment:
    appointment = (
        Appointment.query.options(
            joinedload(Appointment.patient), joinedload(Appointment.doctor)
        )
        .filter_by(id=appointment_id)
        .first()
    )
    if appointment is None:
        raise AppointmentError("not_found", "Appointment not found.", 404)
    return appointment


def get_appointment_for_actor(
    appointment_id: str, *, actor_id: str, actor_role: str
) -> Appointment:
    appointment = _get_appointment(appointment_id)
    if actor_role == "patient" and appointment.patient_id != actor_id:
        raise AppointmentError("forbidden", "You do not have access to this appointment.", 403)
    if actor_role == "doctor" and appointment.doctor_id != actor_id:
        raise AppointmentError("forbidden", "You do not have access to this appointment.", 403)
    if actor_role == "caregiver":
        from app.patients.links import is_active_caregiver_of

        if not is_active_caregiver_of(actor_id, appointment.patient_id):
            raise AppointmentError(
                "forbidden", "You do not have access to this appointment.", 403
            )
    return appointment


def reschedule_appointment(
    appointment_id: str, *, actor_id: str, actor_role: str, day, when
) -> Appointment:
    appointment = get_appointment_for_actor(
        appointment_id, actor_id=actor_id, actor_role=actor_role
    )
    if appointment.status != "scheduled":
        raise AppointmentError("conflict", "Only scheduled appointments can be rescheduled.", 409)
    if appointment.start_at <= now_utc_naive():
        raise AppointmentError("conflict", "Started appointments cannot be rescheduled.", 409)
    get_active_doctor(appointment.doctor_id)
    settings = _validate_booking_date(appointment.doctor_id, day)
    try:
        if not is_slot_available(
            appointment.doctor_id, day, when, ignore_appointment_id=appointment.id
        ):
            raise AppointmentError("conflict", "Selected slot is not available.", 409)
        start_utc = ist_to_utc_naive(combine_ist(day, when))
        end_utc = start_utc + timedelta(minutes=settings.slot_duration_minutes)
        if _patient_conflict(
            appointment.patient_id, start_utc, end_utc, ignore_id=appointment.id
        ):
            raise AppointmentError(
                "conflict", "Patient already has an overlapping appointment.", 409
            )
        token_seq = _next_token_seq(
            appointment.doctor_id, start_utc, ignore_id=appointment.id
        )
        if token_seq > settings.slot_capacity or token_seq > 999:
            raise AppointmentError("conflict", "Selected slot is full.", 409)
        appointment.start_at = start_utc
        appointment.end_at = end_utc
        appointment.token_seq = token_seq
        appointment.updated_at = utcnow()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return _get_appointment(appointment.id)


def cancel_appointment(
    appointment_id: str, *, actor_id: str, actor_role: str
) -> Appointment:
    appointment = get_appointment_for_actor(
        appointment_id, actor_id=actor_id, actor_role=actor_role
    )
    if appointment.status != "scheduled":
        raise AppointmentError("conflict", "Appointment is already cancelled.", 409)
    if appointment.start_at <= now_utc_naive():
        raise AppointmentError("conflict", "Started appointments cannot be cancelled.", 409)
    appointment.status = "cancelled"
    appointment.cancelled_at = utcnow()
    appointment.updated_at = utcnow()
    db.session.commit()
    return appointment


def _appointment_base_query():
    return Appointment.query.options(
        joinedload(Appointment.patient), joinedload(Appointment.doctor)
    )


def list_patient_appointments(
    patient_id: str, *, upcoming_only: bool = True, page: int = 1, page_size: int = 20
) -> dict:
    query = _appointment_base_query().filter_by(patient_id=patient_id)
    if upcoming_only:
        query = query.filter(
            Appointment.status == "scheduled",
            Appointment.start_at > now_utc_naive(),
        )
    query = query.order_by(Appointment.start_at.asc())
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [row.to_public() for row in result["items"]]
    return result


def list_doctor_appointments(
    doctor_id: str, *, upcoming_only: bool = True, page: int = 1, page_size: int = 20
) -> dict:
    query = _appointment_base_query().filter_by(doctor_id=doctor_id)
    if upcoming_only:
        query = query.filter(
            Appointment.status == "scheduled",
            Appointment.start_at > now_utc_naive(),
        )
    query = query.order_by(Appointment.start_at.asc())
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [row.to_public() for row in result["items"]]
    return result


def linked_doctors_for_patient(
    patient_id: str, *, page: int = 1, page_size: int = 20
) -> dict:
    doctor_ids = [
        row.doctor_id
        for row in db.session.query(Appointment.doctor_id)
        .filter(
            Appointment.patient_id == patient_id,
            Appointment.status == "scheduled",
            Appointment.start_at > now_utc_naive(),
        )
        .distinct()
        .all()
    ]
    if not doctor_ids:
        from app.utils.pagination import paginated_response

        return paginated_response([], page=page, page_size=page_size, total=0)
    query = User.query.filter(User.id.in_(doctor_ids), User.role == "doctor").order_by(
        User.name.asc()
    )
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [doctor_card(row) for row in result["items"]]
    return result


def linked_patients_for_doctor(
    doctor_id: str, *, page: int = 1, page_size: int = 20
) -> dict:
    patient_ids = [
        row.patient_id
        for row in db.session.query(Appointment.patient_id)
        .filter(
            Appointment.doctor_id == doctor_id,
            Appointment.status == "scheduled",
            Appointment.start_at > now_utc_naive(),
        )
        .distinct()
        .all()
    ]
    if not patient_ids:
        from app.utils.pagination import paginated_response

        return paginated_response([], page=page, page_size=page_size, total=0)
    query = User.query.filter(User.id.in_(patient_ids), User.role == "patient").order_by(
        User.name.asc()
    )
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [row.to_public() for row in result["items"]]
    return result


def list_patients(
    *, name: str | None = None, active_only: bool = False, page: int = 1, page_size: int = 20
) -> dict:
    query = User.query.filter_by(role="patient")
    if active_only:
        query = query.filter_by(is_active=True)
    if name:
        query = query.filter(User.name.ilike(f"%{name.strip()}%"))
    query = query.order_by(User.created_at.desc())
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [row.to_public() for row in result["items"]]
    return result


def list_doctors_admin(
    *, name: str | None = None, active_only: bool = False, page: int = 1, page_size: int = 20
) -> dict:
    query = User.query.filter_by(role="doctor")
    if active_only:
        query = query.filter_by(is_active=True)
    if name:
        query = query.filter(User.name.ilike(f"%{name.strip()}%"))
    query = query.order_by(User.created_at.asc())
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [row.to_public() for row in result["items"]]
    return result


def get_patient(patient_id: str) -> User:
    patient = User.query.filter_by(id=patient_id, role="patient").first()
    if patient is None:
        raise AppointmentError("not_found", "Patient not found.", 404)
    return patient


def list_appointments_admin(
    *,
    doctor_id: str | None = None,
    patient_id: str | None = None,
    status: str | None = None,
    upcoming_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    query = _appointment_base_query()
    if doctor_id:
        query = query.filter_by(doctor_id=doctor_id)
    if patient_id:
        query = query.filter_by(patient_id=patient_id)
    if status:
        query = query.filter_by(status=status)
    if upcoming_only:
        query = query.filter(
            Appointment.status == "scheduled",
            Appointment.start_at > now_utc_naive(),
        )
    query = query.order_by(Appointment.start_at.desc())
    result = paginate(query, page=page, page_size=page_size)
    result["items"] = [row.to_public() for row in result["items"]]
    return result


def _cancel_scheduled_for_user(user_id: str, *, as_doctor: bool, as_patient: bool) -> None:
    now = utcnow()
    query = Appointment.query.filter(Appointment.status == "scheduled")
    if as_doctor and as_patient:
        query = query.filter(
            (Appointment.doctor_id == user_id) | (Appointment.patient_id == user_id)
        )
    elif as_doctor:
        query = query.filter(Appointment.doctor_id == user_id)
    else:
        query = query.filter(Appointment.patient_id == user_id)
    query.update(
        {
            Appointment.status: "cancelled",
            Appointment.cancelled_at: now,
            Appointment.updated_at: now,
        },
        synchronize_session=False,
    )


def soft_delete_doctor(doctor_id: str) -> User:
    doctor = get_doctor_or_404(doctor_id)
    doctor.is_active = False
    doctor.updated_at = utcnow()
    RefreshToken.query.filter(
        RefreshToken.user_id == doctor_id, RefreshToken.revoked_at.is_(None)
    ).update({RefreshToken.revoked_at: utcnow()}, synchronize_session=False)
    db.session.commit()
    return doctor


def hard_delete_doctor(doctor_id: str) -> None:
    get_doctor_or_404(doctor_id)
    _cancel_scheduled_for_user(doctor_id, as_doctor=True, as_patient=False)
    db.session.flush()
    Appointment.query.filter(
        (Appointment.doctor_id == doctor_id) | (Appointment.patient_id == doctor_id)
    ).delete(synchronize_session=False)
    DoctorAvailability.query.filter_by(doctor_id=doctor_id).delete()
    DoctorScheduleSettings.query.filter_by(doctor_id=doctor_id).delete()
    RefreshToken.query.filter_by(user_id=doctor_id).delete()
    PasswordResetOtp.query.filter_by(user_id=doctor_id).delete()
    User.query.filter_by(id=doctor_id).delete()
    db.session.commit()


def soft_delete_patient(patient_id: str) -> User:
    patient = get_patient(patient_id)
    patient.is_active = False
    patient.updated_at = utcnow()
    RefreshToken.query.filter(
        RefreshToken.user_id == patient_id, RefreshToken.revoked_at.is_(None)
    ).update({RefreshToken.revoked_at: utcnow()}, synchronize_session=False)
    db.session.commit()
    return patient


def hard_delete_patient(patient_id: str) -> None:
    get_patient(patient_id)
    _cancel_scheduled_for_user(patient_id, as_doctor=False, as_patient=True)
    db.session.flush()
    Appointment.query.filter(Appointment.patient_id == patient_id).delete(
        synchronize_session=False
    )
    from app.patients.links import delete_links_for_user

    delete_links_for_user(patient_id)
    RefreshToken.query.filter_by(user_id=patient_id).delete()
    PasswordResetOtp.query.filter_by(user_id=patient_id).delete()
    User.query.filter_by(id=patient_id).delete()
    db.session.commit()
