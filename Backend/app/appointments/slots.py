from collections import Counter
from datetime import date, datetime, time, timedelta

from app.extensions import db
from app.models.appointment import Appointment
from app.models.availability import DoctorAvailability
from app.models.schedule_settings import (
    DEFAULT_HORIZON_DAYS,
    DEFAULT_SLOT_CAPACITY,
    DEFAULT_SLOT_DURATION,
    DoctorScheduleSettings,
)
from app.security.ist import (
    combine_ist,
    earliest_bookable_utc,
    format_hhmm,
    format_ist_date,
    ist_to_utc_naive,
    weekday_monday0,
)


def get_or_create_settings(doctor_id: str) -> DoctorScheduleSettings:
    settings = db.session.get(DoctorScheduleSettings, doctor_id)
    if settings is not None:
        return settings
    settings = DoctorScheduleSettings(
        doctor_id=doctor_id,
        slot_duration_minutes=DEFAULT_SLOT_DURATION,
        slot_capacity=DEFAULT_SLOT_CAPACITY,
        booking_horizon_days=DEFAULT_HORIZON_DAYS,
    )
    db.session.add(settings)
    db.session.commit()
    return settings


def list_availability(doctor_id: str) -> list[DoctorAvailability]:
    return (
        DoctorAvailability.query.filter_by(doctor_id=doctor_id)
        .order_by(DoctorAvailability.day_of_week.asc(), DoctorAvailability.start_time.asc())
        .all()
    )


def generate_slot_starts(
    doctor_id: str, day: date, *, duration_minutes: int | None = None
) -> list[datetime]:
    duration = duration_minutes or get_or_create_settings(doctor_id).slot_duration_minutes
    windows = DoctorAvailability.query.filter_by(
        doctor_id=doctor_id, day_of_week=weekday_monday0(day)
    ).all()
    candidates: list[datetime] = []
    for window in windows:
        cursor = combine_ist(day, window.start_time)
        end = combine_ist(day, window.end_time)
        while cursor + timedelta(minutes=duration) <= end:
            candidates.append(cursor)
            cursor += timedelta(minutes=duration)
    return candidates


def _booked_counts(doctor_id: str, day: date) -> Counter:
    rows = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status == "scheduled",
        Appointment.start_at >= ist_to_utc_naive(combine_ist(day, time(0, 0))),
        Appointment.start_at
        < ist_to_utc_naive(combine_ist(day + timedelta(days=1), time(0, 0))),
    ).all()
    return Counter(row.start_at for row in rows)


def free_slots(
    doctor_id: str,
    day: date,
    *,
    from_time: time | None = None,
    to_time: time | None = None,
) -> list[dict]:
    settings = get_or_create_settings(doctor_id)
    earliest = earliest_bookable_utc()
    counts = _booked_counts(doctor_id, day)
    slots = []
    for start_ist in generate_slot_starts(
        doctor_id, day, duration_minutes=settings.slot_duration_minutes
    ):
        if from_time and start_ist.time() < from_time:
            continue
        if to_time and start_ist.time() >= to_time:
            continue
        start_utc = ist_to_utc_naive(start_ist)
        if start_utc < earliest:
            continue
        booked_count = counts.get(start_utc, 0)
        remaining = settings.slot_capacity - booked_count
        if remaining <= 0:
            continue
        slots.append(
            {
                "date": format_ist_date(day),
                "time": format_hhmm(start_ist.time()),
                "capacity": settings.slot_capacity,
                "booked_count": booked_count,
                "remaining": remaining,
            }
        )
    return slots


def is_slot_available(
    doctor_id: str,
    day: date,
    when: time,
    *,
    ignore_appointment_id: str | None = None,
) -> bool:
    settings = get_or_create_settings(doctor_id)
    start_ist = combine_ist(day, when)
    start_utc = ist_to_utc_naive(start_ist)
    if start_utc < earliest_bookable_utc():
        return False
    starts = generate_slot_starts(
        doctor_id, day, duration_minutes=settings.slot_duration_minutes
    )
    if start_ist not in starts:
        return False
    query = Appointment.query.filter_by(
        doctor_id=doctor_id, start_at=start_utc, status="scheduled"
    )
    if ignore_appointment_id:
        query = query.filter(Appointment.id != ignore_appointment_id)
    booked_count = query.count()
    return booked_count < settings.slot_capacity
