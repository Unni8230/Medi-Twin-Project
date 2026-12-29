from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from marshmallow import ValidationError

from app.appointments.errors import AppointmentError
from app.appointments.schemas import (
    AvailabilityReplaceSchema,
    DoctorSearchSchema,
    RescheduleAppointmentSchema,
    ScheduleSettingsSchema,
    SlotsQuerySchema,
)
from app.appointments.service import (
    availability_dates_for_doctor,
    cancel_appointment,
    doctor_card,
    get_active_doctor,
    get_schedule_settings,
    linked_patients_for_doctor,
    list_doctor_appointments,
    replace_availability,
    reschedule_appointment,
    search_doctors,
    update_schedule_settings,
)
from app.appointments.slots import free_slots, list_availability
from app.errors import api_error
from app.security.decorators import role_required
from app.utils.pagination import parse_pagination_args

doctors_bp = Blueprint("doctors", __name__)


def _handle(action):
    try:
        body, status = action()
    except AppointmentError as exc:
        return api_error(exc.code, exc.message, exc.status, exc.details)
    except ValidationError as exc:
        return api_error("validation_error", "Request validation failed.", 422, exc.messages)
    return jsonify(body), status


@doctors_bp.get("")
def list_doctors():
    """
    Search active doctors
    Public. Patients and caregivers use this when booking.
    ---
    tags:
      - Doctors
    parameters:
      - in: query
        name: name
        type: string
      - in: query
        name: specialization
        type: string
      - in: query
        name: date
        type: string
      - in: query
        name: from_time
        type: string
      - in: query
        name: to_time
        type: string
      - in: query
        name: page
        type: integer
      - in: query
        name: page_size
        type: integer
    responses:
      200:
        description: Paginated doctors
        schema:
          $ref: '#/definitions/PaginatedDoctorList'
    """
    return _handle(_list_doctors)


@doctors_bp.get("/me/availability")
@role_required("doctor")
def get_my_availability():
    """
    Get my weekly availability
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    responses:
      200:
        description: Weekly windows
        schema:
          $ref: '#/definitions/AvailabilityResponse'
    """
    rows = list_availability(get_jwt_identity())
    return jsonify({"windows": [row.to_public() for row in rows]})


@doctors_bp.put("/me/availability")
@role_required("doctor")
def put_my_availability():
    """
    Replace my weekly availability
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/AvailabilityReplaceRequest'
    responses:
      200:
        description: Updated windows
        schema:
          $ref: '#/definitions/AvailabilityResponse'
    """
    return _handle(_put_my_availability)


@doctors_bp.get("/me/schedule-settings")
@role_required("doctor")
def get_my_settings():
    """
    Get my schedule settings
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    responses:
      200:
        description: Settings
        schema:
          $ref: '#/definitions/ScheduleSettingsResponse'
    """
    return _handle(lambda: ({"settings": get_schedule_settings(get_jwt_identity()).to_public()}, 200))


@doctors_bp.put("/me/schedule-settings")
@role_required("doctor")
def put_my_settings():
    """
    Update my schedule settings
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/ScheduleSettingsRequest'
    responses:
      200:
        description: Updated settings
        schema:
          $ref: '#/definitions/ScheduleSettingsResponse'
    """
    return _handle(_put_my_settings)


@doctors_bp.get("/me/appointments")
@role_required("doctor")
def my_appointments():
    """
    List my upcoming appointments
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    parameters:
      - in: query
        name: page
        type: integer
      - in: query
        name: page_size
        type: integer
    responses:
      200:
        description: Paginated appointments
        schema:
          $ref: '#/definitions/PaginatedAppointmentList'
    """
    page, page_size = parse_pagination_args()
    return jsonify(
        list_doctor_appointments(
            get_jwt_identity(), upcoming_only=True, page=page, page_size=page_size
        )
    )


@doctors_bp.post("/me/appointments/<appointment_id>/reschedule")
@role_required("doctor")
def doctor_reschedule(appointment_id):
    """
    Doctor reschedules an appointment
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    parameters:
      - in: path
        name: appointment_id
        type: string
        required: true
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/RescheduleAppointmentRequest'
    responses:
      200:
        description: Rescheduled
        schema:
          $ref: '#/definitions/AppointmentResponse'
    """
    return _handle(lambda: _doctor_reschedule(appointment_id))


@doctors_bp.post("/me/appointments/<appointment_id>/cancel")
@role_required("doctor")
def doctor_cancel(appointment_id):
    """
    Doctor cancels an appointment
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    parameters:
      - in: path
        name: appointment_id
        type: string
        required: true
    responses:
      200:
        description: Cancelled
        schema:
          $ref: '#/definitions/AppointmentResponse'
    """
    return _handle(lambda: _doctor_cancel(appointment_id))


@doctors_bp.get("/me/patients")
@role_required("doctor")
def my_patients():
    """
    Linked patients from future scheduled appointments
    ---
    tags:
      - Doctors
    security:
      - Bearer: []
    parameters:
      - in: query
        name: page
        type: integer
      - in: query
        name: page_size
        type: integer
    responses:
      200:
        description: Paginated patients
        schema:
          $ref: '#/definitions/PaginatedPatientList'
    """
    page, page_size = parse_pagination_args()
    return jsonify(
        linked_patients_for_doctor(get_jwt_identity(), page=page, page_size=page_size)
    )


@doctors_bp.get("/<doctor_id>/slots")
def get_doctor_slots(doctor_id):
    """
    Free IST slots for a doctor on a date
    Also returns that doctor's public details in a separate `doctor` array.
    ---
    tags:
      - Doctors
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
      - in: query
        name: date
        type: string
        required: true
    responses:
      200:
        description: Separate `doctor` array (one item) plus `slots` array
        schema:
          $ref: '#/definitions/SlotListResponse'
        examples:
          application/json:
            doctor:
              - id: "6f1b4d2e-8c3a-4e91-9b2d-1a2b3c4d5e6f"
                name: "Dr Mary"
                email: "mary@example.com"
                phone_number: "+919000000401"
                specialization: "Neurology"
                is_active: true
            slots:
              - date: "29/12/2026"
                time: "10:00"
                capacity: 30
                booked_count: 0
                remaining: 30
    """
    return _handle(lambda: _get_slots(doctor_id))


@doctors_bp.get("/<doctor_id>")
def get_doctor_public(doctor_id):
    """
    Doctor public profile
    Includes bookable IST dates from today through the doctor's booking horizon
    (default 14 days) where at least one free slot remains.
    ---
    tags:
      - Doctors
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
    responses:
      200:
        description: Doctor card plus booking_horizon_days and availability_dates
        schema:
          $ref: '#/definitions/DoctorPublicResponse'
    """
    return _handle(lambda: _get_doctor(doctor_id))


def _list_doctors():
    payload = DoctorSearchSchema().load(
        {
            "name": request.args.get("name") or None,
            "specialization": request.args.get("specialization") or None,
            "date": request.args.get("date") or None,
            "from_time": request.args.get("from_time") or None,
            "to_time": request.args.get("to_time") or None,
        }
    )
    page, page_size = parse_pagination_args()
    return (
        search_doctors(
            name=payload.get("name"),
            specialization=payload.get("specialization"),
            day=payload.get("date"),
            from_time=payload.get("from_time"),
            to_time=payload.get("to_time"),
            page=page,
            page_size=page_size,
        ),
        200,
    )


def _get_doctor(doctor_id):
    doctor = get_active_doctor(doctor_id)
    return {
        "doctor": doctor_card(doctor),
        **availability_dates_for_doctor(doctor_id),
    }, 200


def _get_slots(doctor_id):
    doctor = get_active_doctor(doctor_id)
    payload = SlotsQuerySchema().load({"date": request.args.get("date")})
    return {
        "doctor": [doctor_card(doctor)],
        "slots": free_slots(doctor_id, payload["date"]),
    }, 200


def _put_my_availability():
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    payload = AvailabilityReplaceSchema().load(data)
    rows = replace_availability(get_jwt_identity(), payload["windows"])
    return {"windows": [row.to_public() for row in rows]}, 200


def _put_my_settings():
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    payload = ScheduleSettingsSchema().load(data)
    settings = update_schedule_settings(get_jwt_identity(), payload)
    return {"settings": settings.to_public()}, 200


def _doctor_reschedule(appointment_id):
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    payload = RescheduleAppointmentSchema().load(data)
    appointment = reschedule_appointment(
        appointment_id,
        actor_id=get_jwt_identity(),
        actor_role="doctor",
        day=payload["date"],
        when=payload["time"],
    )
    return {"appointment": appointment.to_public()}, 200


def _doctor_cancel(appointment_id):
    appointment = cancel_appointment(
        appointment_id, actor_id=get_jwt_identity(), actor_role="doctor"
    )
    return {"appointment": appointment.to_public()}, 200
