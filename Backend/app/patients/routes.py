from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from marshmallow import ValidationError

from app.appointments.service import linked_doctors_for_patient
from app.errors import api_error
from app.patients.links import (
    PatientLinkError,
    confirm_caregiver_link,
    create_caregiver,
    get_my_caregiver,
    get_viewable_patient_profile,
    request_caregiver_link,
    revoke_my_caregiver,
)
from app.patients.schemas import (
    ConfirmCaregiverLinkSchema,
    CreateCaregiverSchema,
    LinkCaregiverSchema,
)
from app.security.decorators import role_required
from app.utils.pagination import parse_pagination_args

patients_bp = Blueprint("patients", __name__)


def _require_json() -> dict:
    if not request.is_json:
        raise PatientLinkError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise PatientLinkError("validation_error", "Request body must be JSON.", 422)
    return data


def _handle(action):
    try:
        body, status = action()
    except PatientLinkError as exc:
        return api_error(exc.code, exc.message, exc.status, exc.details)
    except ValidationError as exc:
        return api_error(
            "validation_error", "Request validation failed.", 422, exc.messages
        )
    return jsonify(body), status


@patients_bp.get("/me/doctors")
@role_required("patient")
def my_doctors():
    """
    Linked doctors from future scheduled appointments
    ---
    tags:
      - Patients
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
        description: Paginated linked doctors
        schema:
          $ref: '#/definitions/PaginatedDoctorList'
    """
    page, page_size = parse_pagination_args()
    return jsonify(
        linked_doctors_for_patient(get_jwt_identity(), page=page, page_size=page_size)
    )


@patients_bp.get("/me/caregiver")
@role_required("patient")
def my_caregiver():
    """
    Get my caregiver
    A patient has at most one caregiver. Returns caregiver null when none is linked.
    Pending invites are included so the patient can confirm or remove them.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    responses:
      200:
        description: Current caregiver or null
        schema:
          $ref: '#/definitions/MyCaregiverResponse'
    """
    return _handle(lambda: (get_my_caregiver(get_jwt_identity()), 200))


@patients_bp.post("/me/caregiver")
@role_required("patient")
def create_my_caregiver():
    """
    Create a new caregiver account for me
    Creates a caregiver user and an active patient→caregiver link immediately.
    The caregiver logs in with email + OTP. Fails if this patient already has a caregiver.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/CreateCaregiverRequest'
    responses:
      201:
        description: Caregiver created and invited
        schema:
          $ref: '#/definitions/CaregiverCreatedResponse'
      409:
        description: Patient already has a caregiver, or email/phone exists
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_create_caregiver)


@patients_bp.delete("/me/caregiver")
@role_required("patient")
def revoke_my_caregiver_view():
    """
    Remove my caregiver
    Revokes the pending or active caregiver link. The patient can then add another.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    responses:
      200:
        description: Link revoked
        schema:
          $ref: '#/definitions/CaregiverLinkSummary'
      404:
        description: No caregiver is linked
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: (revoke_my_caregiver(get_jwt_identity()), 200))


@patients_bp.post("/me/caregiver-links")
@role_required("patient")
def start_caregiver_link():
    """
    Start linking an existing caregiver by email
    Emails an OTP to the caregiver. The patient then confirms with POST /api/patients/me/caregiver-links/confirm.
    The email must already belong to a caregiver account.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/LinkCaregiverRequest'
    responses:
      200:
        description: OTP sent to the caregiver
        schema:
          $ref: '#/definitions/LinkCaregiverResponse'
      404:
        description: Email not found
        schema:
          $ref: '#/definitions/Error'
      409:
        description: Patient already has a caregiver
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Email is not a caregiver, or validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_start_link)


@patients_bp.post("/me/caregiver-links/confirm")
@role_required("patient")
def confirm_my_caregiver_link():
    """
    Confirm a pending caregiver link with OTP
    The patient types the 6-digit code that was emailed to the caregiver.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/ConfirmCaregiverLinkRequest'
    responses:
      200:
        description: Link activated
        schema:
          $ref: '#/definitions/CaregiverCard'
      401:
        description: Invalid OTP
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Pending link not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_confirm_link)


@patients_bp.get("/<patient_id>/profile")
@role_required("patient", "caregiver")
def patient_profile(patient_id):
    """
    View a patient profile
    Allowed for the patient themselves, or their active caregiver.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    parameters:
      - in: path
        name: patient_id
        type: string
        required: true
    responses:
      200:
        description: Full patient profile
        schema:
          $ref: '#/definitions/PatientProfileResponse'
      403:
        description: Not allowed
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(
        lambda: (get_viewable_patient_profile(get_jwt_identity(), patient_id), 200)
    )


def _create_caregiver():
    data = _require_json()
    try:
        payload = CreateCaregiverSchema().load(data)
    except ValidationError as exc:
        raise PatientLinkError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    return create_caregiver(get_jwt_identity(), payload), 201


def _start_link():
    data = _require_json()
    try:
        payload = LinkCaregiverSchema().load(data)
    except ValidationError as exc:
        raise PatientLinkError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    return (
        request_caregiver_link(
            get_jwt_identity(),
            email=payload["email"],
            relationship=payload["relationship"],
        ),
        200,
    )


def _confirm_link():
    data = _require_json()
    try:
        payload = ConfirmCaregiverLinkSchema().load(data)
    except ValidationError as exc:
        raise PatientLinkError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    return (
        confirm_caregiver_link(
            get_jwt_identity(),
            otp=payload["otp"],
            email=payload.get("email"),
            link_id=payload.get("link_id"),
        ),
        200,
    )
