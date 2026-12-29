from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from marshmallow import ValidationError

from app.appointments.errors import AppointmentError
from app.appointments.schemas import BookAppointmentSchema, RescheduleAppointmentSchema
from app.appointments.service import (
    book_appointment,
    cancel_appointment,
    list_patient_appointments,
    reschedule_appointment,
    resolve_patient_for_actor,
)
from app.errors import api_error
from app.extensions import db
from app.models.user import User
from app.security.decorators import role_required
from app.utils.pagination import parse_pagination_args

appointments_bp = Blueprint("appointments", __name__)


def _handle(action):
    try:
        body, status = action()
    except AppointmentError as exc:
        return api_error(exc.code, exc.message, exc.status, exc.details)
    except ValidationError as exc:
        return api_error("validation_error", "Request validation failed.", 422, exc.messages)
    return jsonify(body), status


def _actor() -> User:
    user = db.session.get(User, get_jwt_identity())
    if user is None or not user.is_active:
        raise AppointmentError("unauthorized", "Authentication is required.", 401)
    return user


@appointments_bp.post("")
@role_required("patient", "caregiver")
def create_appointment():
    """
    Book an appointment
    Patients book for themselves. Caregivers must send patient_id for a patient they actively care for.
    The appointment always belongs to the patient. Returns a token like TKN#001.
    ---
    tags:
      - Appointments
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/BookAppointmentRequest'
    responses:
      201:
        description: Appointment created
        schema:
          $ref: '#/definitions/AppointmentResponse'
      403:
        description: Caregiver is not linked to that patient
        schema:
          $ref: '#/definitions/Error'
      409:
        description: Slot unavailable or overlapping
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_create)


@appointments_bp.get("/me")
@role_required("patient", "caregiver")
def my_appointments():
    """
    List upcoming appointments
    Patients see their own. Caregivers must pass patient_id for a linked patient.
    ---
    tags:
      - Appointments
    security:
      - Bearer: []
    parameters:
      - in: query
        name: patient_id
        type: string
        description: Required for caregivers. Ignored for patients (always self).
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
      422:
        description: Caregiver omitted patient_id
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_list_mine)


@appointments_bp.post("/<appointment_id>/reschedule")
@role_required("patient", "caregiver")
def reschedule(appointment_id):
    """
    Reschedule an appointment
    Patients may reschedule their own. Caregivers may reschedule a linked patient's appointment.
    ---
    tags:
      - Appointments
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
        description: Appointment rescheduled
        schema:
          $ref: '#/definitions/AppointmentResponse'
      403:
        description: Not allowed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _reschedule(appointment_id))


@appointments_bp.post("/<appointment_id>/cancel")
@role_required("patient", "caregiver")
def cancel(appointment_id):
    """
    Cancel an appointment
    Patients may cancel their own. Caregivers may cancel a linked patient's appointment.
    ---
    tags:
      - Appointments
    security:
      - Bearer: []
    parameters:
      - in: path
        name: appointment_id
        type: string
        required: true
    responses:
      200:
        description: Appointment cancelled
        schema:
          $ref: '#/definitions/AppointmentResponse'
      403:
        description: Not allowed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _cancel(appointment_id))


def _create():
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    payload = BookAppointmentSchema().load(data)
    actor = _actor()
    patient = resolve_patient_for_actor(
        actor.id, actor.role, payload.get("patient_id")
    )
    appointment = book_appointment(
        patient.id,
        payload["doctor_id"],
        payload["date"],
        payload["time"],
        booked_by_id=actor.id,
    )
    return {"appointment": appointment.to_public()}, 201


def _list_mine():
    actor = _actor()
    patient = resolve_patient_for_actor(
        actor.id, actor.role, request.args.get("patient_id")
    )
    page, page_size = parse_pagination_args()
    return (
        list_patient_appointments(
            patient.id, upcoming_only=True, page=page, page_size=page_size
        ),
        200,
    )


def _reschedule(appointment_id):
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    payload = RescheduleAppointmentSchema().load(data)
    actor = _actor()
    appointment = reschedule_appointment(
        appointment_id,
        actor_id=actor.id,
        actor_role=actor.role,
        day=payload["date"],
        when=payload["time"],
    )
    return {"appointment": appointment.to_public()}, 200


def _cancel(appointment_id):
    actor = _actor()
    appointment = cancel_appointment(
        appointment_id, actor_id=actor.id, actor_role=actor.role
    )
    return {"appointment": appointment.to_public()}, 200
