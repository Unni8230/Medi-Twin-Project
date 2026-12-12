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
)
from app.errors import api_error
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


@appointments_bp.post("")
@role_required("patient")
def create_appointment():
    """
    Book an appointment
    Returns a token like TKN#001 for the slot.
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
    """
    return _handle(_create)


@appointments_bp.get("/me")
@role_required("patient")
def my_appointments():
    """
    List my upcoming appointments
    ---
    tags:
      - Appointments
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
        list_patient_appointments(
            get_jwt_identity(), upcoming_only=True, page=page, page_size=page_size
        )
    )


@appointments_bp.post("/<appointment_id>/reschedule")
@role_required("patient")
def reschedule(appointment_id):
    """
    Reschedule my appointment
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
    """
    return _handle(lambda: _reschedule(appointment_id))


@appointments_bp.post("/<appointment_id>/cancel")
@role_required("patient")
def cancel(appointment_id):
    """
    Cancel my appointment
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
    """
    return _handle(lambda: _cancel(appointment_id))


def _create():
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    payload = BookAppointmentSchema().load(data)
    appointment = book_appointment(
        get_jwt_identity(),
        payload["doctor_id"],
        payload["date"],
        payload["time"],
    )
    return {"appointment": appointment.to_public()}, 201


def _reschedule(appointment_id):
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    payload = RescheduleAppointmentSchema().load(data)
    appointment = reschedule_appointment(
        appointment_id,
        actor_id=get_jwt_identity(),
        actor_role="patient",
        day=payload["date"],
        when=payload["time"],
    )
    return {"appointment": appointment.to_public()}, 200


def _cancel(appointment_id):
    appointment = cancel_appointment(
        appointment_id, actor_id=get_jwt_identity(), actor_role="patient"
    )
    return {"appointment": appointment.to_public()}, 200
