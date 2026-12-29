from flask import Blueprint, jsonify, request
from marshmallow import ValidationError

from app.appointments.errors import AppointmentError
from app.appointments.schemas import AvailabilityReplaceSchema, ScheduleSettingsSchema
from app.appointments.service import (
    get_patient,
    get_schedule_settings,
    hard_delete_doctor,
    hard_delete_patient,
    linked_patients_for_doctor,
    list_appointments_admin,
    list_doctors_admin,
    list_patients,
    replace_availability,
    soft_delete_doctor,
    soft_delete_patient,
    update_schedule_settings,
)
from app.appointments.slots import list_availability
from app.auth.schemas import DoctorCreateSchema, DoctorUpdateSchema
from app.auth.service import (
    AuthError,
    create_user,
    get_doctor as fetch_doctor,
    update_doctor,
)
from app.errors import api_error
from app.models.user import User
from app.patients.links import PatientLinkError, list_links_admin, revoke_as_admin
from app.security.decorators import role_required
from app.utils.pagination import parse_pagination_args

admin_bp = Blueprint("admin", __name__)


@admin_bp.post("/doctors")
@role_required("admin")
def create_doctor():
    """
    Create a doctor
    No password. The doctor logs in with POST /api/auth/otp then POST /api/auth/login.
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/DoctorCreateRequest'
    responses:
      201:
        description: Doctor created
        schema:
          $ref: '#/definitions/DoctorResponse'
      401:
        description: Authentication failed
        schema:
          $ref: '#/definitions/Error'
      403:
        description: Caller is not an admin
        schema:
          $ref: '#/definitions/Error'
      409:
        description: Email or phone already exists
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_create_doctor)


@admin_bp.get("/doctors")
@role_required("admin")
def list_doctors():
    """
    List doctors
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    responses:
      200:
        description: Doctors ordered by creation time
        schema:
          $ref: '#/definitions/DoctorListResponse'
      401:
        description: Authentication failed
        schema:
          $ref: '#/definitions/Error'
      403:
        description: Caller is not an admin
        schema:
          $ref: '#/definitions/Error'
    """
    page, page_size = parse_pagination_args()
    name = request.args.get("name") or None
    active_only = (request.args.get("active_only") or "").lower() in {"1", "true", "yes"}
    return jsonify(
        list_doctors_admin(
            name=name, active_only=active_only, page=page, page_size=page_size
        )
    )


@admin_bp.get("/doctors/<doctor_id>")
@role_required("admin")
def get_doctor(doctor_id):
    """
    Get one doctor
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
    responses:
      200:
        description: Doctor profile
        schema:
          $ref: '#/definitions/DoctorResponse'
      401:
        description: Authentication failed
        schema:
          $ref: '#/definitions/Error'
      403:
        description: Caller is not an admin
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Doctor not found
        schema:
          $ref: '#/definitions/Error'
    """
    try:
        doctor = fetch_doctor(doctor_id)
    except AuthError as exc:
        return api_error(exc.code, exc.message, exc.status)
    return jsonify({"doctor": doctor.to_public()})


@admin_bp.patch("/doctors/<doctor_id>")
@role_required("admin")
def patch_doctor(doctor_id):
    """
    Update a doctor
    Partial update. Send only the fields that should change. No password; login is email + OTP.
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/DoctorUpdateRequest'
    responses:
      200:
        description: Doctor updated
        schema:
          $ref: '#/definitions/DoctorResponse'
      401:
        description: Authentication failed
        schema:
          $ref: '#/definitions/Error'
      403:
        description: Caller is not an admin
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Doctor not found
        schema:
          $ref: '#/definitions/Error'
      409:
        description: Email or phone already exists
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _update_doctor(doctor_id))


@admin_bp.delete("/doctors/<doctor_id>")
@role_required("admin")
def delete_doctor(doctor_id):
    """
    Soft or hard delete a doctor
    Query mode=soft (default) or mode=hard.
    Hard delete cancels scheduled appointments then removes the doctor.
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
      - in: query
        name: mode
        type: string
        enum: [soft, hard]
        required: false
    responses:
      200:
        description: Doctor soft-deleted or hard-deleted confirmation
      404:
        description: Doctor not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_appointments(lambda: _delete_doctor(doctor_id))


@admin_bp.get("/patients")
@role_required("admin")
def list_all_patients():
    """
    List all patients
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: query
        name: name
        type: string
        required: false
      - in: query
        name: active_only
        type: boolean
        required: false
    responses:
      200:
        description: Patients
        schema:
          $ref: '#/definitions/PatientListResponse'
    """
    name = request.args.get("name") or None
    active_only = (request.args.get("active_only") or "").lower() in {"1", "true", "yes"}
    page, page_size = parse_pagination_args()
    return jsonify(
        list_patients(
            name=name, active_only=active_only, page=page, page_size=page_size
        )
    )


@admin_bp.delete("/patients/<patient_id>")
@role_required("admin")
def delete_patient(patient_id):
    """
    Soft or hard delete a patient
    Query mode=soft (default) or mode=hard.
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: patient_id
        type: string
        required: true
      - in: query
        name: mode
        type: string
        enum: [soft, hard]
    responses:
      200:
        description: Patient deleted or deactivated
    """
    return _handle_appointments(lambda: _delete_patient(patient_id))


@admin_bp.get("/patient-links")
@role_required("admin")
def list_patient_links():
    """
    List all patient–caregiver links
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: query
        name: page
        type: integer
      - in: query
        name: page_size
        type: integer
      - in: query
        name: status
        type: string
        enum: [pending, active, revoked]
    responses:
      200:
        description: Paginated caregiver links
        schema:
          $ref: '#/definitions/PaginatedPatientLinkList'
    """
    page, page_size = parse_pagination_args()
    status = request.args.get("status") or None
    return jsonify(
        list_links_admin(page=page, page_size=page_size, status=status)
    )


@admin_bp.delete("/patient-links/<link_id>")
@role_required("admin")
def revoke_patient_link(link_id):
    """
    Revoke a patient–caregiver link
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: link_id
        type: string
        required: true
    responses:
      200:
        description: Link revoked
      404:
        description: Link not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_links(lambda: (revoke_as_admin(link_id), 200))


@admin_bp.get("/patients/<patient_id>")
@role_required("admin")
def get_one_patient(patient_id):
    """
    Get one patient
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: patient_id
        type: string
        required: true
    responses:
      200:
        description: Patient profile
        schema:
          $ref: '#/definitions/PatientResponse'
      404:
        description: Not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_appointments(lambda: ({"patient": get_patient(patient_id).to_public()}, 200))


@admin_bp.get("/patients/<patient_id>/appointments")
@role_required("admin")
def get_patient_appointments(patient_id):
    """
    List appointments for one patient
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: patient_id
        type: string
        required: true
      - in: query
        name: status
        type: string
        required: false
        enum: [scheduled, cancelled]
      - in: query
        name: upcoming
        type: boolean
        required: false
    responses:
      200:
        description: Patient appointments
        schema:
          $ref: '#/definitions/AppointmentListResponse'
      404:
        description: Patient not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_appointments(lambda: _patient_appointments(patient_id))


@admin_bp.get("/appointments")
@role_required("admin")
def list_all_appointments():
    """
    List all appointments
    Optional filters: doctor_id, patient_id, status, upcoming.
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: query
        name: doctor_id
        type: string
        required: false
      - in: query
        name: patient_id
        type: string
        required: false
      - in: query
        name: status
        type: string
        required: false
        enum: [scheduled, cancelled]
      - in: query
        name: upcoming
        type: boolean
        required: false
    responses:
      200:
        description: Appointments
        schema:
          $ref: '#/definitions/AppointmentListResponse'
    """
    upcoming = (request.args.get("upcoming") or "").lower() in {"1", "true", "yes"}
    page, page_size = parse_pagination_args()
    return jsonify(
        list_appointments_admin(
            doctor_id=request.args.get("doctor_id") or None,
            patient_id=request.args.get("patient_id") or None,
            status=request.args.get("status") or None,
            upcoming_only=upcoming,
            page=page,
            page_size=page_size,
        )
    )


@admin_bp.get("/doctors/<doctor_id>/appointments")
@role_required("admin")
def get_doctor_appointments(doctor_id):
    """
    List appointments for one doctor
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
      - in: query
        name: status
        type: string
        required: false
        enum: [scheduled, cancelled]
      - in: query
        name: upcoming
        type: boolean
        required: false
    responses:
      200:
        description: Doctor appointments
        schema:
          $ref: '#/definitions/AppointmentListResponse'
      404:
        description: Doctor not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_appointments(lambda: _doctor_appointments(doctor_id))


@admin_bp.get("/doctors/<doctor_id>/patients")
@role_required("admin")
def get_doctor_linked_patients(doctor_id):
    """
    Patients linked to a doctor via future scheduled appointments
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
    responses:
      200:
        description: Linked patients
        schema:
          $ref: '#/definitions/PatientListResponse'
      404:
        description: Doctor not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_appointments(lambda: _doctor_patients(doctor_id))


@admin_bp.get("/doctors/<doctor_id>/schedule-settings")
@role_required("admin")
def get_doctor_schedule_settings(doctor_id):
    """
    Get a doctor's schedule settings
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
    responses:
      200:
        description: Settings
        schema:
          $ref: '#/definitions/ScheduleSettingsResponse'
    """
    return _handle_appointments(
        lambda: ({"settings": get_schedule_settings(doctor_id).to_public()}, 200)
    )


@admin_bp.put("/doctors/<doctor_id>/schedule-settings")
@role_required("admin")
def put_doctor_schedule_settings(doctor_id):
    """
    Update a doctor's schedule settings
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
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
    return _handle_appointments(lambda: _put_schedule_settings(doctor_id))


@admin_bp.get("/doctors/<doctor_id>/availability")
@role_required("admin")
def get_doctor_availability(doctor_id):
    """
    Get a doctor's weekly availability
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
    responses:
      200:
        description: Weekly windows
        schema:
          $ref: '#/definitions/AvailabilityResponse'
      404:
        description: Doctor not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_appointments(lambda: _get_availability(doctor_id))


@admin_bp.put("/doctors/<doctor_id>/availability")
@role_required("admin")
def put_doctor_availability(doctor_id):
    """
    Replace a doctor's weekly availability
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: path
        name: doctor_id
        type: string
        required: true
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
      404:
        description: Doctor not found
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle_appointments(lambda: _put_availability(doctor_id))


def _patient_appointments(patient_id):
    get_patient(patient_id)
    upcoming = (request.args.get("upcoming") or "").lower() in {"1", "true", "yes"}
    page, page_size = parse_pagination_args()
    return (
        list_appointments_admin(
            patient_id=patient_id,
            status=request.args.get("status") or None,
            upcoming_only=upcoming,
            page=page,
            page_size=page_size,
        ),
        200,
    )


def _require_doctor(doctor_id: str) -> User:
    doctor = User.query.filter_by(id=doctor_id, role="doctor").first()
    if doctor is None:
        raise AppointmentError("not_found", "Doctor not found.", 404)
    return doctor


def _doctor_appointments(doctor_id):
    _require_doctor(doctor_id)
    upcoming = (request.args.get("upcoming") or "").lower() in {"1", "true", "yes"}
    page, page_size = parse_pagination_args()
    return (
        list_appointments_admin(
            doctor_id=doctor_id,
            status=request.args.get("status") or None,
            upcoming_only=upcoming,
            page=page,
            page_size=page_size,
        ),
        200,
    )


def _doctor_patients(doctor_id):
    _require_doctor(doctor_id)
    page, page_size = parse_pagination_args()
    return linked_patients_for_doctor(doctor_id, page=page, page_size=page_size), 200


def _delete_patient(patient_id):
    mode = (request.args.get("mode") or "soft").lower()
    if mode == "hard":
        hard_delete_patient(patient_id)
        return {"message": "Patient hard-deleted."}, 200
    if mode != "soft":
        raise AppointmentError(
            "validation_error", "mode must be soft or hard.", 422
        )
    patient = soft_delete_patient(patient_id)
    return {"patient": patient.to_public()}, 200


def _get_availability(doctor_id):
    doctor = User.query.filter_by(id=doctor_id, role="doctor").first()
    if doctor is None:
        raise AppointmentError("not_found", "Doctor not found.", 404)
    rows = list_availability(doctor_id)
    return {"windows": [row.to_public() for row in rows]}, 200


def _put_availability(doctor_id):
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    try:
        payload = AvailabilityReplaceSchema().load(data)
    except ValidationError as exc:
        raise AppointmentError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    rows = replace_availability(doctor_id, payload["windows"])
    return {"windows": [row.to_public() for row in rows]}, 200


def _put_schedule_settings(doctor_id):
    if not request.is_json:
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppointmentError("validation_error", "Request body must be JSON.", 422)
    try:
        payload = ScheduleSettingsSchema().load(data)
    except ValidationError as exc:
        raise AppointmentError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    settings = update_schedule_settings(doctor_id, payload)
    return {"settings": settings.to_public()}, 200


def _create_doctor():
    if not request.is_json:
        raise AuthError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AuthError("validation_error", "Request body must be JSON.", 422)
    try:
        payload = DoctorCreateSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    doctor = create_user(
        role="doctor",
        name=payload["name"],
        email=payload["email"],
        password=payload.get("password"),
        gender=payload["gender"],
        date_of_birth=payload["date_of_birth"],
        phone_number=payload["phone_number"],
        specialization=payload["specialization"],
    )
    return {"doctor": doctor.to_public()}, 201


def _update_doctor(doctor_id):
    if not request.is_json:
        raise AuthError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AuthError("validation_error", "Request body must be JSON.", 422)
    try:
        payload = DoctorUpdateSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    doctor = update_doctor(doctor_id, payload)
    return {"doctor": doctor.to_public()}, 200


def _delete_doctor(doctor_id):
    mode = (request.args.get("mode") or "soft").lower()
    if mode == "hard":
        hard_delete_doctor(doctor_id)
        return {"message": "Doctor hard-deleted."}, 200
    if mode != "soft":
        raise AppointmentError(
            "validation_error", "mode must be soft or hard.", 422
        )
    doctor = soft_delete_doctor(doctor_id)
    return {"doctor": doctor.to_public()}, 200


def _handle(action):
    try:
        body, status = action()
    except AuthError as exc:
        details = {}
        if isinstance(exc.__cause__, ValidationError):
            details = exc.__cause__.messages
        return api_error(exc.code, exc.message, exc.status, details)
    return jsonify(body), status


def _handle_appointments(action):
    try:
        body, status = action()
    except AppointmentError as exc:
        return api_error(exc.code, exc.message, exc.status, exc.details)
    except ValidationError as exc:
        return api_error("validation_error", "Request validation failed.", 422, exc.messages)
    return jsonify(body), status


def _handle_links(action):
    try:
        body, status = action()
    except PatientLinkError as exc:
        return api_error(exc.code, exc.message, exc.status, exc.details)
    return jsonify(body), status
